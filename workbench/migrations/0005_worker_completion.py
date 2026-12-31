from django.db import migrations, models
from django.utils import timezone


def reconcile_legacy_jobs(apps, schema_editor):
    Document = apps.get_model("workbench", "Document")
    ExtractionJob = apps.get_model("workbench", "ExtractionJob")
    CandidateSnapshot = apps.get_model("workbench", "CandidateSnapshot")
    Approval = apps.get_model("workbench", "Approval")
    ApplicationEvent = apps.get_model("workbench", "ApplicationEvent")

    marked = 0
    needs_review = 0
    terminal = 0
    disputed = 0

    for job in ExtractionJob.objects.select_related("document").all().iterator():
        document = job.document
        has_candidate = CandidateSnapshot.objects.filter(document=document).exists()
        has_approval = Approval.objects.filter(document=document).exists()

        if document.state in ("approved", "rejected"):
            if document.state == "approved" and not has_approval:
                disputed += 1
                continue
            if document.state == "rejected" and has_approval:
                disputed += 1
                continue
            if document.state == "rejected" and not ApplicationEvent.objects.filter(document=document, event_type="rejected").exists():
                disputed += 1
                continue
            job.completed_at = timezone.now()
            job.completed_outcome = document.state
            job.save(update_fields=["completed_at", "completed_outcome"])
            terminal += 1
        elif document.state == "needs_review" and not has_approval:
            job.completed_at = timezone.now()
            job.completed_outcome = "needs_review"
            job.save(update_fields=["completed_at", "completed_outcome"])
            needs_review += 1
        elif document.state == "processing" and (has_candidate or has_approval):
            disputed += 1
        else:
            continue
        marked += 1

    print(
        "worker completion reconciliation "
        f"marked={marked} needs_review={needs_review} terminal={terminal} disputed={disputed}"
    )


class Migration(migrations.Migration):
    dependencies = [
        ("workbench", "0004_correction"),
    ]

    operations = [
        migrations.AddField(
            model_name="extractionjob",
            name="completed_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="extractionjob",
            name="completed_outcome",
            field=models.CharField(blank=True, max_length=64, null=True),
        ),
        migrations.RunPython(reconcile_legacy_jobs, migrations.RunPython.noop),
    ]
