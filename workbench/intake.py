from io import BytesIO
from django.conf import settings
from django.core.files.uploadedfile import UploadedFile
from pypdf import PdfReader
from pypdf.errors import PdfReadError


def validate_upload(upload: UploadedFile):
    size = getattr(upload, "size", None)
    if size is not None and size > settings.MAX_UPLOAD_BYTES:
        return False, "file_too_large"

    upload.seek(0)
    data = upload.read()
    upload.seek(0)
    if len(data) > settings.MAX_UPLOAD_BYTES:
        return False, "file_too_large"
    if not data.startswith(b"%PDF-"):
        return False, "invalid_pdf_signature"

    try:
        reader = PdfReader(BytesIO(data))
        if reader.is_encrypted:
            return False, "encrypted_pdf"
        if len(reader.pages) == 0:
            return False, "zero_pages"
        if len(reader.pages) > settings.MAX_PDF_PAGES:
            return False, "too_many_pages"
        return True, None
    except (PdfReadError, ValueError, TypeError):
        return False, "malformed_pdf"
