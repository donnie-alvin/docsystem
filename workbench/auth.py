from django.contrib.auth.models import AnonymousUser


def role_for(request):
    user = getattr(request, "user", None)
    if not user or isinstance(user, AnonymousUser) or not user.is_authenticated:
        return None
    profile = getattr(user, "workbench_profile", None)
    return profile.role if profile else None
