import json

from django.db import migrations, models


def freeze_legacy_exports(apps, schema_editor):
    Approval = apps.get_model("workbench", "Approval")
    for approval in Approval.objects.select_related("document", "reviewer").iterator():
        legacy = {
            "schema_version": "1.0",
            "document_id": str(approval.document_id),
            "extractor_version": "rules-1.0.0",
            "approval": {
                "approved_at": approval.approved_at.isoformat(timespec="seconds").replace("+00:00", "Z"),
                "reviewer_id": str(approval.reviewer_id),
                "review_revision": approval.review_revision,
            },
            "fields": approval.payload,
        }
        approval.legacy_export_payload = legacy
        approval.export_payload = None
        approval.save(update_fields=["legacy_export_payload", "export_payload"])


class Migration(migrations.Migration):
    dependencies = [
        ("workbench", "0007_applicationevent_details"),
    ]

    operations = [
        migrations.AddField(
            model_name="approval",
            name="legacy_export_payload",
            field=models.JSONField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="approval",
            name="export_payload",
            field=models.JSONField(blank=True, null=True),
        ),
        migrations.RunPython(freeze_legacy_exports, migrations.RunPython.noop),
    ]
