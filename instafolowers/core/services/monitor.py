"""Monitor da API Five, executado pela tarefa agendada do Render a cada 15 minutos.

    python manage.py monitor_api_five

1. Saldo baixo: consulta o saldo e avisa no Telegram quando fica abaixo do limite
   (repete a cada `repeat_hours` enquanto não for resolvido; avisa quando normalizar).
2. Reenvio automático:
   - pedidos que falharam por FALTA DE SALDO são reenviados sem limite de tentativas,
     assim que o saldo cobrir o custo deles (ou seja, logo depois da recarga);
   - pedidos que falharam por outro motivo são reenviados até `max_attempts` vezes;
   - pedidos pagos "presos" como pendentes (webhook interrompido) também são reenviados.
3. Falhas de acesso à API Five (chave inválida, fora do ar) também geram aviso.

O aviso imediato de pedido com falha é enviado no próprio envio (fulfillment.py).
"""

import logging
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.db.models import Avg, Q
from django.utils import timezone

from ..exceptions import ApiFiveAuthError, ApiFiveError
from ..models import Order
from . import notifier
from .api_five_service import ApiFiveService

logger = logging.getLogger("core.monitor")


def _config() -> dict:
    return settings.API_FIVE_ALERTS


def _average_cost() -> Decimal | None:
    """Custo médio (USD) dos últimos pedidos enviados, para estimar quantos ainda cabem no saldo."""
    ids = (
        Order.objects.filter(fulfillment_status=Order.FULFILLMENT_SENT, provider_cost__isnull=False)
        .order_by("-id")
        .values_list("id", flat=True)[:30]
    )
    return Order.objects.filter(id__in=list(ids)).aggregate(avg=Avg("provider_cost"))["avg"]


def check_balance() -> Decimal | None:
    """Retorna o saldo atual (USD) ou None se não foi possível consultar."""
    repeat = timedelta(hours=_config()["repeat_hours"])
    try:
        balance = ApiFiveService.get_balance(fresh=True)
    except ApiFiveAuthError:
        notifier.notify_once(
            "api_five_auth",
            "🔑 <b>API Five recusou a chave</b> (API_FIVE_KEY). A loja não consegue vender nem enviar pedidos.",
            repeat_after=repeat,
        )
        return None
    except ApiFiveError as exc:
        notifier.notify_once(
            "api_five_down",
            f"📡 <b>API Five indisponível</b>: {notifier.escape(exc.detail or type(exc).__name__)[:200]}",
            repeat_after=timedelta(hours=1),
        )
        return None

    recovered = [notifier.clear("api_five_auth"), notifier.clear("api_five_down")]
    if any(recovered):
        notifier.send("✅ <b>API Five voltou a responder.</b>")

    threshold = Decimal(str(_config()["low_balance_threshold"]))
    currency = notifier.escape(balance.currency or "USD")
    if balance.balance < threshold:
        avg = _average_cost()
        estimate = f"\nDá para cerca de <b>{int(balance.balance / avg)}</b> pedidos no ritmo atual." if avg else ""
        notifier.notify_once(
            "low_balance",
            f"💰 <b>Saldo baixo na API Five: {balance.balance:.2f} {currency}</b> "
            f"(limite de alerta: {threshold:.2f}).{estimate}\n"
            "Sem saldo a loja bloqueia novas compras e pedidos pagos ficam sem envio.",
            repeat_after=repeat,
        )
    elif notifier.clear("low_balance"):
        notifier.send(f"✅ <b>Saldo da API Five normalizado:</b> {balance.balance:.2f} {currency}.")

    return balance.balance


def orders_to_retry(balance: Decimal | None):
    """Pedidos pagos a reenviar agora, do mais antigo para o mais novo."""
    config = _config()
    stuck_before = timezone.now() - timedelta(minutes=config["stuck_after_minutes"])

    paid = Order.objects.filter(payment_status="paid", service_id__isnull=False)
    stuck = Q(fulfillment_status=Order.FULFILLMENT_PENDING, updated_at__lt=stuck_before)
    failed_by_balance = Q(fulfillment_status=Order.FULFILLMENT_FAILED, fulfillment_error__startswith="InsufficientBalanceError")
    failed_other = (
        Q(fulfillment_status=Order.FULFILLMENT_FAILED, fulfillment_attempts__lt=config["max_attempts"])
        & ~Q(fulfillment_error__startswith="InsufficientBalanceError")
    )

    candidates = paid.filter(stuck | failed_by_balance | failed_other).order_by("id")
    for order in candidates:
        if order.fulfillment_status == Order.FULFILLMENT_FAILED and (order.fulfillment_error or "").startswith(
            "InsufficientBalanceError"
        ):
            # Só tenta quando o saldo cobre o custo: evita gastar chamadas antes da recarga.
            if balance is None or order.provider_cost is None or balance < order.provider_cost:
                continue
        yield order


def retry_orders(balance: Decimal | None) -> dict:
    from ..fulfillment import dispatch_order_to_api_five

    summary = {"sent": 0, "failed": 0}
    for order in orders_to_retry(balance):
        result = dispatch_order_to_api_five(order.id)
        if result.fulfillment_status == Order.FULFILLMENT_SENT:
            summary["sent"] += 1
            if balance is not None and result.provider_cost is not None:
                balance -= result.provider_cost
        else:
            summary["failed"] += 1
    return summary


def run() -> dict:
    balance = check_balance()
    summary = retry_orders(balance)
    summary["balance"] = str(balance) if balance is not None else None
    logger.info("monitor.run", extra=summary)
    return summary
