"""
ویوهای هسته: داشبورد و صفحات خطا.
"""

from django.contrib.auth.decorators import login_required
from django.shortcuts import render


@login_required
def home(request):
    """داشبورد"""
    from apps.tasks.models import Task

    user = request.user

    if user.is_admin_role:
        tasks_qs = Task.objects.all()
        my_pending_tasks = 0
    else:
        tasks_qs = Task.objects.filter(assigned_to=user)
        my_pending_tasks = tasks_qs.filter(
            status__in=[Task.Status.PENDING, Task.Status.IN_PROGRESS]
        ).count()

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


# === صفحات خطا ===

def error_403(request, exception=None):
    return render(request, "errors/403.html", status=403)


def error_404(request, exception=None):
    return render(request, "errors/404.html", status=404)


def error_500(request):
    return render(request, "errors/500.html", status=500)