"""
ویوهای اسنپ.
"""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from apps.core.decorators import role_required
from apps.core.middleware import ActivityLogMiddleware
from apps.shifts.utils import to_jalali_str, jalali_to_gregorian

from ..forms import SnapshotForm
from ..models import Snapshot


@login_required
def snapshot_list(request):
    logs = Snapshot.objects.filter(is_deleted=False).select_related("created_by")

    date_from = request.GET.get("date_from", "").strip()
    date_to = request.GET.get("date_to", "").strip()
    if date_from:
        g = jalali_to_gregorian(date_from)
        if g:
            logs = logs.filter(report_date__gte=g)
    if date_to:
        g = jalali_to_gregorian(date_to)
        if g:
            logs = logs.filter(report_date__lte=g)

    search = request.GET.get("q", "").strip()
    if search:
        logs = logs.filter(full_name__icontains=search)

    ActivityLogMiddleware.log(request, "view", "مشاهده لیست اسنپ")

    return render(request, "reports/snapshot_list.html", {
        "logs": logs,
        "date_from": date_from,
        "date_to": date_to,
        "search": search,
    })


@login_required
def snapshot_detail(request, pk):
    log = get_object_or_404(Snapshot, pk=pk, is_deleted=False)
    ActivityLogMiddleware.log(request, "view", f"مشاهده اسنپ: {log.full_name}")
    return render(request, "reports/snapshot_detail.html", {"log": log})


@login_required
def snapshot_create(request):
    if request.method == "POST":
        form = SnapshotForm(request.POST)
        if form.is_valid():
            log = form.save(commit=False)
            log.created_by = request.user
            log.save()
            ActivityLogMiddleware.log(request, "create", f"ایجاد اسنپ: {log.full_name}")
            messages.success(request, "اسنپ با موفقیت ثبت شد.")
            return redirect("reports:snapshot_list")
    else:
        form = SnapshotForm(initial={
            "report_date_jalali": to_jalali_str(timezone.now().date()),
        })
    return render(request, "reports/snapshot_form.html", {
        "form": form,
        "title": "ثبت اسنپ",
    })


@login_required
def snapshot_update(request, pk):
    log = get_object_or_404(Snapshot, pk=pk, is_deleted=False)
    if request.method == "POST":
        form = SnapshotForm(request.POST, instance=log)
        if form.is_valid():
            log = form.save(commit=False)
            log.updated_by = request.user
            log.save()
            ActivityLogMiddleware.log(request, "update", f"ویرایش اسنپ: {log.full_name}")
            messages.success(request, "اسنپ ویرایش شد.")
            return redirect("reports:snapshot_list")
    else:
        form = SnapshotForm(instance=log)
    return render(request, "reports/snapshot_form.html", {
        "form": form,
        "title": "ویرایش اسنپ",
        "log": log,
    })


@role_required("manager", "supervisor")
def snapshot_delete(request, pk):
    log = get_object_or_404(Snapshot, pk=pk, is_deleted=False)
    if request.method == "POST":
        log.is_deleted = True
        log.save(update_fields=["is_deleted", "updated_at"])
        ActivityLogMiddleware.log(request, "delete", f"حذف اسنپ: {log.full_name}")
        messages.success(request, "اسنپ حذف شد.")
        return redirect("reports:snapshot_list")
    return render(request, "reports/snapshot_confirm_delete.html", {"log": log})


@role_required("manager", "supervisor")
def snapshot_export_excel(request):
    from ..exports import export_snapshots
    return export_snapshots()