import uuid
from dataclasses import dataclass
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from workbench.models import (
    ApplicationEvent,
    CandidateSnapshot,
    Document,
    DocumentState,
    ExtractionJob,
)


MAX_ATTEMPTS = 3
LEASE_SECONDS = 90
FIELD_NAMES = (
    "supplier_name",
    "invoice_number",
    "invoice_date",
    "due_date",
    "currency",
    "subtotal",
    "tax",
    "total",
)


@dataclass(frozen=True)
class ClaimIdentity:
    job_id: uuid.UUID
    document_id: uuid.UUID
    fencing_token: uuid.UUID


def _same_token(left, right):
    try:
        return uuid.UUID(str(left)) == uuid.UUID(str(right))
    except (TypeError, ValueError, AttributeError):
        return False


def _empty_snapshot(extractor_version="rules-1.0.0", schema_version="1.0"):
    fields = {
        name: {
            "status": "missing",
            "value": None,
            "page": None,
            "snippet": None,
            "alternatives": [],
        }
        for name in FIELD_NAMES
    }
    return {
        "extractor_version": extractor_version,
        "schema_version": schema_version,
        "fields": fields,
    }


def validate_worker_payload(payload):
    if not isinstance(payload, dict):
        return False
    if set(payload) - {"reason", "snapshot", "extractor_version"}:
        return False
    reason = payload.get("reason")
    snapshot = payload.get("snapshot")
    if reason == "no_text":
        return snapshot is None
    if reason not in (None, "extraction_failed"):
        return False
    if not isinstance(snapshot, dict):
        return False
    if not isinstance(snapshot.get("extractor_version"), str):
        return False
    if snapshot.get("schema_version") != "1.0":
        return False
    fields = snapshot.get("fields")
    if not isinstance(fields, dict) or set(fields) != set(FIELD_NAMES):
        return False
    return all(isinstance(fields[name], dict) for name in FIELD_NAMES)


@transaction.atomic
def claim_next_job(now=None):
    now = now or timezone.now()
    jobs = list(
        ExtractionJob.objects.select_for_update(skip_locked=True)
        .filter(
            completed_at__isnull=True,
            available_at__lte=now,
            attempt_count__lt=MAX_ATTEMPTS,
            lease_expires_at__isnull=True,
        )
        .select_related("document")
        .order_by("available_at", "id")[:100]
    )
    for job in jobs:
        document = Document.objects.select_for_update().filter(pk=job.document_id).first()
        if document is None:
            continue
        job = ExtractionJob.objects.select_for_update().select_related("document").filter(pk=job.pk).first()
        if job is None or job.completed_at is not None:
            continue
        if document.state not in (DocumentState.QUEUE, DocumentState.PROCESSING):
            continue
        has_candidate = CandidateSnapshot.objects.filter(document=document).exists()
        has_approval = hasattr(document, "approval")
        if document.state == DocumentState.QUEUE and (has_candidate or has_approval):
            continue
        if document.state == DocumentState.PROCESSING and (has_candidate or has_approval):
            continue
        if document.state == DocumentState.NEEDS_REVIEW:
            continue

        document.state = DocumentState.PROCESSING
        document.save(update_fields=["state"])
        job.attempt_count += 1
        job.lease_expires_at = now + timedelta(seconds=LEASE_SECONDS)
        job.fencing_token = uuid.uuid4()
        job.save(update_fields=["attempt_count", "lease_expires_at", "fencing_token"])
        return ClaimIdentity(job.id, document.id, job.fencing_token)
    return None


@transaction.atomic
def reclaim_expired(now=None):
    now = now or timezone.now()
    reclaimed = 0
    jobs = list(
        ExtractionJob.objects.filter(
            completed_at__isnull=True,
            lease_expires_at__isnull=False,
            lease_expires_at__lte=now,
        )
        .select_related("document")
        .order_by("available_at", "id")
    )
    for job in jobs:
        document = Document.objects.select_for_update().filter(pk=job.document_id).first()
        if document is None:
            continue
        job = ExtractionJob.objects.select_for_update().select_related("document").filter(pk=job.pk).first()
        if job is None or job.completed_at is not None:
            continue
        if document.state not in (DocumentState.QUEUE, DocumentState.PROCESSING):
            continue
        if job.lease_expires_at is None or job.lease_expires_at > now:
            continue
        has_candidate = CandidateSnapshot.objects.filter(document=document).exists()
        try:
            has_approval = document.approval is not None
        except Exception:
            has_approval = False
        if has_candidate or has_approval:
            continue
        job.lease_expires_at = None
        if job.attempt_count >= MAX_ATTEMPTS:
            fallback = _empty_snapshot()
            if not CandidateSnapshot.objects.filter(document=document).exists():
                CandidateSnapshot.objects.create(
                    document=document,
                    extractor_version=fallback["extractor_version"],
                    schema_version=fallback["schema_version"],
                    fields=fallback["fields"],
                )
            document.state = DocumentState.NEEDS_REVIEW
            document.safe_error_code = "extraction_failed"
            document.save(update_fields=["state", "safe_error_code"])
            job.completed_at = now
            job.completed_outcome = "extraction_failed"
            job.save(update_fields=["lease_expires_at", "completed_at", "completed_outcome"])
            ApplicationEvent.objects.create(
                document=document,
                actor=None,
                event_type="extraction_failed",
            )
        else:
            delay = 5 if job.attempt_count == 1 else 30
            job.available_at = now + timedelta(seconds=delay)
            job.fencing_token = uuid.uuid4()
            job.save(update_fields=["lease_expires_at", "available_at", "fencing_token"])
        reclaimed += 1
    return reclaimed


def _lock_claim(claim):
    if not isinstance(claim, ClaimIdentity):
        try:
            claim = ClaimIdentity(*claim)
        except (TypeError, ValueError):
            return None, None
    document = Document.objects.select_for_update().filter(pk=claim.document_id).first()
    if document is None:
        return None, None
    job = ExtractionJob.objects.select_for_update().select_related("document").filter(
        pk=claim.job_id,
        document=document,
    ).first()
    return document, job


@transaction.atomic
def publish_candidate(document, fencing_token, snapshot, reason=None):
    document_id = getattr(document, "pk", document)
    try:
        job_id = ExtractionJob.objects.filter(document_id=document_id).values_list("id", flat=True).get()
    except ExtractionJob.DoesNotExist:
        return False
    except ExtractionJob.MultipleObjectsReturned:
        return False
    claim = ClaimIdentity(job_id, document_id, fencing_token)

    locked_document, job = _lock_claim(claim)
    if locked_document is None or job is None:
        return False
    if job.completed_at is not None:
        return False
    if not _same_token(job.fencing_token, fencing_token):
        return False
    if locked_document.state != DocumentState.PROCESSING:
        return False
    if job.lease_expires_at is None or job.lease_expires_at <= timezone.now():
        return False
    if CandidateSnapshot.objects.filter(document=locked_document).exists():
        return False

    CandidateSnapshot.objects.create(
        document=locked_document,
        extractor_version=snapshot["extractor_version"],
        schema_version=snapshot["schema_version"],
        fields=snapshot["fields"],
    )
    locked_document.state = DocumentState.NEEDS_REVIEW
    locked_document.safe_error_code = reason
    locked_document.save(update_fields=["state", "safe_error_code"])
    job.lease_expires_at = None
    job.completed_at = timezone.now()
    job.completed_outcome = "needs_review" if reason is None else reason
    job.save(update_fields=["lease_expires_at", "completed_at", "completed_outcome"])
    ApplicationEvent.objects.create(
        document=locked_document,
        actor=None,
        event_type="extraction_outcome",
    )
    return True


@transaction.atomic
def retry_claim(claim, retry_at):
    if not isinstance(claim, ClaimIdentity):
        try:
            claim = ClaimIdentity(*claim)
        except (TypeError, ValueError):
            return False
    document, job = _lock_claim(claim)
    if document is None or job is None or job.completed_at is not None:
        return False
    if not _same_token(job.fencing_token, claim.fencing_token):
        return False
    if document.state != DocumentState.PROCESSING:
        return False
    if job.lease_expires_at is None or job.lease_expires_at <= timezone.now():
        return False
    if job.attempt_count >= MAX_ATTEMPTS:
        return False
    job.available_at = retry_at
    job.lease_expires_at = None
    job.save(update_fields=["available_at", "lease_expires_at"])
    return True


@transaction.atomic
def finalize_failed_claim(claim, reason):
    if not isinstance(claim, ClaimIdentity):
        try:
            claim = ClaimIdentity(*claim)
        except (TypeError, ValueError):
            return False
    document, job = _lock_claim(claim)
    if document is None or job is None or job.completed_at is not None:
        return False
    if not _same_token(job.fencing_token, claim.fencing_token):
        return False
    if document.state != DocumentState.PROCESSING:
        return False
    if job.lease_expires_at is None or job.lease_expires_at <= timezone.now():
        return False
    if job.attempt_count < MAX_ATTEMPTS:
        return False

    fallback = _empty_snapshot()
    if not CandidateSnapshot.objects.filter(document=document).exists():
        CandidateSnapshot.objects.create(
            document=document,
            extractor_version=fallback["extractor_version"],
            schema_version=fallback["schema_version"],
            fields=fallback["fields"],
        )
    document.state = DocumentState.NEEDS_REVIEW
    document.safe_error_code = reason
    document.save(update_fields=["state", "safe_error_code"])
    job.lease_expires_at = None
    job.completed_at = timezone.now()
    job.completed_outcome = reason
    job.save(update_fields=["lease_expires_at", "completed_at", "completed_outcome"])
    ApplicationEvent.objects.create(document=document, actor=None, event_type="extraction_failed")
    return True
