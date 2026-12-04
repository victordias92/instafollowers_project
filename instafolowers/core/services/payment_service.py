from django.conf import settings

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
            "external_reference": str(order.id),
        }

        # Depois do pagamento o Mercado Pago devolve o cliente ao frontend (Vercel)...
        frontend = settings.FRONTEND_URL
        preference_data["back_urls"] = {
            "success": f"{frontend}/success",
            "pending": f"{frontend}/pending",
            "failure": f"{frontend}/failure",
        }
        if frontend.startswith("https://"):
            preference_data["auto_return"] = "approved"  # o MP só aceita auto_return com HTTPS

        # ...e avisa o backend (Render) sobre a mudança de status, que dispara o envio ao fornecedor.
        if settings.BACKEND_PUBLIC_URL:
            preference_data["notification_url"] = f"{settings.BACKEND_PUBLIC_URL}/api/payment/webhook/"

        return MercadoPagoService.create_preference(
            preference_data
        )

    @staticmethod
    def verify_payment(payment_id):

        payment = MercadoPagoService.get_payment(
            payment_id
        )

        return payment.get("response", {})