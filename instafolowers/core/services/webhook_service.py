import logging

from django.utils import timezone

from ..fulfillment import dispatch_order_to_api_five
from .mercadopago_service import MercadoPagoService
from .order_service import OrderService

logger = logging.getLogger("core.payments")


class WebhookService:

    @staticmethod
    def process(payment_id):

        payment = MercadoPagoService.get_payment(payment_id)
        payment_info = payment["response"]

        order = OrderService.get_order(payment_info["external_reference"])

        if order.processed and order.payment_status == "paid":
            return order

        status_mp = payment_info.get("status")
        approved = status_mp == "approved"

        if approved:
            order.payment_status = "paid"
            order.processed = True
        elif status_mp in ["rejected", "cancelled", "refunded", "charged_back"]:
            order.payment_status = "failed"
            order.processed = True
        else:
            order.payment_status = "pending"

        order.payment_id = payment_id
        order.raw_response = payment_info
        order.updated_at = timezone.now()
        # Salva o pagamento ANTES de falar com o fornecedor: uma falha no envio
        # nao pode apagar o registro de que o cliente pagou.
        order.save()

        logger.info(
            "payments.webhook_processed",
            extra={"order_id": order.id, "payment_status": order.payment_status},
        )

        if approved:
            order = dispatch_order_to_api_five(order.id)

        return order
