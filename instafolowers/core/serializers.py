import re

from rest_framework import serializers

from .models import Order

_CONTROL_CHARS = re.compile(r"[\x00-\x1f\x7f<>]")


def sanitize_text(value: str) -> str:
    """Remove caracteres de controle e sinais de HTML, e normaliza espaços."""
    return " ".join(_CONTROL_CHARS.sub("", value or "").split())


class QuoteInputSerializer(serializers.Serializer):
    service_id = serializers.IntegerField(min_value=1)
    quantity = serializers.IntegerField(min_value=1)


class CreateOrderInputSerializer(serializers.Serializer):
    """Entrada do cliente para criar um pedido.

    Não existe campo de preço: o valor é sempre calculado no backend a partir da API Five.
    """

    service_id = serializers.IntegerField(min_value=1)
    quantity = serializers.IntegerField(min_value=1)
    link = serializers.URLField(max_length=500)
    buyer_name = serializers.CharField(max_length=100)
    buyer_email = serializers.EmailField(max_length=254)
    payment_method = serializers.ChoiceField(choices=["pix", "card"])

    def validate_buyer_name(self, value):
        value = sanitize_text(value)
        if len(value) < 2:
            raise serializers.ValidationError("Informe seu nome.")
        return value

    def validate_buyer_email(self, value):
        return value.strip().lower()

    def validate_link(self, value):
        value = value.strip()
        if _CONTROL_CHARS.search(value) or " " in value:
            raise serializers.ValidationError("Link inválido.")
        return value


class OrderSerializer(serializers.ModelSerializer):
    class Meta:
        model = Order
        fields = [
            "id",
            "buyer_name",
            "buyer_email",
            "platform",
            "service_id",
            "service_name",
            "quantity",
            "price",
            "payment_method",
            "link",
        ]
        read_only_fields = fields
