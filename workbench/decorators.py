from functools import wraps

from django.core.exceptions import PermissionDenied

from workbench.auth import role_for


def require_roles(*roles):
    allowed = set(roles)

    def decorator(view):
        @wraps(view)
        def wrapped(request, *args, **kwargs):
            role = role_for(request)
            if role not in allowed and not (role == "admin" and "admin" not in allowed):
                raise PermissionDenied
            return view(request, *args, **kwargs)
        return wrapped
    return decorator
