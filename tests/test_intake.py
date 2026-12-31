from io import BytesIO

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from reportlab.pdfgen import canvas

from workbench.intake import validate_upload
from workbench.storage import create_document_from_upload
from django.contrib.auth.models import User
from django.test import override_settings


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


@pytest.mark.django_db
@override_settings(PRIVATE_PDF_ROOT="/tmp/docsystem-test-pdfs")
def test_duplicate_upload_returns_existing_document(tmp_path, settings):
    settings.PRIVATE_PDF_ROOT = str(tmp_path)
    user = User.objects.create_user("clerk")
    payload = make_pdf()
    first_upload = SimpleUploadedFile("a.txt", payload, content_type="application/octet-stream")
    first, first_created = create_document_from_upload(first_upload, user)
    second_upload = SimpleUploadedFile("b.pdf", payload, content_type="application/pdf")
    second, second_created = create_document_from_upload(second_upload, user)
    assert first.pk == second.pk
    assert first_created is True
    assert second_created is False
