"""
ویوهای شیفت‌بندی.
"""

from datetime import date
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from apps.accounts.models import User
from apps.core.decorators import role_required
from apps.core.middleware import ActivityLogMiddleware

from .forms import ShiftPeriodForm, LeaveForm, SubstituteForm
from .models import ShiftPeriod, ShiftGroup, ShiftAssignment, Leave, Substitute
from .utils import (
    get_period_21_to_20,
    generate_shift_dates,
    get_day_index,
    to_jalali_with_weekday,
    to_jalali_str,
)


# ============================================================
# لیست دوره‌ها (همه)
# ============================================================

@login_required
def period_list(request):
    """لیست دوره‌های شیفت"""
    periods = ShiftPeriod.objects.select_related("created_by").all()
    ActivityLogMiddleware.log(request, "view", "مشاهده لیست دوره‌های شیفت")
    return render(request, "shifts/period_list.html", {
        "periods": periods,
        "can_manage": request.user.is_admin_role,
    })


@login_required
def period_detail(request, pk):
    """نمایش لوحه‌ی شیفت یک دوره"""
    period = get_object_or_404(ShiftPeriod, pk=pk)

    assignments = (
        ShiftAssignment.objects
        .filter(period=period)
        .select_related("group")
        .prefetch_related("group__members")
    )

    leaves = (
        Leave.objects
        .filter(period=period)
        .select_related("personnel")
        .prefetch_related("substitutes__substitute_person")
    )

    leaves_by_date = {}
    for lv in leaves:
        leaves_by_date.setdefault(lv.date, []).append(lv)

    rows = []
    for a in assignments:
        day_leaves = leaves_by_date.get(a.date, [])
        rows.append({
            "assignment": a,
            "leaves": day_leaves,
        })

    ActivityLogMiddleware.log(request, "view", f"مشاهده لوحه شیفت: {period}")

    return render(request, "shifts/period_detail.html", {
        "period": period,
        "rows": rows,
        "can_manage": request.user.is_admin_role and not period.is_finalized,
    })


# ============================================================
# ایجاد دوره + تعیین گروه‌ها + تولید
# ============================================================

@role_required("manager", "supervisor")
def period_create(request):
    """ایجاد دوره‌ی جدید + تعیین ۳ گروه"""
    if request.method == "POST":
        form = ShiftPeriodForm(request.POST)
        group_data = {}

        for g in [1, 2, 3]:
            group_data[g] = [request.POST.get(f"group_{g}_member_{i}") for i in range(3)]

        if form.is_valid():
            all_ids = []
            errors = []
            for g, ids in group_data.items():
                valid_ids = [i for i in ids if i]
                if len(valid_ids) < 1:
                    errors.append(f"گروه {g}: حداقل ۱ نفر انتخاب کنید.")
                all_ids.extend(valid_ids)

            if len(all_ids) != len(set(all_ids)):
                errors.append("نمی‌توانید یک نفر را در چند گروه قرار دهید.")

            if len(all_ids) < 1:
                errors.append("حداقل ۱ نفر باید انتخاب شود.")

            if errors:
                for err in errors:
                    messages.error(request, err)
            else:
                with transaction.atomic():
                    period = form.save(commit=False)
                    period.created_by = request.user
                    period.save()

                    for g in [1, 2, 3]:
                        valid_ids = [i for i in group_data[g] if i]
                        group = ShiftGroup.objects.create(period=period, group_number=g)
                        group.members.set(valid_ids)

                    _generate_shift_assignments(period)

                    period.is_generated = True
                    period.save(update_fields=["is_generated"])

                    ActivityLogMiddleware.log(
                        request, "create", f"ایجاد دوره شیفت: {period}"
                    )
                    messages.success(request, f"دوره {period} با موفقیت ایجاد شد.")
                    return redirect("shifts:period_detail", pk=period.pk)
    else:
        start, end, start_j, end_j = get_period_21_to_20()
        form = ShiftPeriodForm(initial={
            "start_date_jalali": start_j,
            "end_date_jalali": end_j,
        })

    personnel = User.objects.filter(
        is_active=True,
        role__in=["guard", "supervisor"],
    ).order_by("first_name", "last_name")

    return render(request, "shifts/period_form.html", {
        "form": form,
        "personnel": personnel,
    })


def _generate_shift_assignments(period):
    """تولید شیفت‌های روزانه برای کل دوره بر اساس چرخش ۳ روزه"""
    groups = list(period.groups.all().order_by("group_number"))
    if len(groups) != 3:
        return

    dates = generate_shift_dates(period.start_date, period.end_date)

    assignments = []
    for i, d in enumerate(dates):
        day_num = i + 1
        day_index = get_day_index(day_num)
        group = groups[day_index - 1]

        jalali_with_wd = to_jalali_with_weekday(d)
        parts = jalali_with_wd.split(" — ")
        date_j = parts[0] if len(parts) > 0 else ""
        weekday = parts[1] if len(parts) > 1 else ""

        assignments.append(ShiftAssignment(
            period=period,
            group=group,
            date=d,
            date_jalali=date_j,
            weekday_jalali=weekday,
        ))

    ShiftAssignment.objects.bulk_create(assignments, batch_size=100)


@role_required("manager", "supervisor")
def period_regenerate(request, pk):
    """تولید دوباره شیفت‌ها (بعد از تغییر الگو)"""
    period = get_object_or_404(ShiftPeriod, pk=pk)

    if period.is_finalized:
        messages.error(request, "دوره قفل شده و قابل تغییر نیست.")
        return redirect("shifts:period_detail", pk=period.pk)

    if request.method == "POST":
        with transaction.atomic():
            ShiftAssignment.objects.filter(period=period).delete()
            _generate_shift_assignments(period)
            period.is_generated = True
            period.save(update_fields=["is_generated"])

            ActivityLogMiddleware.log(
                request, "update", f"تولید دوباره شیفت‌ها: {period}"
            )
            messages.success(request, "شیفت‌ها دوباره تولید شدند.")
        return redirect("shifts:period_detail", pk=period.pk)

    return render(request, "shifts/period_regenerate.html", {"period": period})


@role_required("manager", "supervisor")
def period_toggle_lock(request, pk):
    """قفل/باز کردن دوره — باز کردن نیاز به پسورد مدیر دارد"""
    period = get_object_or_404(ShiftPeriod, pk=pk)

    if request.method == "POST":
        # اگه دوره قفل هست، پسورد چک کن
        if period.is_finalized:
            if not request.user.is_manager:
                messages.error(request, "فقط مدیر حراست می‌تواند قفل دوره را باز کند.")
                return redirect("shifts:period_detail", pk=period.pk)

            password = request.POST.get("password", "")
            if not request.user.check_password(password):
                messages.error(request, "پسورد اشتباه است.")
                return redirect("shifts:period_detail", pk=period.pk)

            period.is_finalized = False
            messages.success(request, "قفل دوره باز شد.")
            ActivityLogMiddleware.log(
                request, "update", f"باز کردن قفل دوره شیفت: {period}"
            )
        else:
            period.is_finalized = True
            messages.success(request, "دوره قفل شد.")
            ActivityLogMiddleware.log(
                request, "update", f"قفل کردن دوره شیفت: {period}"
            )

        period.save(update_fields=["is_finalized"])
        return redirect("shifts:period_detail", pk=period.pk)

    return render(request, "shifts/period_lock_confirm.html", {"period": period})


# ============================================================
# مرخصی
# ============================================================

@role_required("manager", "supervisor")
def leave_create(request, period_pk):
    """ثبت مرخصی"""
    period = get_object_or_404(ShiftPeriod, pk=period_pk)

    if period.is_finalized:
        messages.error(request, "دوره قفل شده و قابل تغییر نیست.")
        return redirect("shifts:period_detail", pk=period.pk)

    if request.method == "POST":
        form = LeaveForm(request.POST, period=period)
        if form.is_valid():
            leave = form.save(commit=False)
            leave.period = period
            leave.registered_by = request.user
            leave.save()

            ActivityLogMiddleware.log(
                request, "create",
                f"ثبت مرخصی برای {leave.personnel.username} در {leave.date_jalali}"
            )
            messages.success(request, "مرخصی با موفقیت ثبت شد. اکنون می‌توانید جایگزین انتخاب کنید.")
            return redirect("shifts:leave_substitute", pk=leave.pk)
    else:
        form = LeaveForm(period=period)

    return render(request, "shifts/leave_form.html", {
        "form": form,
        "period": period,
        "title": "ثبت مرخصی",
    })


@role_required("manager", "supervisor")
def leave_substitute(request, pk):
    """ثبت جایگزین برای مرخصی (اختیاری)"""
    leave = get_object_or_404(Leave, pk=pk)
    period = leave.period

    if period.is_finalized:
        messages.error(request, "دوره قفل شده و قابل تغییر نیست.")
        return redirect("shifts:period_detail", pk=period.pk)

    if request.method == "POST":
        if "skip" in request.POST:
            messages.info(request, "بدون جایگزین ذخیره شد. شیفت خالی می‌مونه.")
            return redirect("shifts:period_detail", pk=period.pk)

        form = SubstituteForm(request.POST, leave=leave)
        if form.is_valid():
            person = form.cleaned_data.get("substitute_person")

            if not person:
                messages.info(request, "بدون جایگزین ذخیره شد. شیفت خالی می‌مونه.")
                return redirect("shifts:period_detail", pk=period.pk)

            substitute = form.save(commit=False)
            substitute.leave = leave
            substitute.registered_by = request.user
            substitute.save()

            ActivityLogMiddleware.log(
                request, "create",
                f"ثبت جایگزین {substitute.substitute_person.username} برای {leave.personnel.username}"
            )
            messages.success(request, "جایگزین با موفقیت ثبت شد.")

            if "add_another" in request.POST:
                return redirect("shifts:leave_substitute", pk=leave.pk)
            return redirect("shifts:period_detail", pk=period.pk)
    else:
        form = SubstituteForm(leave=leave)

    existing = leave.substitutes.select_related("substitute_person").all()

    return render(request, "shifts/leave_substitute.html", {
        "form": form,
        "leave": leave,
        "period": period,
        "existing": existing,
    })


@role_required("manager", "supervisor")
def leave_delete(request, pk):
    """حذف مرخصی"""
    leave = get_object_or_404(Leave, pk=pk)
    period = leave.period

    if period.is_finalized:
        messages.error(request, "دوره قفل شده و قابل تغییر نیست.")
        return redirect("shifts:period_detail", pk=period.pk)

    if request.method == "POST":
        personnel_username = leave.personnel.username
        date_j = leave.date_jalali
        leave.delete()
        ActivityLogMiddleware.log(
            request, "delete", f"حذف مرخصی {personnel_username} در {date_j}"
        )
        messages.success(request, "مرخصی حذف شد.")
        return redirect("shifts:period_detail", pk=period.pk)

    return render(request, "shifts/leave_confirm_delete.html", {
        "leave": leave,
        "period": period,
    })


# ============================================================
# خروجی Excel
# ============================================================

from .exports import export_shift_period_excel


@login_required
def period_export_excel(request, pk):
    """خروجی Excel لوحه شیفت"""
    period = get_object_or_404(ShiftPeriod, pk=pk)
    ActivityLogMiddleware.log(request, "view", f"خروجی Excel لوحه: {period}")
    return export_shift_period_excel(period)