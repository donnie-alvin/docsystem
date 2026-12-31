from datetime import timedelta

import pytest
from django.contrib.auth.models import User
from django.http import Http404

from workbench.models import CandidateSnapshot, Document, DocumentState, ReviewDraft
from workbench.review import approve_document, save_draft
from workbench.forms import ReviewForm, RejectForm


def sample_fields():
    return {
        "supplier_name": {"status": "extracted", "value": "Example Supplies", "page": 1, "snippet": "Supplier", "alternatives": []},
        "invoice_number": {"status": "extracted", "value": "INV-1042", "page": 1, "snippet": "Invoice", "alternatives": []},
        "invoice_date": {"status": "extracted", "value": "2026-12-18", "page": 1, "snippet": "Date", "alternatives": []},
        "due_date": {"status": "missing", "value": None, "page": None, "snippet": None, "alternatives": []},
        "currency": {"status": "extracted", "value": "USD", "page": 1, "snippet": "Currency", "alternatives": []},
        "subtotal": {"status": "extracted", "value": "100.00", "page": 1, "snippet": "Subtotal", "alternatives": []},
        "tax": {"status": "extracted", "value": "15.00", "page": 1, "snippet": "Tax", "alternatives": []},
        "total": {"status": "extracted", "value": "115.00", "page": 1, "snippet": "Total", "alternatives": []},
    }


@pytest.mark.django_db
def test_stale_draft_revision_is_conflict():
    user = User.objects.create_user("reviewer")
    document = Document.objects.create(digest="c"*64, source_ref="private/c.pdf", submitted_by=user, state=DocumentState.NEEDS_REVIEW)
    CandidateSnapshot.objects.create(document=document, extractor_version="rules-1.0.0", fields=sample_fields())
    draft = ReviewDraft.objects.create(document=document, revision=1)

    changed, status = save_draft(document, 0, {"supplier_name": "Example Supplies"}, {})
    assert status == 409
    draft.refresh_from_db()
    assert draft.revision == 1


@pytest.mark.django_db
def test_approval_freezes_valid_payload():
    user = User.objects.create_user("reviewer")
    document = Document.objects.create(digest="d"*64, source_ref="private/d.pdf", submitted_by=user, state=DocumentState.NEEDS_REVIEW)
    CandidateSnapshot.objects.create(document=document, extractor_version="rules-1.0.0", fields=sample_fields())
    payload = {
        "supplier_name": "Example Supplies",
        "invoice_number": "INV-1042",
        "invoice_date": "2026-12-18",
        "due_date": None,
        "currency": "USD",
        "subtotal": "100.00",
        "tax": "15.00",
        "total": "115.00",
    }
    approval, errors = approve_document(document, user, 0, payload)
    assert approval is not None
    assert errors == []
    document.refresh_from_db()
    assert document.state == DocumentState.APPROVED


@pytest.mark.django_db
def test_approval_requires_correction_reason_for_changed_field():
    user = User.objects.create_user("reviewer")
    document = Document.objects.create(digest="g"*64, source_ref="private/g.pdf", submitted_by=user, state=DocumentState.NEEDS_REVIEW)
    CandidateSnapshot.objects.create(document=document, extractor_version="rules-1.0.0", fields=sample_fields())
    payload = {
        "supplier_name": "Different Supplies",
        "invoice_number": "INV-1042",
        "invoice_date": "2026-12-18",
        "due_date": None,
        "currency": "USD",
        "subtotal": "100.00",
        "tax": "15.00",
        "total": "115.00",
    }
    approval, errors = approve_document(document, user, 0, payload)
    assert approval is None
    assert "supplier_name requires a correction reason" in errors


def test_review_form_accepts_explicit_cleared_value_and_rejects_missing_revision():
    form = ReviewForm(data={"revision": "0", "invoice_number": ""})
    assert form.is_valid()
    assert form.cleaned_data["invoice_number"] == ""
    assert not ReviewForm(data={"invoice_number": "INV-1"}).is_valid()


def test_reject_form_rejects_whitespace_and_excess_length():
    assert not RejectForm(data={"revision": "0", "reason": "   "}).is_valid()
    assert not RejectForm(data={"revision": "0", "reason": "x" * 501}).is_valid()
