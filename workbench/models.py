from django.db import models
from django.contrib.auth.models import User


class WorkbenchMarker(models.Model):
    name = models.CharField(max_length=100)


class RoleChoices(models.TextChoices):
    CLERK = "clerk", "Clerk"
    REVIEWER = "reviewer", "Reviewer"
    ANALYST = "analyst", "Analyst"
    ADMIN = "admin", "Admin"


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="workbench_profile")
    role = models.CharField(max_length=16, choices=RoleChoices.choices)
