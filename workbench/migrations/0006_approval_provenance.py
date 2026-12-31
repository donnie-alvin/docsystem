from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("workbench", "0005_worker_completion"),
    ]

    operations = [
        migrations.AddField(
            model_name="approval",
            name="extractor_version",
            field=models.CharField(blank=True, max_length=64, null=True),
        ),
        migrations.AddField(
            model_name="approval",
            name="candidate_schema_version",
            field=models.CharField(blank=True, max_length=16, null=True),
        ),
    ]
