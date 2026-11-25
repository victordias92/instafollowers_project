from django.utils import timezone

from .order_service import OrderService
from .api_five_service import ApiFiveService
from .mercadopago_service import MercadoPagoService


class WebhookService:

    @staticmethod
    def process(payment_id, api):

        payment = MercadoPagoService.get_payment(
            payment_id
        )

        payment_info = payment["response"]
        print("Payment Info:", payment_info)
        
        
        
        order = OrderService.get_order(
            payment_info["external_reference"]
        )
        
        if (
            order.processed and
            order.payment_status == "paid"
        ):
            return order

        status_mp = payment_info.get("status")

        if status_mp == "approved":

            order.payment_status = "paid"
            order.processed = True

            ApiFiveService.send_order(
                order.id,
                api
            )

        elif status_mp in [
            "rejected",
            "cancelled",
            "refunded",
            "charged_back"
        ]:

            order.payment_status = "failed"
            order.processed = True

        else:

            order.payment_status = "pending"

        order.payment_id = payment_id
        order.raw_response = payment_info
        order.updated_at = timezone.now()

        order.save()

        return order