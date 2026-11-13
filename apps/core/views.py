"""
ویوهای هسته: داشبورد و home.
"""

from django.contrib.auth.decorators import login_required
from django.shortcuts import render


@login_required
def home(request):
    """
    صفحه‌ی اصلی بعد از لاگین — داشبورد با آمار واقعی.
    """
    from apps.tasks.models import Task  # ایمپورت داخل تابع برای جلوگیری از circular import

    user = request.user

    # === آمار بر اساس نقش ===
    if user.is_admin_role:
        # مدیر/سرپرست: همه‌ی تسک‌ها
        tasks_qs = Task.objects.all()
        my_pending_tasks = 0
    else:
        # پرسنل: فقط تسک‌های خودش
        tasks_qs = Task.objects.filter(assigned_to=user)
        my_pending_tasks = tasks_qs.filter(
            status__in=[Task.Status.PENDING, Task.Status.IN_PROGRESS]
        ).count()

    # آمار مشترک
    stats = {
        "open_tasks": tasks_qs.filter(
            status__in=[Task.Status.PENDING, Task.Status.IN_PROGRESS]
        ).count(),
        "total_tasks": tasks_qs.count(),
        "done_tasks": tasks_qs.filter(status=Task.Status.DONE).count(),
        "overdue_tasks": sum(1 for t in tasks_qs if t.is_overdue),
    }

    context = {
        "user_role_display": user.get_role_display(),
        "is_admin_role": user.is_admin_role,
        "stats": stats,
        "my_pending_tasks": my_pending_tasks,
    }

    return render(request, "core/dashboard.html", context)