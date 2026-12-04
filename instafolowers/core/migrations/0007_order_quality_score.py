from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0006_order_fx_rate"),
    ]

    operations = [
        migrations.AddField(
            model_name="order",
            name="quality_score",
            field=models.PositiveSmallIntegerField(blank=True, null=True),
        ),
    ]
