from django.db import models
from django.utils import timezone


class Order(models.Model):
    FULFILLMENT_PENDING = "pending"
    FULFILLMENT_SENT = "sent"
    FULFILLMENT_FAILED = "failed"
    FULFILLMENT_CHOICES = [
        (FULFILLMENT_PENDING, "Aguardando envio"),
        (FULFILLMENT_SENT, "Enviado ao fornecedor"),
        (FULFILLMENT_FAILED, "Falha no envio"),
    ]

    # Dados do comprador
    buyer_name = models.CharField(max_length=100)
    buyer_email = models.EmailField()
    link = models.URLField(max_length=500, blank=True, null=True)

    # Dados do pedido
    order_id = models.CharField(max_length=100, blank=True)
    # Mantido por compatibilidade; agora guarda o nome do serviço da API Five.
    package = models.CharField(max_length=100, default="Standard")
    # Valor cobrado do cliente, calculado no backend a partir do rate da API Five.
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)

    # Serviço contratado (snapshot dos dados retornados pela API Five no momento da compra)
    platform = models.CharField(max_length=20, blank=True, default="")
    service_id = models.PositiveIntegerField(blank=True, null=True)
    service_name = models.CharField(max_length=255, blank=True, default="")
    quantity = models.PositiveIntegerField(blank=True, null=True)
    service_rate = models.DecimalField(max_digits=12, decimal_places=4, blank=True, null=True)
    provider_cost = models.DecimalField(max_digits=12, decimal_places=4, blank=True, null=True)
    # Precificação aplicada (auditoria de margem; ver core/services/pricing.py)
    pricing_tier = models.CharField(max_length=30, blank=True, default="")  # plano de qualidade
    quality_score = models.PositiveSmallIntegerField(blank=True, null=True)  # nota 0-100 na compra
    markup_percent = models.DecimalField(max_digits=6, decimal_places=2, blank=True, null=True)
    cost_brl = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    fx_rate = models.DecimalField(max_digits=8, decimal_places=4, blank=True, null=True)  # cotação USD/BRL usada

    # Pagamento
    payment_status = models.CharField(max_length=50, default="pending")  # pending, paid, failed
    payment_id = models.CharField(max_length=100, blank=True, null=True)
    payment_method = models.CharField(max_length=50)
    transaction_id = models.CharField(max_length=255, blank=True, null=True)

    # QR Code
    qr_code = models.TextField(blank=True, null=True)
    qr_expires_at = models.DateTimeField(blank=True, null=True)

    # Resposta completa da API de pagamento
    raw_response = models.JSONField(blank=True, null=True)

    # Envio ao fornecedor (API Five)
    provider_order_id = models.CharField(max_length=64, blank=True, null=True)
    fulfillment_status = models.CharField(max_length=20, choices=FULFILLMENT_CHOICES, default=FULFILLMENT_PENDING)
    fulfillment_error = models.TextField(blank=True, null=True)
    fulfillment_attempts = models.PositiveSmallIntegerField(default=0)
    last_fulfillment_attempt_at = models.DateTimeField(blank=True, null=True)

    # Controle interno
    processed = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Order {self.id} - {self.service_name or self.package} - {self.payment_status}"


class SystemAlert(models.Model):
    """Controle dos avisos enviados (Telegram), para não repetir o mesmo alerta a cada execução."""

    key = models.CharField(max_length=100, unique=True)
    active = models.BooleanField(default=True)
    last_sent_at = models.DateTimeField()

    def __str__(self):
        return f"{self.key} ({'ativo' if self.active else 'resolvido'})"
