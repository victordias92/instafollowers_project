from .order_service import OrderService
from .mercadopago_service import MercadoPagoService


class PaymentService:

    @staticmethod
    def create_preference(data):

        order = OrderService.get_order(
            data["orderId"]
        )

        preference_data = {
            "items": [
                {
                    "title": f"{order.service_name or order.package} - {order.quantity or ''} un."[:255],
                    "quantity": 1,
                    "currency_id": "BRL",  # order.price já está em reais (convertido de USD no backend)
                    "unit_price": float(order.price)
                }
            ],
            "external_reference": str(order.id)
        }

        return MercadoPagoService.create_preference(
            preference_data
        )

    @staticmethod
    def verify_payment(payment_id):

        payment = MercadoPagoService.get_payment(
            payment_id
        )

        return payment.get("response", {})