from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("ai_assistant", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="assistantmessage",
            name="status",
            field=models.CharField(
                choices=[
                    ("completed", "Completed"),
                    ("processing", "Processing"),
                    ("failed", "Failed"),
                ],
                db_index=True,
                default="completed",
                max_length=12,
            ),
        ),
    ]
