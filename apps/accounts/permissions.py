from functools import wraps

from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect

from .models import UserRole


def role_required(*allowed_roles):
    """Protect a view with authentication and a role check."""
    allowed = set(allowed_roles)

    def decorator(view_func):
        @wraps(view_func)
        def wrapped(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect_to_login(request.get_full_path())
            if request.user.role not in allowed:
                raise PermissionDenied("You do not have permission to access this page.")
            return view_func(request, *args, **kwargs)

        return wrapped

    return decorator


def dashboard_redirect(user):
    if user.is_teacher:
        return redirect("accounts:teacher_dashboard")
    return redirect("accounts:student_dashboard")
