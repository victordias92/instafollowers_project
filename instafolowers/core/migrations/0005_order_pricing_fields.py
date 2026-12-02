from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0004_order_api_five_fields"),
    ]

    operations = [
        migrations.AddField(
            model_name="order",
            name="pricing_tier",
            field=models.CharField(blank=True, default="", max_length=30),
        ),
        migrations.AddField(
            model_name="order",
            name="markup_percent",
            field=models.DecimalField(blank=True, decimal_places=2, max_digits=6, null=True),
        ),
        migrations.AddField(
            model_name="order",
            name="cost_brl",
            field=models.DecimalField(blank=True, decimal_places=2, max_digits=10, null=True),
        ),
    ]
