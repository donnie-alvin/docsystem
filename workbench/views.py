from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.http import HttpResponse

from workbench.auth import role_for
from workbench.forms import UploadForm
from workbench.intake import validate_upload
from workbench.models import Document


@login_required
def document_status(request):
    if role_for(request) not in {"clerk", "reviewer", "analyst", "admin"}:
        return HttpResponse("Forbidden", status=403)
    return render(request, "workbench/status.html", {"documents": []})


@login_required
def upload(request):
    if role_for(request) not in {"clerk", "admin"}:
        return HttpResponse("Forbidden", status=403)
    form = UploadForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        valid, reason = validate_upload(form.cleaned_data["pdf"])
        if not valid:
            form.add_error("pdf", reason)
    return render(request, "workbench/upload.html", {"form": form})
