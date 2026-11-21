"""
ویوهای صورت‌جلسه.
"""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from apps.core.decorators import role_required
from apps.core.middleware import ActivityLogMiddleware

from .forms import MeetingMinutesForm
from .models import MeetingMinutes
from apps.shifts.utils import jalali_to_gregorian


# ============================================================
# لیست و جزئیات (همه)
# ============================================================

@login_required
def minutes_list(request):
    """لیست صورت‌جلسه‌ها (آرشیو)"""
    minutes = MeetingMinutes.objects.select_related("created_by").all()

    # جستجو بر اساس عنوان
    search = request.GET.get("q", "").strip()
    if search:
        minutes = minutes.filter(title__icontains=search)

    # فیلتر بازه تاریخ (ورودی شمسی، تبدیل به میلادی برای دیتابیس)
    date_from = request.GET.get("date_from", "").strip()
    date_to = request.GET.get("date_to", "").strip()
    
    if date_from:
        g_from = jalali_to_gregorian(date_from)
        if g_from:
            minutes = minutes.filter(meeting_date__gte=g_from)
            
    if date_to:
        g_to = jalali_to_gregorian(date_to)
        if g_to:
            minutes = minutes.filter(meeting_date__lte=g_to)

    ActivityLogMiddleware.log(request, "view", "مشاهده آرشیو صورت‌جلسه‌ها")

    return render(request, "minutes/minutes_list.html", {
        "minutes": minutes,
        "search": search,
        "date_from": date_from,
        "date_to": date_to,
        "can_create": request.user.is_admin_role,
    })


@login_required
def minutes_detail(request, pk):
    """جزئیات صورت‌جلسه"""
    minutes = get_object_or_404(
        MeetingMinutes.objects.select_related("created_by"), pk=pk
    )

    ActivityLogMiddleware.log(
        request, "view", f"مشاهده صورت‌جلسه: {minutes.title}"
    )

    return render(request, "minutes/minutes_detail.html", {
        "minutes": minutes,
        "can_edit": request.user.is_admin_role,
    })


# ============================================================
# CRUD (مدیر/سرپرست)
# ============================================================

@role_required("manager", "supervisor")
def minutes_create(request):
    """ایجاد صورت‌جلسه جدید"""
    if request.method == "POST":
        form = MeetingMinutesForm(request.POST, request.FILES)
        if form.is_valid():
            minutes = form.save(commit=False)
            minutes.created_by = request.user
            minutes.save()
            ActivityLogMiddleware.log(
                request, "create", f"ایجاد صورت‌جلسه: {minutes.title}"
            )
            messages.success(request, f"صورت‌جلسه «{minutes.title}» ایجاد شد.")
            return redirect("minutes:minutes_list")
    else:
        form = MeetingMinutesForm()

    return render(request, "minutes/minutes_form.html", {
        "form": form,
        "title": "ایجاد صورت‌جلسه جدید",
    })


@role_required("manager", "supervisor")
def minutes_update(request, pk):
    """ویرایش صورت‌جلسه"""
    minutes = get_object_or_404(MeetingMinutes, pk=pk)

    if request.method == "POST":
        form = MeetingMinutesForm(request.POST, request.FILES, instance=minutes)
        if form.is_valid():
            form.save()
            ActivityLogMiddleware.log(
                request, "update", f"ویرایش صورت‌جلسه: {minutes.title}"
            )
            messages.success(request, "صورت‌جلسه ویرایش شد.")
            return redirect("minutes:minutes_detail", pk=minutes.pk)
    else:
        form = MeetingMinutesForm(instance=minutes)

    return render(request, "minutes/minutes_form.html", {
        "form": form,
        "title": "ویرایش صورت‌جلسه",
        "minutes": minutes,
    })


@role_required("manager", "supervisor")
def minutes_delete(request, pk):
    """حذف نرم صورت‌جلسه"""
    minutes = get_object_or_404(MeetingMinutes, pk=pk)

    if request.method == "POST":
        minutes.soft_delete(request.user)
        ActivityLogMiddleware.log(
            request, "delete", f"حذف صورت‌جلسه: {minutes.title}"
        )
        messages.success(request, "صورت‌جلسه حذف شد.")
        return redirect("minutes:minutes_list")

    return render(request, "minutes/minutes_confirm_delete.html", {"minutes": minutes})


# ============================================================
# دانلود امن فایل
# ============================================================

@login_required
def minutes_download(request, pk):
    """دانلود امن فایل صورت‌جلسه (فقط کاربران لاگین‌کرده)"""
    minutes = get_object_or_404(MeetingMinutes, pk=pk)

    if not minutes.file:
        raise Http404("فایلی برای این صورت‌جلسه وجود ندارد.")

    ActivityLogMiddleware.log(
        request, "view", f"دانلود فایل صورت‌جلسه: {minutes.title}"
    )

    try:
        return FileResponse(
            minutes.file.open("rb"),
            as_attachment=True,
            filename=minutes.file.name.split("/")[-1],
        )
    except FileNotFoundError:
        raise Http404("فایل در سرور موجود نیست.")