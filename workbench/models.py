from django.db import models
from django.contrib.auth.models import User
from django.conf import settings
import uuid


class WorkbenchMarker(models.Model):
    name = models.CharField(max_length=100)


class RoleChoices(models.TextChoices):
    CLERK = "clerk", "Clerk"
    REVIEWER = "reviewer", "Reviewer"
    ANALYST = "analyst", "Analyst"
    ADMIN = "admin", "Admin"


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="workbench_profile")
    role = models.CharField(max_length=16, choices=RoleChoices.choices)


class DocumentState(models.TextChoices):
    QUEUE = "queued", "Queued"
    PROCESSING = "processing", "Processing"
    NEEDS_REVIEW = "needs_review", "Needs review"
    APPROVED = "approved", "Approved"
    REJECTED = "rejected", "Rejected"


class Document(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    digest = models.CharField(max_length=64, unique=True)
    source_ref = models.CharField(max_length=255)
    state = models.CharField(max_length=20, choices=DocumentState.choices, default=DocumentState.QUEUE)
    safe_error_code = models.CharField(max_length=64, null=True, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    review_revision = models.IntegerField(default=0)
    submitted_by = models.ForeignKey(User, on_delete=models.PROTECT)


class ExtractionJob(models.Model):
    document = models.OneToOneField(Document, on_delete=models.CASCADE, related_name="job")
    available_at = models.DateTimeField()
    attempt_count = models.IntegerField(default=0)
    lease_expires_at = models.DateTimeField(null=True, blank=True)
    fencing_token = models.UUIDField(default=uuid.uuid4)
    completed_at = models.DateTimeField(null=True, blank=True)
    completed_outcome = models.CharField(max_length=64, null=True, blank=True)


class CandidateSnapshot(models.Model):
    document = models.OneToOneField(Document, on_delete=models.PROTECT, related_name="candidate")
    extractor_version = models.CharField(max_length=64)
    schema_version = models.CharField(max_length=16, default="1.0")
    fields = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)


class ReviewDraft(models.Model):
    document = models.OneToOneField(Document, on_delete=models.PROTECT, related_name="draft")
    revision = models.IntegerField(default=0)
    fields = models.JSONField(default=dict)
    correction_reasons = models.JSONField(default=dict)
    other_note = models.CharField(max_length=500, blank=True)
    updated_at = models.DateTimeField(auto_now=True)


class Approval(models.Model):
    document = models.OneToOneField(Document, on_delete=models.PROTECT, related_name="approval")
    approved_at = models.DateTimeField(auto_now_add=True)
    reviewer = models.ForeignKey(User, on_delete=models.PROTECT)
    review_revision = models.IntegerField()
    payload = models.JSONField()
    extractor_version = models.CharField(max_length=64, null=True, blank=True)
    candidate_schema_version = models.CharField(max_length=16, null=True, blank=True)
    legacy_export_payload = models.JSONField(null=True, blank=True)
    export_payload = models.JSONField(null=True, blank=True)


class ApplicationEvent(models.Model):
    document = models.ForeignKey(Document, null=True, blank=True, on_delete=models.PROTECT)
    actor = models.ForeignKey(User, null=True, blank=True, on_delete=models.PROTECT)
    event_type = models.CharField(max_length=64)
    timestamp = models.DateTimeField(auto_now_add=True)
    details = models.JSONField(null=True, blank=True)


class Correction(models.Model):
    document = models.ForeignKey(Document, on_delete=models.PROTECT, related_name="corrections")
    field_name = models.CharField(max_length=32)
    initial_value = models.JSONField(null=True)
    final_value = models.JSONField(null=True)
    reason = models.CharField(max_length=64)
    note = models.CharField(max_length=500, blank=True)
    review_revision = models.IntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
