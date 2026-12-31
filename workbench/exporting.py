import json


def serialize_approved_payload(document, approval):
    if approval.legacy_export_payload:
        return json.dumps(
            approval.legacy_export_payload,
            sort_keys=True,
            ensure_ascii=False,
            separators=(",", ":"),
        )
    if approval.export_payload:
        return json.dumps(
            approval.export_payload,
            sort_keys=True,
            ensure_ascii=False,
            separators=(",", ":"),
        )
    approved_at = approval.approved_at.isoformat(timespec="seconds").replace("+00:00", "Z")
    extractor_version = approval.extractor_version
    schema_version = approval.candidate_schema_version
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
