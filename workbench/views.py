from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, render, redirect
from django.http import HttpResponse, Http404
from django.db import transaction
from django.views.decorators.http import require_POST
from django.core.paginator import Paginator
from django.urls import reverse

from workbench.auth import role_for
from workbench.forms import UploadForm, ReviewForm, RejectForm
from workbench.intake import validate_upload
from workbench.models import Document, DocumentState
from workbench.review import approve_document, reject_document, save_draft
from workbench.exporting import serialize_approved_payload
from workbench.models import ApplicationEvent, Correction
from workbench.storage import create_document_from_upload
from django.http import FileResponse
from pathlib import Path


def home(request):
    if not request.user.is_authenticated:
        return redirect("login")
    role = role_for(request)
    if role == "clerk":
        return redirect("document_status")
    if role == "reviewer":
        return redirect("reviewer_queue")
    if role == "analyst":
        return redirect("error_analysis")
    return redirect("document_status")


@login_required
def document_status(request):
    role = role_for(request)
    if role == "analyst":
        return HttpResponse("Forbidden", status=403)
    if role not in {"clerk", "reviewer", "admin"}:
        return HttpResponse("Forbidden", status=403)
    documents = Document.objects.all().order_by("-uploaded_at")
    if role == "clerk":
        documents = documents.defer("source_ref", "digest")
    page = Paginator(documents, 25).get_page(request.GET.get("page"))
    return render(request, "workbench/status.html", {
        "documents": page.object_list,
        "page": page,
        "duplicate": request.GET.get("duplicate") == "1",
        "receipt": request.GET.get("receipt"),
    })


@login_required
def upload(request):
    if role_for(request) not in {"clerk", "admin"}:
        return HttpResponse("Forbidden", status=403)
    form = UploadForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        document, result = create_document_from_upload(form.cleaned_data["pdf"], request.user)
        if isinstance(result, str):
            form.add_error("pdf", result)
        elif document:
            url = reverse("document_status")
            return redirect(f"{url}?receipt={document.id}&duplicate={'1' if result is False else '0'}")
    return render(request, "workbench/upload.html", {"form": form})


@login_required
def reviewer_queue(request):
    if role_for(request) not in {"reviewer", "admin"}:
        return HttpResponse("Forbidden", status=403)
    documents = Document.objects.filter(state=DocumentState.NEEDS_REVIEW).order_by("uploaded_at")
    reason = request.GET.get("reason")
    if reason:
        documents = documents.filter(safe_error_code=reason)
    return render(request, "workbench/queue.html", {"documents": documents})


@login_required
def review_detail(request, document_id):
    if role_for(request) not in {"reviewer", "admin"}:
        return HttpResponse("Forbidden", status=403)
    document = get_object_or_404(Document, pk=document_id)
    candidate = getattr(document, "candidate", None)
    draft = getattr(document, "draft", None)
    initial = {}
    if draft:
        initial.update(draft.fields)
        initial["other_note"] = draft.other_note
    elif candidate:
        for name, field in candidate.fields.items():
            initial[name] = field.get("value") if isinstance(field, dict) else None
    initial["revision"] = document.review_revision
    draft_form = ReviewForm(initial=initial)
    approval_form = ReviewForm(initial=initial)
    reject_form = RejectForm(initial={"revision": document.review_revision})
    return render(request, "workbench/review_detail.html", {
        "document": document,
        "candidate": candidate,
        "draft": draft,
        "draft_form": draft_form,
        "approval_form": approval_form,
        "reject_form": reject_form,
    })


@login_required
@require_POST
def save_review_draft(request, document_id):
    if role_for(request) not in {"reviewer", "admin"}:
        return HttpResponse("Forbidden", status=403)
    document = get_object_or_404(Document, pk=document_id)
    form = ReviewForm(request.POST)
    if not form.is_valid():
        return render(request, "workbench/review_detail.html", {
            "document": document,
            "candidate": getattr(document, "candidate", None),
            "draft": getattr(document, "draft", None),
            "draft_form": form,
            "approval_form": ReviewForm(initial=request.POST.dict()),
            "reject_form": RejectForm(initial={"revision": document.review_revision}),
            "errors": ["Correct the highlighted draft fields"],
        }, status=400)
    fields = {name: form.cleaned_data.get(name) or None for name in (
        "supplier_name", "invoice_number", "invoice_date", "due_date",
        "currency", "subtotal", "tax", "total",
    )}
    reasons = {name: form.cleaned_data.get(f"{name}_reason") for name in fields if form.cleaned_data.get(f"{name}_reason")}
    revision = form.cleaned_data["revision"]
    changed, status = save_draft(document, revision, fields, reasons, request.POST.get("other_note", ""), actor=request.user)
    if status == 409:
        return HttpResponse("Revision conflict; reload and reapply", status=409)
    if status == 400:
        return HttpResponse("Invalid correction reason", status=400)
    return render(request, "workbench/review_detail.html", {
        "document": document,
        "candidate": getattr(document, "candidate", None),
        "draft": getattr(document, "draft", None),
    })


@login_required
@require_POST
def approve(request, document_id):
    if role_for(request) not in {"reviewer", "admin"}:
        return HttpResponse("Forbidden", status=403)
    document = get_object_or_404(Document, pk=document_id)
    form = ReviewForm(request.POST)
    if not form.is_valid():
        return render(request, "workbench/review_detail.html", {
            "document": document,
            "candidate": getattr(document, "candidate", None),
            "draft": getattr(document, "draft", None),
            "draft_form": ReviewForm(initial=request.POST.dict()),
            "approval_form": form,
            "reject_form": RejectForm(initial={"revision": document.review_revision}),
            "errors": ["Correct the highlighted approval fields"],
        }, status=400)
    revision = form.cleaned_data["revision"]
    if revision != document.review_revision:
        return HttpResponse("Revision conflict; reload and reapply", status=409)
    payload = {name: form.cleaned_data.get(name) or None for name in (
        "supplier_name", "invoice_number", "invoice_date", "due_date",
        "currency", "subtotal", "tax", "total",
    )}
    reasons = {name: form.cleaned_data.get(f"{name}_reason") for name in payload if form.cleaned_data.get(f"{name}_reason")}
    approval, errors = approve_document(
        document,
        request.user,
        revision,
        payload,
        reasons,
        form.cleaned_data.get("other_note", ""),
    )
    if not approval:
        return render(request, "workbench/review_detail.html", {
            "document": document,
            "candidate": getattr(document, "candidate", None),
            "draft": getattr(document, "draft", None),
            "errors": errors,
        }, status=400)
    return HttpResponse("Approved", status=200)


@login_required
@require_POST
def reject(request, document_id):
    if role_for(request) not in {"reviewer", "admin"}:
        return HttpResponse("Forbidden", status=403)
    document = get_object_or_404(Document, pk=document_id)
    form = RejectForm(request.POST)
    if not form.is_valid():
        return render(request, "workbench/review_detail.html", {
            "document": document,
            "candidate": getattr(document, "candidate", None),
            "draft": getattr(document, "draft", None),
            "draft_form": ReviewForm(),
            "approval_form": ReviewForm(),
            "reject_form": form,
            "errors": ["Correct the rejection fields"],
        }, status=400)
    revision = form.cleaned_data["revision"]
    changed, status = reject_document(document, request.user, revision, form.cleaned_data["reason"])
    if status != 200:
        return HttpResponse("Reject conflict or invalid reason", status=status)
    return HttpResponse("Rejected", status=200)


@login_required
def export(request, document_id):
    if role_for(request) not in {"reviewer", "admin"}:
        return HttpResponse("Forbidden", status=403)
    document = get_object_or_404(Document, pk=document_id)
    if document.state != DocumentState.APPROVED:
        raise Http404
    approval = getattr(document, "approval", None)
    if approval is None:
        raise Http404
    body = serialize_approved_payload(document, approval)
    ApplicationEvent.objects.create(document=document, actor=request.user, event_type="export")
    response = HttpResponse(body.encode("utf-8"), content_type="application/json")
    response["Content-Disposition"] = f'attachment; filename="{document.id}.json"'
    response["Cache-Control"] = "no-store"
    return response


@login_required
def error_analysis(request):
    if role_for(request) not in {"analyst", "admin"}:
        return HttpResponse("Forbidden", status=403)
    field_name = request.GET.get("field")
    reason = request.GET.get("reason")
    queryset = Document.objects.filter(state=DocumentState.APPROVED).select_related("approval")
    start = request.GET.get("start")
    end = request.GET.get("end")
    extractor_version = request.GET.get("extractor_version")
    from datetime import date
    try:
        if start:
            date.fromisoformat(start)
        if end:
            date.fromisoformat(end)
    except ValueError:
        return HttpResponse("Invalid UTC approval date", status=400)
    if start and end and end < start:
        return HttpResponse("Approval end date precedes start date", status=400)
    if start:
        queryset = queryset.filter(approval__approved_at__date__gte=start)
    if end:
        queryset = queryset.filter(approval__approved_at__date__lte=end)
    if extractor_version:
        queryset = queryset.filter(approval__extractor_version=extractor_version)
        corrections = Correction.objects.filter(document__in=queryset)
    else:
        corrections = Correction.objects.filter(document__in=queryset)
    corrections = corrections.filter(document__in=queryset)
    base_count = queryset.count()
    corrections = Correction.objects.filter(document__in=queryset)
    if field_name:
        corrections = corrections.filter(field_name=field_name)
    if reason:
        corrections = corrections.filter(reason=reason)
    if field_name:
        denominator = base_count
    else:
        denominator = base_count * 8
    numerator = corrections.values("document_id", "field_name").distinct().count()
    if field_name:
        numerator = corrections.values("document_id").distinct().count()
    return render(request, "workbench/error_analysis.html", {
        "base_count": denominator,
        "numerator": numerator,
        "field_name": field_name or "all",
        "reason": reason,
    })


@login_required
def protected_pdf(request, document_id):
    if role_for(request) not in {"reviewer", "admin"}:
        return HttpResponse("Forbidden", status=403)
    document = get_object_or_404(Document, pk=document_id)
    path = Path(document.source_ref)
    if not path.is_file():
        raise Http404
    response = FileResponse(path.open("rb"), content_type="application/pdf")
    response["X-Content-Type-Options"] = "nosniff"
    response["Cache-Control"] = "no-store"
    return response
