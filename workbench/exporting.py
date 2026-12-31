import json


def serialize_approved_payload(document, approval):
    approved_at = approval.approved_at.isoformat(timespec="seconds").replace("+00:00", "Z")
    extractor_version = approval.extractor_version or "unknown"
    schema_version = approval.candidate_schema_version or "1.0"
    payload = {
        "schema_version": schema_version,
        "document_id": str(document.id),
        "extractor_version": extractor_version,
        "approval": {
            "approved_at": approved_at,
            "reviewer_id": str(approval.reviewer_id),
            "review_revision": approval.review_revision,
        },
        "fields": approval.payload,
    }
    return json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
