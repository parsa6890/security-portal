"""
ویوهای وظایف.
"""
from .exports import export_tasks_excel
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from apps.core.decorators import role_required
from apps.core.middleware import ActivityLogMiddleware

from .forms import TaskCreateForm, TaskReportForm
from .models import Task


# ============================================================
# ویوهای مدیر/سرپرست
# ============================================================

@role_required("manager", "supervisor")
def task_list(request):
    """لیست همه‌ی تسک‌ها (مدیر/سرپرست)"""
    tasks = Task.objects.select_related("assigned_to", "created_by").all()

    # فیلتر ساده
    status_filter = request.GET.get("status")
    if status_filter and status_filter in dict(Task.Status.choices):
        tasks = tasks.filter(status=status_filter)

    ActivityLogMiddleware.log(request, "view", "مشاهده لیست وظایف")

    return render(request, "tasks/task_list.html", {
        "tasks": tasks,
        "status_choices": Task.Status.choices,
        "current_status": status_filter or "",
    })


@login_required
def task_create(request):
    """
    ایجاد تسک جدید.
    - مدیر: برای همه (شامل خودش)
    - سرپرست: برای سرپرست/پرسنل (شامل خودش، نه مدیر)
    - پرسنل: فقط برای خودش
    """
    if request.method == "POST":
        form = TaskCreateForm(request.POST, current_user=request.user)
        if form.is_valid():
            task = form.save(commit=False)
            task.created_by = request.user

            # برای پرسنل، همیشه assigned_to = خودش
            if request.user.role == "guard":
                task.assigned_to = request.user

            task.save()
            ActivityLogMiddleware.log(
                request, "create", f"ایجاد وظیفه: {task.title}"
            )
            messages.success(request, f"وظیفه «{task.title}» با موفقیت ایجاد شد.")

            # پرسنل رو به my_tasks بفرست، بقیه به task_list
            if request.user.role == "guard":
                return redirect("tasks:my_tasks")
            return redirect("tasks:task_list")
    else:
        form = TaskCreateForm(current_user=request.user)

    return render(request, "tasks/task_form.html", {
        "form": form,
        "title": "ایجاد وظیفه جدید",
    })


@login_required
def task_update(request, pk):
    """ویرایش تسک — فقط سازنده یا مدیر/سرپرست"""
    task = get_object_or_404(Task.objects.select_related("assigned_to"), pk=pk)

    # دسترسی: مدیر/سرپرست همه رو، پرسنل فقط وظایفی که خودش ساخته
    if not request.user.is_admin_role and task.created_by_id != request.user.id:
        raise PermissionDenied("شما اجازه ویرایش این وظیفه را ندارید.")

    # سرپرست نمی‌تونه وظایفی که مدیر ساخته رو ویرایش کنه
    if request.user.role == "supervisor" and task.created_by.role == "manager":
        raise PermissionDenied("شما اجازه ویرایش وظایف ایجادشده توسط مدیر را ندارید.")

    if request.method == "POST":
        form = TaskCreateForm(request.POST, instance=task, current_user=request.user)
        if form.is_valid():
            form.save()
            ActivityLogMiddleware.log(
                request, "update", f"ویرایش وظیفه: {task.title}"
            )
            messages.success(request, "وظیفه با موفقیت ویرایش شد.")
            return redirect("tasks:task_list")
    else:
        form = TaskCreateForm(instance=task, current_user=request.user)

    return render(request, "tasks/task_form.html", {
        "form": form,
        "title": "ویرایش وظیفه",
        "task": task,
    })


@role_required("manager", "supervisor")
def task_delete(request, pk):
    """حذف نرم تسک (soft delete)"""
    task = get_object_or_404(Task, pk=pk)

    if request.method == "POST":
        task.soft_delete(request.user)
        ActivityLogMiddleware.log(
            request, "delete", f"حذف وظیفه: {task.title}"
        )
        messages.success(request, "وظیفه با موفقیت حذف شد.")
        return redirect("tasks:task_list")

    return render(request, "tasks/task_confirm_delete.html", {"task": task})


# ============================================================
# ویوهای پرسنل (فقط تسک‌های خودش)
# ============================================================

@login_required
def my_tasks(request):
    """لیست تسک‌های خود کاربر (پرسنل)"""
    tasks = Task.objects.select_related("created_by").filter(
        assigned_to=request.user
    )

    ActivityLogMiddleware.log(request, "view", "مشاهده وظایف خودم")

    return render(request, "tasks/my_tasks.html", {"tasks": tasks})


@login_required
def task_detail(request, pk):
    """
    جزئیات تسک — امنیت: پرسنل فقط تسک خودش رو می‌بینه.
    """
    task = get_object_or_404(
        Task.objects.select_related("assigned_to", "created_by"), pk=pk
    )

    # بررسی دسترسی: مدیر/سرپرست همه رو، پرسنل فقط خودش رو
    if not (request.user.is_admin_role or task.assigned_to_id == request.user.id):
        ActivityLogMiddleware.log(
            request, "view", f"تلاش غیرمجاز برای مشاهده وظیفه #{pk}"
        )
        raise PermissionDenied("شما به این وظیفه دسترسی ندارید.")

    is_owner = task.assigned_to_id == request.user.id
    can_edit_report = is_owner and task.status not in (
        Task.Status.DONE, Task.Status.CANCELLED
    )

    ActivityLogMiddleware.log(request, "view", f"مشاهده وظیفه: {task.title}")

    return render(request, "tasks/task_detail.html", {
        "task": task,
        "is_owner": is_owner,
        "can_edit_report": can_edit_report,
    })


@login_required
def task_report(request, pk):
    """ثبت گزارش کار توسط پرسنل (فقط برای تسک خودش)"""
    task = get_object_or_404(Task, pk=pk)

    if task.assigned_to_id != request.user.id:
        raise PermissionDenied("شما فقط می‌توانید برای وظایف خود گزارش ثبت کنید.")

    if task.status in (Task.Status.DONE, Task.Status.CANCELLED):
        messages.warning(request, "این وظیفه بسته شده و قابل ویرایش نیست.")
        return redirect("tasks:task_detail", pk=pk)

    if request.method == "POST":
        form = TaskReportForm(request.POST, instance=task)
        if form.is_valid():
            t = form.save(commit=False)
            t.report_submitted_at = timezone.now()
            t.save()
            ActivityLogMiddleware.log(
                request, "update", f"ثبت گزارش برای وظیفه: {task.title}"
            )
            messages.success(request, "گزارش کار با موفقیت ثبت شد.")
            return redirect("tasks:task_detail", pk=pk)
    else:
        form = TaskReportForm(instance=task)

    return render(request, "tasks/task_report.html", {
        "form": form,
        "task": task,
    })

@role_required("manager", "supervisor")
def task_export_excel(request):
    """خروجی Excel از لیست وظایف"""
    tasks = Task.objects.select_related("assigned_to", "created_by").all()

    status_filter = request.GET.get("status")
    if status_filter and status_filter in dict(Task.Status.choices):
        tasks = tasks.filter(status=status_filter)

    ActivityLogMiddleware.log(request, "view", "خروجی Excel وظایف")

    return export_tasks_excel(tasks)

# ============================================================
# امتیازدهی (فقط مدیر و سرپرست)
# ============================================================

from django.utils import timezone
from django.shortcuts import get_object_or_404, redirect
from django.contrib import messages
from .forms import TaskRatingForm

@role_required("manager", "supervisor")
def task_rate(request, pk):
    """ثبت امتیاز ۱ تا ۵ برای وظیفه توسط مدیر/سرپرست"""
    task = get_object_or_404(Task, pk=pk)
    
    # فقط وظایف انجام‌شده قابل امتیازدهی هستن
    if task.status != Task.Status.DONE:
        messages.error(request, "فقط وظایف انجام‌شده قابل امتیازدهی هستند.")
        return redirect("tasks:task_detail", pk=task.pk)

    if request.method == "POST":
        form = TaskRatingForm(request.POST)
        if form.is_valid():
            rating = int(form.cleaned_data["rating"])
            task.rating = rating
            task.rated_by = request.user
            task.rated_at = timezone.now()
            task.save(update_fields=["rating", "rated_by", "rated_at", "updated_at"])
            
            ActivityLogMiddleware.log(
                request, "update", f"امتیاز {rating} ستاره به وظیفه: {task.title}"
            )
            messages.success(request, f"امتیاز {rating} ستاره با موفقیت ثبت شد.")
            return redirect("tasks:task_detail", pk=task.pk)
    else:
        form = TaskRatingForm(initial={"rating": task.rating or 5})

    return render(request, "tasks/task_rate.html", {
        "form": form,
        "task": task,
    })

# ============================================================
# گزارش عملکرد پرسنل (فقط مدیر و سرپرست)
# ============================================================

from django.db.models import Avg, Count, Q
from django.utils import timezone
from datetime import timedelta
from apps.accounts.models import User

@role_required("manager", "supervisor")
def performance_report(request):
    """گزارش عملکرد پرسنل بر اساس امتیاز وظایف در یک بازه زمانی"""
    
    # پیش‌فرض: ۳۰ روز گذشته
    days = int(request.GET.get("days", 30))
    start_date = timezone.now() - timedelta(days=days)

    # گرفتن همه‌ی پرسنل (guard) و سرپرست‌ها
    users = User.objects.filter(role__in=["guard", "supervisor"], is_active=True)

    report_data = []
    for user in users:
        # وظایف این کاربر در بازه زمانی
        tasks_in_period = Task.objects.filter(
            assigned_to=user,
            status=Task.Status.DONE,
            updated_at__gte=start_date,
        )
        
        # میانگین امتیاز
        avg_rating = tasks_in_period.aggregate(avg=Avg("rating"))["avg"]
        
        # تعداد کل وظایف انجام‌شده
        total_done = tasks_in_period.count()
        
        # تعداد وظایف امتیازگرفته
        rated_count = tasks_in_period.filter(rating__isnull=False).count()
        
        # تعداد وظایف با امتیاز کم (کمتر از ۳)
        low_rated = tasks_in_period.filter(rating__lt=3).count()

        report_data.append({
            "user": user,
            "avg_rating": round(avg_rating, 2) if avg_rating else None,
            "total_done": total_done,
            "rated_count": rated_count,
            "low_rated": low_rated,
        })

    # مرتب‌سازی بر اساس میانگین امتیاز (نزولی)
    report_data.sort(key=lambda x: (x["avg_rating"] is None, -(x["avg_rating"] or 0)))

    return render(request, "tasks/performance_report.html", {
        "report_data": report_data,
        "days": days,
        "start_date": start_date,
    })