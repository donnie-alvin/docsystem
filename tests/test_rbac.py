import pytest
from django.contrib.auth.models import User
from django.core.exceptions import PermissionDenied

from workbench.auth import role_for
from workbench.decorators import require_roles


@pytest.mark.django_db
@pytest.mark.parametrize("role", ["clerk", "reviewer", "analyst", "admin"])
def test_role_for_returns_profile_role(role):
    user = User.objects.create_user(username=f"user-{role}")
    from workbench.models import UserProfile

    UserProfile.objects.create(user=user, role=role)
    class Request:
        pass

    request = Request()
    request.user = user
    assert role_for(request) == role


@pytest.mark.django_db
def test_require_roles_denies_forbidden_role(rf):
    user = User(username="clerk")
    user.save()
    from workbench.models import UserProfile

    UserProfile.objects.create(user=user, role="clerk")

    @require_roles("reviewer")
    def protected(request):
        return "allowed"

    request = rf.get("/")
    request.user = user
    with pytest.raises(PermissionDenied):
        protected(request)
