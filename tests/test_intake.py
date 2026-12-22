from io import BytesIO

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from reportlab.pdfgen import canvas

from workbench.intake import validate_upload


def make_pdf(page_count=1, text="Supplier: Example"):
    stream = BytesIO()
    pdf = canvas.Canvas(stream)
    for index in range(page_count):
        pdf.drawString(72, 720, text if index == 0 else f"Page {index + 1}")
        pdf.showPage()
    pdf.save()
    return stream.getvalue()


@pytest.mark.parametrize("payload", [b"not a pdf", b"%PDF-malformed", b""])
def test_validate_upload_rejects_invalid_signature(payload):
    upload = SimpleUploadedFile("invoice.txt", payload, content_type="text/plain")
    assert validate_upload(upload)[0] is False


def test_validate_upload_accepts_pdf_with_pages():
    payload = make_pdf(page_count=2)
    upload = SimpleUploadedFile("invoice.txt", payload, content_type="application/octet-stream")
    valid, reason = validate_upload(upload)
    assert valid is True
    assert reason is None


def test_validate_upload_rejects_over_page_limit():
    payload = make_pdf(page_count=26)
    upload = SimpleUploadedFile("invoice.pdf", payload, content_type="application/pdf")
    valid, reason = validate_upload(upload)
    assert valid is False
    assert reason == "too_many_pages"


def test_validate_upload_rejects_over_size_limit():
    upload = SimpleUploadedFile("invoice.pdf", b"x" * (10 * 1024 * 1024 + 1))
    valid, reason = validate_upload(upload)
    assert valid is False
    assert reason == "file_too_large"
