"""Envio de pedidos pagos ao fornecedor (API Five).

Usa exclusivamente o Service ID e a quantidade salvos no pedido, que vieram da API Five
no momento da compra. Não há mapa de pacotes nem Service ID fixo.
"""

import logging

from django.utils import timezone

from .exceptions import ApiFiveError, InsufficientBalanceError, OrderValidationError, ServiceNotFoundError
from .models import Order
from .services import notifier
from .services.api_five_service import ApiFiveService

logger = logging.getLogger("core.fulfillment")


def dispatch_order_to_api_five(order_id: int) -> Order:
    """Envia o pedido ao fornecedor de forma idempotente e registra o resultado no próprio pedido."""
    order = Order.objects.get(id=order_id)

    if order.fulfillment_status == Order.FULFILLMENT_SENT and order.provider_order_id:
        logger.info("fulfillment.already_sent", extra={"order_id": order.id})
        return order

    was_failed = order.fulfillment_status == Order.FULFILLMENT_FAILED
    order.fulfillment_attempts += 1
    order.last_fulfillment_attempt_at = timezone.now()

    try:
        result = ApiFiveService.send_order(order)
    except (ApiFiveError, InsufficientBalanceError, OrderValidationError, ServiceNotFoundError) as exc:
        order.fulfillment_status = Order.FULFILLMENT_FAILED
        order.fulfillment_error = f"{type(exc).__name__}: {getattr(exc, 'detail', '') or exc}"[:2000]
        order.updated_at = timezone.now()
        order.save(
            update_fields=[
                "fulfillment_status", "fulfillment_error", "fulfillment_attempts",
                "last_fulfillment_attempt_at", "updated_at",
            ]
        )
        logger.error(
            "fulfillment.failed",
            extra={"order_id": order.id, "error": type(exc).__name__, "attempt": order.fulfillment_attempts},
        )
        _alert_failure(order, exc)
        return order

    order.provider_order_id = result.provider_order_id
    order.order_id = result.provider_order_id
    order.fulfillment_status = Order.FULFILLMENT_SENT
    order.fulfillment_error = None
    order.updated_at = timezone.now()
    order.save(
        update_fields=[
            "provider_order_id", "order_id", "fulfillment_status", "fulfillment_error",
            "fulfillment_attempts", "last_fulfillment_attempt_at", "updated_at",
        ]
    )
    if was_failed:
        notifier.clear(f"order_failed:{order.id}")
        notifier.send(
            f"✅ <b>Pedido #{order.id} enviado</b> ao fornecedor após {order.fulfillment_attempts} tentativas."
        )
    return order


def is_balance_failure(order: Order) -> bool:
    return (order.fulfillment_error or "").startswith("InsufficientBalanceError")


def _alert_failure(order: Order, exc: Exception) -> None:
    """Avisa a equipe uma vez por pedido (e de novo se o reenvio automático desistir)."""
    from django.conf import settings

    reason = (
        "saldo insuficiente na API Five. Recarregue: o pedido será reenviado automaticamente"
        if isinstance(exc, InsufficientBalanceError)
        else notifier.escape(getattr(exc, "detail", "") or exc)[:300]
    )
    details = (
        f"Cliente pagou R$ {order.price} · {notifier.escape(order.service_name)} · "
        f"{order.quantity} un.\nMotivo: {reason}"
    )
    notifier.notify_once(f"order_failed:{order.id}", f"⚠️ <b>Pedido #{order.id} pago e NÃO enviado</b>\n{details}")

    max_attempts = settings.API_FIVE_ALERTS["max_attempts"]
    if not isinstance(exc, InsufficientBalanceError) and order.fulfillment_attempts >= max_attempts:
        notifier.notify_once(
            f"order_gave_up:{order.id}",
            f"🛑 <b>Pedido #{order.id}: reenvio automático desistiu</b> após {order.fulfillment_attempts} tentativas."
            f"\n{details}\nResolva pelo admin (reenvio manual) ou reembolse o cliente.",
        )
