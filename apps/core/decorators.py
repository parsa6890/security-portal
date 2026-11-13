"""
دکوراتورها و میکسین‌های کنترل دسترسی بر اساس نقش.
"""

from functools import wraps
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.contrib.auth.mixins import LoginRequiredMixin


def role_required(*allowed_roles):
    """
    دکوراتور برای ویوهای تابعی که فقط به نقش‌های مشخص اجازه دسترسی می‌ده.

    مثال:
        @role_required("manager")
        def my_view(request): ...

        @role_required("manager", "supervisor")
        def another_view(request): ...
    """
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def _wrapped(request, *args, **kwargs):
            user = request.user
            if not user.is_authenticated:
                raise PermissionDenied("دسترسی غیرمجاز")
            # superuser همیشه دسترسی داره
            if user.is_superuser or user.role in allowed_roles:
                return view_func(request, *args, **kwargs)
            raise PermissionDenied("شما به این بخش دسترسی ندارید.")
        return _wrapped
    return decorator


class RoleRequiredMixin(LoginRequiredMixin):
    """
    میکسین برای CBV که فقط به نقش‌های مشخص اجازه دسترسی می‌ده.

    مثال:
        class MyView(RoleRequiredMixin, View):
            allowed_roles = ["manager", "supervisor"]
    """
    allowed_roles = []

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return super().dispatch(request, *args, **kwargs)
        if not (request.user.is_superuser or request.user.role in self.allowed_roles):
            raise PermissionDenied("شما به این بخش دسترسی ندارید.")
        return super().dispatch(request, *args, **kwargs)


class ManagerRequiredMixin(RoleRequiredMixin):
    """فقط مدیر حراست"""
    allowed_roles = ["manager"]


class AdminRoleRequiredMixin(RoleRequiredMixin):
    """مدیر یا سرپرست"""
    allowed_roles = ["manager", "supervisor"]