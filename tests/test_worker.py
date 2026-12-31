from datetime import timedelta
import uuid

import pytest
from django.contrib.auth.models import User
from django.utils import timezone

from workbench.models import CandidateSnapshot, Document, ExtractionJob
from workbench.models import DocumentState
from workbench.worker import (
    claim_next_job,
    finalize_failed_claim,
    publish_candidate,
    reclaim_expired,
    retry_claim,
)


@pytest.mark.django_db
def test_stale_fencing_token_cannot_publish():
    user = User.objects.create_user("worker-user")
    document = Document.objects.create(digest="a"*64, source_ref="private/a.pdf", submitted_by=user)
    job = ExtractionJob.objects.create(document=document, available_at=timezone.now())
    stale_token = job.fencing_token
    job.fencing_token = "11111111-1111-1111-1111-111111111111"
    job.save(update_fields=["fencing_token"])

    changed = publish_candidate(document, stale_token, {"fields": {}})
    document.refresh_from_db()
    assert changed is False
    assert document.state == "queued"


@pytest.mark.django_db
def test_expired_lease_is_reclaimed_and_attempt_counted():
    user = User.objects.create_user("worker-user")
    document = Document.objects.create(digest="b"*64, source_ref="private/b.pdf", submitted_by=user)
    job = ExtractionJob.objects.create(
        document=document,
        available_at=timezone.now(),
        attempt_count=1,
        lease_expires_at=timezone.now() - timedelta(seconds=1),
    )
    reclaimed = reclaim_expired()
    job.refresh_from_db()
    assert reclaimed == 1
    assert job.attempt_count == 1
    assert job.lease_expires_at is None
    assert job.available_at > timezone.now()


@pytest.mark.django_db
def test_expired_lease_cannot_publish():
    user = User.objects.create_user("worker-user")
    document = Document.objects.create(digest="f"*64, source_ref="private/f.pdf", submitted_by=user, state="processing")
    job = ExtractionJob.objects.create(
        document=document,
        available_at=timezone.now(),
        attempt_count=1,
        lease_expires_at=timezone.now() - timedelta(seconds=1),
    )
    changed = publish_candidate(document, job.fencing_token, {"fields": {}, "extractor_version": "rules-1.0.0", "schema_version": "1.0"})
    assert changed is False


@pytest.mark.django_db
def test_completed_job_is_never_claimed_again():
    user = User.objects.create_user("completed-user")
    document = Document.objects.create(
        digest="c" * 64,
        source_ref="private/c.pdf",
        submitted_by=user,
        state=DocumentState.NEEDS_REVIEW,
    )
    ExtractionJob.objects.create(
        document=document,
        available_at=timezone.now(),
        completed_at=timezone.now(),
        completed_outcome="needs_review",
    )

    assert claim_next_job(timezone.now()) is None


@pytest.mark.django_db
def test_claim_counts_once_and_persists_fresh_fencing_token():
    user = User.objects.create_user("claim-user")
    document = Document.objects.create(
        digest="d" * 64,
        source_ref="private/d.pdf",
        submitted_by=user,
        state=DocumentState.QUEUE,
    )
    job = ExtractionJob.objects.create(document=document, available_at=timezone.now())
    stale_token = job.fencing_token

    claim = claim_next_job(timezone.now())

    assert claim is not None
    assert claim.document_id == document.id
    assert claim.job_id == job.id
    assert claim.fencing_token != stale_token
    job.refresh_from_db()
    document.refresh_from_db()
    assert job.attempt_count == 1
    assert job.lease_expires_at is not None
    assert document.state == DocumentState.PROCESSING


@pytest.mark.django_db
def test_expiry_at_exact_boundary_is_expired():
    user = User.objects.create_user("boundary-user")
    now = timezone.now()
    document = Document.objects.create(
        digest="e" * 64,
        source_ref="private/e.pdf",
        submitted_by=user,
        state=DocumentState.PROCESSING,
    )
    job = ExtractionJob.objects.create(
        document=document,
        available_at=now,
        attempt_count=1,
        lease_expires_at=now,
    )

    assert reclaim_expired(now) == 1
    job.refresh_from_db()
    assert job.attempt_count == 1
    assert job.lease_expires_at is None
    assert job.available_at == now + timedelta(seconds=5)


@pytest.mark.django_db
def test_stale_retry_and_publication_have_no_effect():
    user = User.objects.create_user("stale-user")
    document = Document.objects.create(
        digest="1" * 64,
        source_ref="private/stale.pdf",
        submitted_by=user,
        state=DocumentState.QUEUE,
    )
    job = ExtractionJob.objects.create(
        document=document,
        available_at=timezone.now(),
        attempt_count=1,
        lease_expires_at=None,
    )
    claim = claim_next_job(timezone.now())
    assert claim is not None
    old_token = claim.fencing_token
    job.refresh_from_db()
    job.fencing_token = uuid.uuid4()
    job.save(update_fields=["fencing_token"])
    stale_retry_at = timezone.now() + timedelta(seconds=5)

    assert retry_claim((claim.job_id, claim.document_id, old_token), stale_retry_at) is False
    assert publish_candidate(
        claim.document_id,
        old_token,
        {"extractor_version": "rules-1.0.0", "schema_version": "1.0", "fields": {}},
        "stale",
    ) is False
    job.refresh_from_db()
    document.refresh_from_db()
    assert job.attempt_count == 2
    assert job.available_at <= timezone.now()
    assert document.state == DocumentState.PROCESSING
    assert not hasattr(document, "candidate")


@pytest.mark.django_db
def test_third_failed_claim_creates_once_only_fallback():
    user = User.objects.create_user("fallback-user")
    document = Document.objects.create(
        digest="2" * 64,
        source_ref="private/fallback.pdf",
        submitted_by=user,
        state=DocumentState.PROCESSING,
    )
    job = ExtractionJob.objects.create(
        document=document,
        available_at=timezone.now(),
        attempt_count=3,
        lease_expires_at=timezone.now() + timedelta(seconds=90),
    )

    assert finalize_failed_claim((job.id, document.id, job.fencing_token), "extraction_failed") is True
    document.refresh_from_db()
    job.refresh_from_db()
    assert document.state == DocumentState.NEEDS_REVIEW
    assert document.safe_error_code == "extraction_failed"
    assert job.completed_at is not None
    assert job.completed_outcome == "extraction_failed"
    assert document.candidate.fields.keys() == {
        "supplier_name",
        "invoice_number",
        "invoice_date",
        "due_date",
        "currency",
        "subtotal",
        "tax",
        "total",
    }


@pytest.mark.django_db
def test_disputed_oldest_job_does_not_block_next_healthy_job():
    user = User.objects.create_user("queue-user")
    disputed = Document.objects.create(
        digest="3" * 64,
        source_ref="private/disputed.pdf",
        submitted_by=user,
        state=DocumentState.QUEUE,
    )
    CandidateSnapshot.objects.create(
        document=disputed,
        extractor_version="rules-1.0.0",
        schema_version="1.0",
        fields={},
    )
    disputed_job = ExtractionJob.objects.create(
        document=disputed,
        available_at=timezone.now() - timedelta(seconds=10),
    )
    healthy = Document.objects.create(
        digest="4" * 64,
        source_ref="private/healthy.pdf",
        submitted_by=user,
        state=DocumentState.QUEUE,
    )
    healthy_job = ExtractionJob.objects.create(
        document=healthy,
        available_at=timezone.now() - timedelta(seconds=5),
    )

    claim = claim_next_job(timezone.now())

    assert claim is not None
    assert claim.document_id == healthy.id
    assert claim.job_id == healthy_job.id
    disputed_job.refresh_from_db()
    assert disputed_job.completed_at is None


def test_subprocess_payload_shape_rejects_wrong_or_partial_fields():
    from workbench.worker import validate_worker_payload

    assert validate_worker_payload({"reason": "no_text", "snapshot": None}) is True
    assert validate_worker_payload({"reason": None, "snapshot": {"extractor_version": "rules", "schema_version": "1.0", "fields": {}}}) is False
