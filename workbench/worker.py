from datetime import timedelta
from django.db import transaction
from django.utils import timezone

from workbench.models import CandidateSnapshot, Document, DocumentState, ExtractionJob


def reclaim_expired():
    now = timezone.now()
    jobs = ExtractionJob.objects.select_for_update().filter(
        lease_expires_at__isnull=False,
        lease_expires_at__lt=now,
    )
    reclaimed = 0
    with transaction.atomic():
        for job in jobs:
            job.attempt_count += 1
            job.available_at = now
            job.lease_expires_at = None
            job.fencing_token = uuid.uuid4()
            job.save(update_fields=["attempt_count", "available_at", "lease_expires_at", "fencing_token"])
            reclaimed += 1
    return reclaimed


@transaction.atomic
def publish_candidate(document, fencing_token, snapshot, reason=None):
    try:
        job = ExtractionJob.objects.select_for_update().select_related("document").get(document=document)
    except ExtractionJob.DoesNotExist:
        return False
    if str(job.fencing_token) != str(fencing_token):
        return False
    if job.document.state != DocumentState.PROCESSING:
        return False
    if job.lease_expires_at is None or job.lease_expires_at <= timezone.now():
        return False
    CandidateSnapshot.objects.update_or_create(
        document=document,
        defaults={
            "extractor_version": snapshot["extractor_version"],
            "schema_version": snapshot["schema_version"],
            "fields": snapshot["fields"],
        },
    )
    document.state = DocumentState.NEEDS_REVIEW
    document.safe_error_code = reason
    document.save(update_fields=["state", "safe_error_code"])
    job.lease_expires_at = None
    job.save(update_fields=["lease_expires_at"])
    return True
import uuid
