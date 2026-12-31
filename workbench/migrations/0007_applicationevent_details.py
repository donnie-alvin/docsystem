from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("workbench", "0006_approval_provenance"),
    ]

    operations = [
        migrations.AddField(
            model_name="applicationevent",
            name="details",
            field=models.JSONField(blank=True, null=True),
        ),
    ]
