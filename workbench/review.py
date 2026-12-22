from django.db import transaction
from django.utils import timezone

from workbench.canonical import normalize_date, normalize_money, validate_payload
from workbench.models import ApplicationEvent, Approval, Correction, DocumentState, ReviewDraft


CORRECTION_REASONS = {
    "missing_extraction",
    "ambiguous_source",
    "wrong_value",
    "normalization",
    "manual_no_text",
    "manual_extraction_failed",
    "other",
}


@transaction.atomic
def save_draft(document, submitted_revision, fields, reasons, other_note=""):
    locked = type(document).objects.select_for_update().get(pk=document.pk)
    if submitted_revision != locked.review_revision:
        return False, 409
    draft, _ = ReviewDraft.objects.select_for_update().get_or_create(document=locked)
    if draft.revision != submitted_revision:
        return False, 409
    if reasons:
        for field, reason in reasons.items():
            if reason not in CORRECTION_REASONS:
                return False, 400
            if reason == "other" and not other_note.strip():
                return False, 400
    draft.fields = fields
    draft.correction_reasons = reasons
    draft.other_note = other_note
    draft.revision = locked.review_revision
    draft.save(update_fields=["fields", "correction_reasons", "other_note", "revision", "updated_at"])
    ApplicationEvent.objects.create(document=locked, actor=None, event_type="draft_save")
    return True, 200


@transaction.atomic
def approve_document(document, reviewer, submitted_revision, payload, reasons=None, other_note=""):
    locked = type(document).objects.select_for_update().get(pk=document.pk)
    if submitted_revision != locked.review_revision:
        return None, ["Document revision changed; reload and reapply"]
    if locked.state != DocumentState.NEEDS_REVIEW:
        return None, ["Document is not reviewable"]
    errors = validate_payload(payload)
    if errors:
        return None, errors

    reasons = reasons or {}
    candidate = getattr(locked, "candidate", None)
    if candidate:
        for field_name, initial in candidate.fields.items():
            initial_value = initial.get("value")
            final_value = payload.get(field_name)
            if initial_value != final_value:
                reason = reasons.get(field_name)
                if reason not in CORRECTION_REASONS:
                    errors.append(f"{field_name} requires a correction reason")
                elif reason == "other" and not other_note.strip():
                    errors.append("other requires a reviewer note")
    if errors:
        return None, errors

    frozen = dict(payload)
    frozen["due_date"] = normalize_date(payload.get("due_date")) if payload.get("due_date") else None
    frozen["subtotal"] = normalize_money(payload["subtotal"]) if payload.get("subtotal") is not None else None
    frozen["tax"] = normalize_money(payload["tax"]) if payload.get("tax") is not None else None
    frozen["total"] = normalize_money(payload["total"])

    approval = Approval.objects.create(
        document=locked,
        reviewer=reviewer,
        review_revision=locked.review_revision,
        payload=frozen,
    )
    locked.review_revision += 1
    locked.state = DocumentState.APPROVED
    locked.save(update_fields=["review_revision", "state"])
    ApplicationEvent.objects.create(document=locked, actor=reviewer, event_type="approved")

    candidate = getattr(locked, "candidate", None)
    if candidate:
        for field_name, initial in candidate.fields.items():
            initial_value = initial.get("value")
            final_value = frozen[field_name]
            if initial_value != final_value:
                Correction.objects.create(
                    document=locked,
                    field_name=field_name,
                    initial_value=initial_value,
                    final_value=final_value,
                    reason=reasons.get(field_name, "other"),
                    note=other_note if reasons.get(field_name) == "other" else "",
                    review_revision=locked.review_revision,
                )
    return approval, []


@transaction.atomic
def reject_document(document, reviewer, submitted_revision, reason):
    locked = type(document).objects.select_for_update().get(pk=document.pk)
    if submitted_revision != locked.review_revision:
        return False, 409
    if locked.state != DocumentState.NEEDS_REVIEW:
        return False, 400
    if not reason or len(reason.strip()) > 500:
        return False, 400
    locked.review_revision += 1
    locked.state = DocumentState.REJECTED
    locked.save(update_fields=["review_revision", "state"])
    ApplicationEvent.objects.create(document=locked, actor=reviewer, event_type="rejected")
    return True, 200
