"""
ویوهای تردد پرسنل حراست در تحویل شیفت.
"""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.db import transaction

from apps.core.decorators import role_required
from apps.core.middleware import ActivityLogMiddleware
from apps.shifts.utils import to_jalali_str, jalali_to_gregorian

from ..forms import (
    ShiftHandoverForm,
    OutgoingPersonnelFormSet,
    IncomingPersonnelFormSet,
)
from ..models import ShiftHandover


@login_required
def shift_handover_list(request):
    logs = ShiftHandover.objects.filter(is_deleted=False).select_related(
        "shift_assignment", "created_by"
    ).prefetch_related(
        "outgoing_entries__personnel", "incoming_entries__personnel"
    ).order_by("-report_date")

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

    ActivityLogMiddleware.log(request, "view", "مشاهده لیست تردد پرسنل حراست")

    return render(request, "reports/shift_handover_list.html", {
        "logs": logs,
        "date_from": date_from,
        "date_to": date_to,
    })


@login_required
def shift_handover_detail(request, pk):
    log = get_object_or_404(
        ShiftHandover.objects.select_related("shift_assignment").prefetch_related(
            "outgoing_entries__personnel", "incoming_entries__personnel"
        ),
        pk=pk,
        is_deleted=False,
    )
    ActivityLogMiddleware.log(request, "view", f"مشاهده تردد پرسنل حراست: {log.report_date_jalali}")
    return render(request, "reports/shift_handover_detail.html", {"log": log})


@login_required
def shift_handover_create(request):
    if request.method == "POST":
        form = ShiftHandoverForm(request.POST)
        outgoing_fs = OutgoingPersonnelFormSet(request.POST, prefix="outgoing")
        incoming_fs = IncomingPersonnelFormSet(request.POST, prefix="incoming")

        if form.is_valid() and outgoing_fs.is_valid() and incoming_fs.is_valid():
            with transaction.atomic():
                log = form.save(commit=False)
                log.created_by = request.user
                log.save()

                # ذخیره‌ی فرمست‌ها
                outgoing_fs.instance = log
                incoming_fs.instance = log
                outgoing_fs.save()
                incoming_fs.save()

                ActivityLogMiddleware.log(request, "create", f"ایجاد تردد پرسنل حراست: {log.report_date_jalali}")
                messages.success(request, "تردد پرسنل حراست با موفقیت ثبت شد.")
                return redirect("reports:shift_handover_list")
        else:
            messages.error(request, "خطا در ذخیره‌ی اطلاعات. لطفاً فرم را بررسی کنید.")
    else:
        form = ShiftHandoverForm(initial={
            "report_date_jalali": to_jalali_str(timezone.now().date()),
        })
        outgoing_fs = OutgoingPersonnelFormSet(prefix="outgoing")
        incoming_fs = IncomingPersonnelFormSet(prefix="incoming")

    return render(request, "reports/shift_handover_form.html", {
        "form": form,
        "outgoing_fs": outgoing_fs,
        "incoming_fs": incoming_fs,
        "title": "ثبت تردد پرسنل حراست",
    })


@login_required
def shift_handover_update(request, pk):
    log = get_object_or_404(ShiftHandover, pk=pk, is_deleted=False)

    if request.method == "POST":
        form = ShiftHandoverForm(request.POST, instance=log)
        outgoing_fs = OutgoingPersonnelFormSet(request.POST, instance=log, prefix="outgoing")
        incoming_fs = IncomingPersonnelFormSet(request.POST, instance=log, prefix="incoming")

        if form.is_valid() and outgoing_fs.is_valid() and incoming_fs.is_valid():
            with transaction.atomic():
                log = form.save(commit=False)
                log.updated_by = request.user
                log.save()

                outgoing_fs.save()
                incoming_fs.save()

                ActivityLogMiddleware.log(request, "update", f"ویرایش تردد پرسنل حراست: {log.report_date_jalali}")
                messages.success(request, "تردد پرسنل حراست ویرایش شد.")
                return redirect("reports:shift_handover_list")
        else:
            messages.error(request, "خطا در ذخیره‌ی اطلاعات. لطفاً فرم را بررسی کنید.")
    else:
        form = ShiftHandoverForm(instance=log)
        outgoing_fs = OutgoingPersonnelFormSet(instance=log, prefix="outgoing")
        incoming_fs = IncomingPersonnelFormSet(instance=log, prefix="incoming")

    return render(request, "reports/shift_handover_form.html", {
        "form": form,
        "outgoing_fs": outgoing_fs,
        "incoming_fs": incoming_fs,
        "title": "ویرایش تردد پرسنل حراست",
        "log": log,
    })


@role_required("manager", "supervisor")
def shift_handover_delete(request, pk):
    log = get_object_or_404(ShiftHandover, pk=pk, is_deleted=False)
    if request.method == "POST":
        log.is_deleted = True
        log.save(update_fields=["is_deleted", "updated_at"])
        ActivityLogMiddleware.log(request, "delete", f"حذف تردد پرسنل حراست: {log.report_date_jalali}")
        messages.success(request, "تردد پرسنل حراست حذف شد.")
        return redirect("reports:shift_handover_list")
    return render(request, "reports/shift_handover_confirm_delete.html", {"log": log})


@role_required("manager", "supervisor")
def shift_handover_export_excel(request):
    from ..exports import export_shift_handovers
    return export_shift_handovers()