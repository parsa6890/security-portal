"""
ویوهای هسته: داشبورد و home.
"""

from django.contrib.auth.decorators import login_required
from django.shortcuts import render


@login_required
def home(request):
    """
    صفحه‌ی اصلی بعد از لاگین — داشبورد.
    """
    user = request.user

    # آمار ساده (بعداً با داده‌های واقعی جایگزین می‌شه)
    context = {
        "user_role_display": user.get_role_display(),
        "is_admin_role": user.is_admin_role,
    }

    return render(request, "core/dashboard.html", context)