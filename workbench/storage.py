import hashlib
import os
import uuid
from pathlib import Path

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone

from workbench.intake import validate_upload
from workbench.models import Document, ExtractionJob


def create_document_from_upload(upload, submitted_by):
    valid, reason = validate_upload(upload)
    if not valid:
        return None, reason
    upload.seek(0)
    data = upload.read()
    digest = hashlib.sha256(data).hexdigest()

    existing = Document.objects.filter(digest=digest).first()
    if existing:
        return existing, False

    root = Path(settings.PRIVATE_PDF_ROOT)
    root.mkdir(parents=True, exist_ok=True)
    opaque_id = uuid.uuid4()
    final_path = root / f"{opaque_id}.pdf"
    staged_path = root / f".{opaque_id}.tmp"
    staged_path.write_bytes(data)

    try:
        with transaction.atomic():
            os.replace(staged_path, final_path)
            document = Document.objects.create(
                id=opaque_id,
                digest=digest,
                source_ref=str(final_path),
                submitted_by=submitted_by,
            )
            ExtractionJob.objects.create(
                document=document,
                available_at=timezone.now(),
            )
    except IntegrityError:
        staged_path.unlink(missing_ok=True)
        final_path.unlink(missing_ok=True)
        existing = Document.objects.get(digest=digest)
        return existing, False
    return document, True
