import json

import pytest
from django.contrib.auth.models import User

from workbench.exporting import serialize_approved_payload
from workbench.models import Approval, Document, DocumentState


@pytest.mark.django_db
def test_export_serializer_is_stable():
    user = User.objects.create_user("reviewer")
    document = Document.objects.create(digest="e"*64, source_ref="private/e.pdf", submitted_by=user, state=DocumentState.APPROVED)
    approval = Approval.objects.create(
        document=document,
        reviewer=user,
        review_revision=1,
        payload={
            "supplier_name": "Example Supplies",
            "invoice_number": "INV-1042",
            "invoice_date": "2026-12-18",
            "due_date": None,
            "currency": "USD",
            "subtotal": "100.00",
            "tax": "15.00",
            "total": "115.00",
        },
    )
    first = serialize_approved_payload(document, approval)
    second = serialize_approved_payload(document, approval)
    assert first == second
    parsed = json.loads(first)
    assert parsed["document_id"] == str(document.id)
    assert parsed["fields"]["total"] == "115.00"


@pytest.mark.django_db
def test_legacy_export_uses_frozen_payload_not_mutable_candidate():
    user = User.objects.create_user("legacy-exporter")
    document = Document.objects.create(
        digest="f" * 64,
        source_ref="private/legacy.pdf",
        submitted_by=user,
        state=DocumentState.APPROVED,
    )
    approval = Approval.objects.create(
        document=document,
        reviewer=user,
        review_revision=1,
        payload={"supplier_name": "Frozen Supplies", "total": "115.00"},
        extractor_version=None,
        candidate_schema_version=None,
        legacy_export_payload={
            "schema_version": "1.0",
            "document_id": str(document.id),
            "extractor_version": "rules-1.0.0",
            "approval": {
                "approved_at": "2026-12-31T19:00:00Z",
                "reviewer_id": str(user.id),
                "review_revision": 1,
            },
            "fields": {"supplier_name": "Frozen Supplies", "total": "115.00"},
        },
    )

    body = serialize_approved_payload(document, approval)

    parsed = json.loads(body)
    assert parsed["schema_version"] == "1.0"
    assert parsed["extractor_version"] == "rules-1.0.0"
    assert parsed["fields"]["supplier_name"] == "Frozen Supplies"
