from django.db import migrations, models


def add_ingestion_run_if_missing(apps, schema_editor):
    if getattr(schema_editor, "collect_sql", False):
        return
    price_history_model = apps.get_model("core", "PriceHistory")
    ingestion_run_model = apps.get_model("scraper", "IngestionRun")
    table_name = price_history_model._meta.db_table
    existing_columns = {
        column.name for column in schema_editor.connection.introspection.get_table_description(schema_editor.connection.cursor(), table_name)
    }
    if "ingestion_run_id" in existing_columns:
        return

    field = models.ForeignKey(
        to=ingestion_run_model,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    field.set_attributes_from_name("ingestion_run")
    schema_editor.add_field(price_history_model, field)


def remove_ingestion_run_if_present(apps, schema_editor):
    if getattr(schema_editor, "collect_sql", False):
        return
    price_history_model = apps.get_model("core", "PriceHistory")
    ingestion_run_model = apps.get_model("scraper", "IngestionRun")
    table_name = price_history_model._meta.db_table
    existing_columns = {
        column.name for column in schema_editor.connection.introspection.get_table_description(schema_editor.connection.cursor(), table_name)
    }
    if "ingestion_run_id" not in existing_columns:
        return

    field = models.ForeignKey(
        to=ingestion_run_model,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    field.set_attributes_from_name("ingestion_run")
    schema_editor.remove_field(price_history_model, field)


class Migration(migrations.Migration):
    dependencies = [
        ("scraper", "0001_initial"),
        ("core", "0005_add_user_alert_unique_constraint"),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            database_operations=[migrations.RunPython(add_ingestion_run_if_missing, remove_ingestion_run_if_present)],
            state_operations=[
                migrations.AddField(
                    model_name="pricehistory",
                    name="ingestion_run",
                    field=models.ForeignKey(blank=True, null=True, on_delete=models.SET_NULL, to="scraper.ingestionrun"),
                ),
            ],
        ),
    ]