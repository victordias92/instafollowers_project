import logging
from datetime import timedelta

from ..exceptions import InsufficientBalanceError, OrderValidationError
from ..models import Order
from . import notifier
from .api_five_service import ApiFiveService
from .platform_catalog import is_link_allowed

logger = logging.getLogger("core.orders")


class OrderService:

    @staticmethod
    def create_order(data: dict) -> Order:
        """Cria um pedido a partir de dados JÁ validados pelo CreateOrderInputSerializer.

        Fluxo:
          1. Busca o serviço na vitrine atual (API Five + classificação; Service ID nunca é fixo).
          2. Valida quantidade (min/max do serviço) e link (domínio da plataforma).
          3. Calcula custo e valor no backend (plano da nota de qualidade, com piso de margem).
          4. Consulta o saldo em tempo real e bloqueia se for insuficiente.
          5. Salva o pedido com um snapshot dos dados do serviço.
        """
        # Só vende o que está na vitrine (plataforma habilitada e entre os 4 melhores do tipo).
        item = ApiFiveService.get_ranked(data["service_id"])
        service = item.service
        quantity = ApiFiveService.validate_package_quantity(service, data["quantity"], item.naming["kind"])

        if not is_link_allowed(service.platform, data["link"]):
            logger.info(
                "orders.validation_failed",
                extra={"field": "link", "platform": service.platform, "service_id": service.service_id},
            )
            raise OrderValidationError({"link": f"Informe um link válido do {service.platform.capitalize()}."})

        pricing = ApiFiveService.price_breakdown(item, quantity)
        try:
            ApiFiveService.ensure_balance(pricing.provider_cost)
        except InsufficientBalanceError:
            # Venda perdida por falta de saldo: avisa a equipe (no máximo 1x por hora).
            notifier.notify_once(
                "sale_blocked_balance",
                "🚫 <b>Venda bloqueada por falta de saldo na API Five</b>\n"
                f"Um cliente tentou comprar {quantity} un. de {notifier.escape(item.naming['display_name'])} "
                f"(R$ {pricing.price}). Recarregue o saldo.",
                repeat_after=timedelta(hours=1),
            )
            raise

        order = Order.objects.create(
            buyer_name=data["buyer_name"],
            buyer_email=data["buyer_email"],
            payment_method=data["payment_method"],
            link=data["link"],
            platform=service.platform,
            service_id=service.service_id,
            service_name=service.name[:255],
            package=service.name[:100],
            quantity=quantity,
            service_rate=service.rate,
            provider_cost=pricing.provider_cost,
            cost_brl=pricing.cost_brl,
            fx_rate=pricing.fx_rate,
            pricing_tier=pricing.tier,
            markup_percent=pricing.markup_percent,
            quality_score=item.quality.score,
            price=pricing.price,
        )
        logger.info(
            "orders.created",
            extra={
                "order_id": order.id,
                "service_id": service.service_id,
                "platform": service.platform,
                "quantity": quantity,
                "amount": str(pricing.price),
                "pricing_tier": pricing.tier,
                "fx_rate": str(pricing.fx_rate),
            },
        )
        return order

    @staticmethod
    def get_order(order_id):
        return Order.objects.get(id=order_id)

    @staticmethod
    def update_order(order):
        order.save()
