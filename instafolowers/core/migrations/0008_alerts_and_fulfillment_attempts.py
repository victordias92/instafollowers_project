from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0007_order_quality_score"),
    ]

    operations = [
        migrations.AddField(
            model_name="order",
            name="fulfillment_attempts",
            field=models.PositiveSmallIntegerField(default=0),
        ),
        migrations.AddField(
            model_name="order",
            name="last_fulfillment_attempt_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.CreateModel(
            name="SystemAlert",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("key", models.CharField(max_length=100, unique=True)),
                ("active", models.BooleanField(default=True)),
                ("last_sent_at", models.DateTimeField()),
            ],
        ),
    ]
