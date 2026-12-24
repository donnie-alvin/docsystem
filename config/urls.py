from django.contrib.auth import views as auth_views
from django.urls import path
from django.views.generic.base import RedirectView

from workbench.views import approve, document_status, error_analysis, export, protected_pdf, review_detail, reviewer_queue, reject, save_review_draft, upload

urlpatterns = [
    path("", RedirectView.as_view(pattern_name="login", permanent=False), name="home"),
    path("login/", auth_views.LoginView.as_view(template_name="workbench/login.html"), name="login"),
    path("documents/", document_status, name="document_status"),
    path("upload/", upload, name="upload"),
    path("review/", reviewer_queue, name="reviewer_queue"),
    path("documents/<uuid:document_id>/", review_detail, name="review_detail"),
    path("documents/<uuid:document_id>/draft/", save_review_draft, name="save_review_draft"),
    path("documents/<uuid:document_id>/approve/", approve, name="approve"),
    path("documents/<uuid:document_id>/reject/", reject, name="reject"),
    path("documents/<uuid:document_id>/export.json", export, name="export"),
    path("error-analysis/", error_analysis, name="error_analysis"),
    path("documents/<uuid:document_id>/source.pdf", protected_pdf, name="protected_pdf"),
]
