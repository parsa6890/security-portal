"""
ویوهای تردد مراجعین.
"""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from apps.core.decorators import role_required
from apps.core.middleware import ActivityLogMiddleware
from apps.shifts.utils import to_jalali_str

from ..forms import VisitorLogForm
from ..models import VisitorLog


# ============================================================
# لیست
# ============================================================

@login_required
def visitor_list(request):
    """لیست تردد مراجعین (همه کاربران)"""
    logs = VisitorLog.objects.filter(is_deleted=False).select_related(
        "responding_colleague", "created_by"
    )

    # فیلتر تاریخ شمسی
    date_from = request.GET.get("date_from", "").strip()
    date_to = request.GET.get("date_to", "").strip()

    from apps.shifts.utils import jalali_to_gregorian
    if date_from:
        g = jalali_to_gregorian(date_from)
        if g:
            logs = logs.filter(report_date__gte=g)
    if date_to:
        g = jalali_to_gregorian(date_to)
        if g:
            logs = logs.filter(report_date__lte=g)

    # جستجو
    search = request.GET.get("q", "").strip()
    if search:
        logs = logs.filter(full_name__icontains=search)

    ActivityLogMiddleware.log(request, "view", "مشاهده لیست تردد مراجعین")

    return render(request, "reports/visitor_list.html", {
        "logs": logs,
        "date_from": date_from,
        "date_to": date_to,
        "search": search,
    })


# ============================================================
# ایجاد
# ============================================================

@login_required
def visitor_create(request):
    """ایجاد گزارش تردد مراجع"""
    if request.method == "POST":
        form = VisitorLogForm(request.POST)
        if form.is_valid():
            log = form.save(commit=False)
            log.created_by = request.user
            log.save()

            ActivityLogMiddleware.log(
                request, "create", f"ایجاد تردد مراجع: {log.full_name}"
            )
            messages.success(request, "تردد مراجع با موفقیت ثبت شد.")
            return redirect("reports:visitor_list")
    else:
        # پیش‌فرض: امروز
        form = VisitorLogForm(initial={
            "report_date_jalali": to_jalali_str(timezone.now().date()),
        })

    return render(request, "reports/visitor_form.html", {
        "form": form,
        "title": "ثبت تردد مراجع",
    })


# ============================================================
# ویرایش
# ============================================================

@login_required
def visitor_update(request, pk):
    """ویرایش گزارش تردد مراجع (همه کاربران)"""
    log = get_object_or_404(VisitorLog, pk=pk, is_deleted=False)

    if request.method == "POST":
        form = VisitorLogForm(request.POST, instance=log)
        if form.is_valid():
            log = form.save(commit=False)
            log.updated_by = request.user
            log.save()

            ActivityLogMiddleware.log(
                request, "update", f"ویرایش تردد مراجع: {log.full_name}"
            )
            messages.success(request, "تردد مراجع ویرایش شد.")
            return redirect("reports:visitor_list")
    else:
        form = VisitorLogForm(instance=log)

    return render(request, "reports/visitor_form.html", {
        "form": form,
        "title": "ویرایش تردد مراجع",
        "log": log,
    })


# ============================================================
# حذف (فقط مدیر/سرپرست)
# ============================================================

@role_required("manager", "supervisor")
def visitor_delete(request, pk):
    """حذف نرم گزارش تردد مراجع"""
    log = get_object_or_404(VisitorLog, pk=pk, is_deleted=False)

    if request.method == "POST":
        log.is_deleted = True
        log.save(update_fields=["is_deleted", "updated_at"])

        ActivityLogMiddleware.log(
            request, "delete", f"حذف تردد مراجع: {log.full_name}"
        )
        messages.success(request, "تردد مراجع حذف شد.")
        return redirect("reports:visitor_list")

    return render(request, "reports/visitor_confirm_delete.html", {"log": log})


# ============================================================
# خروجی Excel (فقط مدیر/سرپرست)
# ============================================================

@role_required("manager", "supervisor")
def visitor_export_excel(request):
    """خروجی Excel از لیست تردد مراجعین"""
    from ..exports import export_visitor_logs
    return export_visitor_logs()

# ============================================================
# جزئیات
# ============================================================

@login_required
def visitor_detail(request, pk):
    """نمایش جزئیات کامل تردد مراجع"""
    log = get_object_or_404(VisitorLog, pk=pk, is_deleted=False)
    
    ActivityLogMiddleware.log(request, "view", f"مشاهده جزئیات تردد: {log.full_name}")
    
    return render(request, "reports/visitor_detail.html", {
        "log": log,
    })