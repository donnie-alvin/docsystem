from django.contrib.auth.decorators import login_required
from django.http import HttpResponse


@login_required
def document_status(request):
    return HttpResponse("Document status", content_type="text/plain")
