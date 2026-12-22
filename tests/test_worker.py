from datetime import timedelta

import pytest
from django.contrib.auth.models import User
from django.utils import timezone

from workbench.models import Document, ExtractionJob
from workbench.worker import publish_candidate, reclaim_expired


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
    assert job.attempt_count == 2
    assert job.lease_expires_at is None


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
