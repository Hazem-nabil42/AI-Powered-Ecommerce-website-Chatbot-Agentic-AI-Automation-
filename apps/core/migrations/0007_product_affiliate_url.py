from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0006_pricehistory_ingestion_run_state"),
    ]

    operations = [
        migrations.AddField(
            model_name="product",
            name="affiliate_url",
            field=models.URLField(blank=True, max_length=1000, null=True),
        ),
    ]