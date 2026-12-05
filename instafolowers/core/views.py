import json
import logging

from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET
from rest_framework.response import Response
from rest_framework.views import APIView

from .exceptions import (
    ApiFiveError,
    InsufficientBalanceError,
    OrderValidationError,
    ServiceNotFoundError,
)
from .fulfillment import dispatch_order_to_api_five
from .models import Order
from .serializers import CreateOrderInputSerializer, QuoteInputSerializer
from .services.api_five_service import ApiFiveService, serialize_ranked
from .services.helper_service import HelperService
from .services.order_service import OrderService
from .services.payment_service import PaymentService
from .services.platform_catalog import get_platforms, is_platform_enabled
from .services.pricing import PricingPolicy
from .services.webhook_service import WebhookService

logger = logging.getLogger("core.views")

DOMAIN_ERRORS = (ApiFiveError, InsufficientBalanceError, OrderValidationError, ServiceNotFoundError)


def _error_response(exc):
    """Converte exceções de domínio em JSON amigável. Detalhes técnicos ficam só no log."""
    body = {"message": exc.user_message}
    if isinstance(exc, OrderValidationError):
        body["errors"] = exc.errors
    return JsonResponse(body, status=exc.http_status)


def _parse_json(request):
    try:
        return json.loads(request.body.decode("utf-8") or "{}"), None
    except (ValueError, UnicodeDecodeError):
        return None, JsonResponse({"message": "JSON inválido."}, status=400)


def _serializer_errors(serializer):
    errors = {field: " ".join(str(m) for m in msgs) for field, msgs in serializer.errors.items()}
    logger.info("orders.validation_failed", extra={"fields": list(errors)})
    return JsonResponse({"message": "Verifique os dados informados.", "errors": errors}, status=400)


def _money(value):
    return None if value is None else str(value.quantize(value.__class__("0.01")))


# ---------------------------------------------------------------- API Five (público)

@require_GET
def five_platforms(request):
    """Plataformas da loja. `available: false` = "Em breve" (sem serviços e sem vendas)."""
    platforms = [
        {
            "key": key,
            "name": cfg.get("name", key),
            "domains": cfg.get("domains", []),
            "available": is_platform_enabled(key),
        }
        for key, cfg in get_platforms().items()
    ]
    return JsonResponse({"platforms": platforms})


@require_GET
def five_services(request):
    """Vitrine: os 4 melhores serviços de cada tipo da plataforma, já classificados e com preço em R$."""
    platform = (request.GET.get("platform") or "").strip().lower()
    search = (request.GET.get("search") or "").strip()[:80].lower()

    if platform not in get_platforms():
        return JsonResponse({"message": "Plataforma não suportada."}, status=400)
    if not is_platform_enabled(platform):
        return JsonResponse({"services": [], "available": False})

    try:
        ranked = ApiFiveService.ranked_services(platform)
        # Converte USD -> BRL com uma única cotação para toda a lista.
        policy = PricingPolicy.from_settings()
    except ApiFiveError as exc:  # inclui ExchangeRateUnavailableError
        return _error_response(exc)

    items = [serialize_ranked(r, policy) for r in ranked]
    if search:
        items = [i for i in items if search in i["display_name"].lower()]
    return JsonResponse({"services": items, "available": True})


@require_GET
def five_balance(request):
    """Saldo disponível. Pode ser ocultado do público com API_FIVE_EXPOSE_BALANCE=False."""
    if not settings.API_FIVE_EXPOSE_BALANCE:
        return JsonResponse({"visible": False})
    try:
        balance = ApiFiveService.get_balance(fresh=request.GET.get("fresh") == "1")
    except ApiFiveError as exc:
        return _error_response(exc)
    return JsonResponse({"visible": True, "balance": _money(balance.balance), "currency": balance.currency})


@csrf_exempt
def five_quote(request):
    """Cotação em tempo real: valor do pedido, consumo de saldo e saldo restante, tudo calculado aqui."""
    if request.method != "POST":
        return JsonResponse({"message": "Método não permitido"}, status=405)

    data, error = _parse_json(request)
    if error:
        return error
    serializer = QuoteInputSerializer(data=data)
    if not serializer.is_valid():
        return _serializer_errors(serializer)

    try:
        quote = ApiFiveService.quote(**serializer.validated_data)
    except DOMAIN_ERRORS as exc:
        return _error_response(exc)

    expose = settings.API_FIVE_EXPOSE_BALANCE
    return JsonResponse(
        {
            "service_id": quote.service.service_id,
            "quantity": quote.quantity,
            "amount": _money(quote.amount),
            "cost": _money(quote.cost) if expose else None,
            "balance": _money(quote.balance) if expose else None,
            "balance_after": _money(quote.balance_after) if expose else None,
            "sufficient": quote.sufficient,
        }
    )


# ---------------------------------------------------------------- Pedidos e pagamento

class CreatePreferenceView(APIView):

    def post(self, request):
        order_id = request.data.get("orderId")
        try:
            order = OrderService.get_order(int(order_id))
        except (TypeError, ValueError, Order.DoesNotExist):
            return Response({"message": "Pedido não encontrado."}, status=404)

        if order.payment_status == "paid":
            return Response({"message": "Este pedido já foi pago."}, status=409)

        result = PaymentService.create_preference({"orderId": order.id})
        return Response(result["response"], status=result["status"])


@csrf_exempt
def CreateOrder(request):

    if request.method != "POST":
        return JsonResponse({"message": "Método não permitido"}, status=405)

    data, error = _parse_json(request)
    if error:
        return error

    serializer = CreateOrderInputSerializer(data=data)
    if not serializer.is_valid():
        return _serializer_errors(serializer)

    try:
        order = OrderService.create_order(serializer.validated_data)
    except DOMAIN_ERRORS as exc:
        return _error_response(exc)
    except Exception:
        logger.exception("orders.create_unexpected_error")
        return JsonResponse({"message": "Erro ao salvar pedido. Tente novamente."}, status=500)

    return JsonResponse(
        {
            "message": "Pedido salvo com sucesso",
            "orderId": order.id,
            "amount": str(order.price),
            "service_name": order.service_name,
            "quantity": order.quantity,
        },
        status=201,
    )


@csrf_exempt
def emitir_ordem_api_five(request, order_id):
    """Reenvio manual ao fornecedor. Restrito à equipe: só pedidos pagos."""
    if request.method != "POST":
        return JsonResponse({"error": "Método não permitido"}, status=405)

    if not (request.user.is_authenticated and request.user.is_staff):
        return JsonResponse({"error": "Não autorizado"}, status=403)

    try:
        order = OrderService.get_order(order_id)
    except Order.DoesNotExist:
        return JsonResponse({"error": "Pedido não encontrado"}, status=404)

    if order.payment_status != "paid":
        return JsonResponse({"error": "Pedido ainda não foi pago"}, status=409)

    order = dispatch_order_to_api_five(order.id)
    return JsonResponse(
        {
            "fulfillment_status": order.fulfillment_status,
            "provider_order_id": order.provider_order_id,
            "error": order.fulfillment_error,
        },
        status=201 if order.fulfillment_status == Order.FULFILLMENT_SENT else 502,
    )


@csrf_exempt
def payment_webhook(request):
    if request.method not in ["GET", "POST"]:
        return JsonResponse({"status": "invalid method"}, status=405)

    try:
        topic, payment_id, merchant_order_id, body = HelperService.parse_webhook_request(request)
        if topic != "payment":
            return JsonResponse({"status": "ignored", "topic": topic}, status=200)

        result = WebhookService.process(payment_id)

        return JsonResponse(
            {
                "status": "success",
                "order_id": result.id,
                "payment_status": result.payment_status,
            },
            status=200,
        )
    except Exception:
        logger.exception("payments.webhook_error")
        return JsonResponse({"status": "error"}, status=500)


@csrf_exempt
def verify_payment(request):

    if request.method != "POST":
        return JsonResponse({"error": "Método não permitido"}, status=405)

    data, error = _parse_json(request)
    if error:
        return error

    payment_id = data.get("paymentId") or data.get("collection_id")
    if not payment_id:
        return JsonResponse({"error": "paymentId required"}, status=400)

    try:
        result = PaymentService.verify_payment(payment_id=payment_id)
    except Exception:
        logger.exception("payments.verify_error")
        return JsonResponse({"error": "internal error"}, status=500)

    return JsonResponse(result, status=200)


def success(request):
    return render(request, "success.html")


def failure(request):
    return render(request, "failure.html")


def pending(request):
    return render(request, "pending.html")


def healthz(request):
    """Verificação de saúde do Render: confirma que o Django responde e o banco conecta."""
    from django.db import connection

    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except Exception:
        logger.exception("healthz.database_unavailable")
        return JsonResponse({"status": "error"}, status=503)
    return JsonResponse({"status": "ok"})


def home(request):
    return render(request, "index.html")
