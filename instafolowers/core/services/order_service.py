from ..models import Order

PACKAGES = {
    "Iniciante": 0.10,
    "Intermediário": 49,
    "Influenciador": 99
}


class OrderService:

    @staticmethod
    def create_order(data):

        return Order.objects.create(
            package=data.get("package"),
            price=PACKAGES.get(data.get("package")),
            buyer_name=data.get("buyer_name"),
            buyer_email=data.get("buyer_email"),
            payment_method=data.get("payment_method"),
            link=data.get("link"),
        )

    @staticmethod
    def get_order(order_id):
        return Order.objects.get(id=order_id)

    @staticmethod
    def update_order(order):
        order.save()