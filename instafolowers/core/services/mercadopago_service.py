import os
import requests
import mercadopago

MP_ACCESS_TOKEN = os.getenv("MP_ACCESS_TOKEN")

sdk = mercadopago.SDK(MP_ACCESS_TOKEN)


class MercadoPagoService:

    @staticmethod
    def create_preference(data):
        return sdk.preference().create(data)

    @staticmethod
    def get_payment(payment_id):
        return sdk.payment().get(payment_id)

    @staticmethod
    def create_checkout_order(data):

        headers = {
            "Authorization": f"Bearer {MP_ACCESS_TOKEN}",
            "Content-Type": "application/json"
        }

        return requests.post(
            "https://api.mercadopago.com/checkout/orders",
            headers=headers,
            json=data,
            timeout=15
        )

    @staticmethod
    def get_merchant_order(merchant_order_id):

        headers = {
            "Authorization": f"Bearer {MP_ACCESS_TOKEN}"
        }

        response = requests.get(
            f"https://api.mercadopago.com/merchant_orders/{merchant_order_id}",
            headers=headers,
            timeout=10
        )

        response.raise_for_status()

        return response.json()