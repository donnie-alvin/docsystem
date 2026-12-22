from django.contrib.auth import views as auth_views
from django.urls import path

from workbench.views import document_status, upload

urlpatterns = [
    path("login/", auth_views.LoginView.as_view(template_name="workbench/login.html"), name="login"),
    path("documents/", document_status, name="document_status"),
    path("upload/", upload, name="upload"),
]
