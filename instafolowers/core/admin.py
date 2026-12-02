from django.contrib import admin

from .models import Order


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        "id", "created_at", "platform", "service_name", "quantity", "price",
        "payment_status", "fulfillment_status", "provider_order_id",
    )
    list_filter = ("platform", "payment_status", "fulfillment_status")
    search_fields = ("buyer_email", "buyer_name", "link", "provider_order_id", "payment_id")
    readonly_fields = (
        "service_id", "service_rate", "provider_cost", "price", "provider_order_id",
        "fulfillment_error", "raw_response", "created_at", "updated_at",
    )
