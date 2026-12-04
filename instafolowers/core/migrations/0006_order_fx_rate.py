from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0005_order_pricing_fields"),
    ]

    operations = [
        migrations.AddField(
            model_name="order",
            name="fx_rate",
            field=models.DecimalField(blank=True, decimal_places=4, max_digits=8, null=True),
        ),
    ]
