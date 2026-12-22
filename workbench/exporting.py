import json


def serialize_approved_payload(document, approval):
    approved_at = approval.approved_at.isoformat(timespec="seconds").replace("+00:00", "Z")
    payload = {
        "schema_version": "1.0",
        "document_id": str(document.id),
        "extractor_version": "rules-1.0.0",
        "approval": {
            "approved_at": approved_at,
            "reviewer_id": str(approval.reviewer_id),
            "review_revision": approval.review_revision,
        },
        "fields": approval.payload,
    }
    return json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
