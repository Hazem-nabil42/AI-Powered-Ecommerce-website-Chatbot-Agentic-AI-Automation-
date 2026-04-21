from django.contrib.postgres.indexes import GinIndex
from django.contrib.postgres.search import SearchVector
from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0007_product_affiliate_url"),
    ]

    operations = [
        migrations.AddIndex(
            model_name="product",
            index=GinIndex(
                SearchVector("title_ar", "title_en", "brand", "description_ar", config="simple"),
                name="idx_product_search_full",
            ),
        ),
    ]

    def apply(self, project_state, schema_editor, collect_sql=False):
        if schema_editor.connection.vendor != "postgresql":
            return project_state
        return super().apply(project_state, schema_editor, collect_sql)

    def unapply(self, project_state, schema_editor, collect_sql=False):
        if schema_editor.connection.vendor != "postgresql":
            return project_state
        return super().unapply(project_state, schema_editor, collect_sql)