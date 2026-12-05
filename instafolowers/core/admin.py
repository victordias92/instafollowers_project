from django.contrib import admin

from .models import Order, SystemAlert


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        "id", "created_at", "platform", "service_name", "quantity", "price", "pricing_tier", "quality_score",
        "payment_status", "fulfillment_status", "provider_order_id",
    )
    list_filter = ("platform", "pricing_tier", "payment_status", "fulfillment_status")
    search_fields = ("buyer_email", "buyer_name", "link", "provider_order_id", "payment_id")
    readonly_fields = (
        "service_id", "service_rate", "provider_cost", "cost_brl", "fx_rate", "pricing_tier", "quality_score", "markup_percent", "price", "fulfillment_attempts", "last_fulfillment_attempt_at", "provider_order_id",
        "fulfillment_error", "raw_response", "created_at", "updated_at",
    )


@admin.register(SystemAlert)
class SystemAlertAdmin(admin.ModelAdmin):
    list_display = ("key", "active", "last_sent_at")
    list_filter = ("active",)
