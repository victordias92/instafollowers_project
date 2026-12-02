"""Envio de pedidos pagos ao fornecedor (API Five).

Usa exclusivamente o Service ID e a quantidade salvos no pedido, que vieram da API Five
no momento da compra. Não há mapa de pacotes nem Service ID fixo.
"""

import logging

from django.utils import timezone

from .exceptions import ApiFiveError, InsufficientBalanceError, OrderValidationError, ServiceNotFoundError
from .models import Order
from .services.api_five_service import ApiFiveService

logger = logging.getLogger("core.fulfillment")


def dispatch_order_to_api_five(order_id: int) -> Order:
    """Envia o pedido ao fornecedor de forma idempotente e registra o resultado no próprio pedido."""
    order = Order.objects.get(id=order_id)

    if order.fulfillment_status == Order.FULFILLMENT_SENT and order.provider_order_id:
        logger.info("fulfillment.already_sent", extra={"order_id": order.id})
        return order

    try:
        result = ApiFiveService.send_order(order)
    except (ApiFiveError, InsufficientBalanceError, OrderValidationError, ServiceNotFoundError) as exc:
        order.fulfillment_status = Order.FULFILLMENT_FAILED
        order.fulfillment_error = f"{type(exc).__name__}: {getattr(exc, 'detail', '') or exc}"[:2000]
        order.updated_at = timezone.now()
        order.save(update_fields=["fulfillment_status", "fulfillment_error", "updated_at"])
        logger.error(
            "fulfillment.failed",
            extra={"order_id": order.id, "error": type(exc).__name__},
        )
        return order

    order.provider_order_id = result.provider_order_id
    order.order_id = result.provider_order_id
    order.fulfillment_status = Order.FULFILLMENT_SENT
    order.fulfillment_error = None
    order.updated_at = timezone.now()
    order.save(
        update_fields=["provider_order_id", "order_id", "fulfillment_status", "fulfillment_error", "updated_at"]
    )
    return order
