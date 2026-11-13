"""
ویوهای درخواست‌های پرسنل + نوتیفیکیشن.
"""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from apps.core.decorators import role_required
from apps.core.middleware import ActivityLogMiddleware

from .forms import PersonnelRequestForm, ReviewForm
from .models import PersonnelRequest, RequestComment, Notification


# ============================================================
# ویوهای پرسنل
# ============================================================

@login_required
def my_requests(request):
    """لیست درخواست‌های خود کاربر"""
    reqs = PersonnelRequest.objects.filter(
        requester=request.user
    ).select_related("reviewed_by")

    ActivityLogMiddleware.log(request, "view", "مشاهده درخواست‌های خودم")

    return render(request, "requests/my_requests.html", {
        "requests": reqs,
    })


@login_required
def request_create(request):
    """ارسال درخواست جدید (همه)"""
    if request.method == "POST":
        form = PersonnelRequestForm(request.POST, request.FILES)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.requester = request.user
            obj.save()
            ActivityLogMiddleware.log(
                request, "create", f"ارسال درخواست: {obj.subject}"
            )
            messages.success(request, "درخواست شما با موفقیت ثبت شد.")
            return redirect("personnel_requests:my_requests")
    else:
        form = PersonnelRequestForm()

    return render(request, "requests/request_form.html", {
        "form": form,
        "title": "ارسال درخواست جدید",
    })


@login_required
def request_detail(request, pk):
    """جزئیات درخواست"""
    obj = get_object_or_404(
        PersonnelRequest.objects.select_related("requester", "reviewed_by"),
        pk=pk,
    )

    # دسترسی: صاحب درخواست یا مدیر/سرپرست
    if not (request.user.is_admin_role or obj.requester_id == request.user.id):
        raise PermissionDenied("شما به این درخواست دسترسی ندارید.")

    can_review = (
        request.user.is_admin_role
        and obj.status == PersonnelRequest.Status.PENDING
    )
    can_cancel = (
        obj.requester_id == request.user.id
        and obj.status == PersonnelRequest.Status.PENDING
    )

    ActivityLogMiddleware.log(request, "view", f"مشاهده درخواست: {obj.subject}")

    return render(request, "requests/request_detail.html", {
        "req": obj,
        "can_review": can_review,
        "can_cancel": can_cancel,
        "comments": obj.comments.select_related("author").all(),
    })


@login_required
def request_cancel(request, pk):
    """لغو درخواست توسط پرسنل (فقط pending)"""
    obj = get_object_or_404(PersonnelRequest, pk=pk)

    if obj.requester_id != request.user.id:
        raise PermissionDenied("شما فقط می‌توانید درخواست خودتان را لغو کنید.")

    if obj.status != PersonnelRequest.Status.PENDING:
        messages.error(request, "این درخواست قابل لغو نیست.")
        return redirect("personnel_requests:request_detail", pk=obj.pk)

    if request.method == "POST":
        obj.status = PersonnelRequest.Status.CANCELLED
        obj.save()
        ActivityLogMiddleware.log(
            request, "update", f"لغو درخواست: {obj.subject}"
        )
        messages.success(request, "درخواست شما لغو شد.")
        return redirect("personnel_requests:request_detail", pk=obj.pk)

    return render(request, "requests/request_cancel.html", {"req": obj})


@login_required
def request_download(request, pk):
    """دانلود امن فایل پیوست"""
    obj = get_object_or_404(PersonnelRequest, pk=pk)

    if not (request.user.is_admin_role or obj.requester_id == request.user.id):
        raise PermissionDenied("شما به این فایل دسترسی ندارید.")

    if not obj.file:
        raise Http404("فایلی وجود ندارد.")

    try:
        return FileResponse(
            obj.file.open("rb"),
            as_attachment=True,
            filename=obj.file.name.split("/")[-1],
        )
    except FileNotFoundError:
        raise Http404("فایل در سرور موجود نیست.")


# ============================================================
# ویوهای مدیر/سرپرست
# ============================================================

@role_required("manager", "supervisor")
def all_requests(request):
    """لیست همه‌ی درخواست‌ها (مدیر/سرپرست)"""
    reqs = PersonnelRequest.objects.select_related(
        "requester", "reviewed_by"
    ).all()

    # فیلتر وضعیت
    status_filter = request.GET.get("status", "").strip()
    if status_filter and status_filter in dict(PersonnelRequest.Status.choices):
        reqs = reqs.filter(status=status_filter)

    # فیلتر نوع
    type_filter = request.GET.get("type", "").strip()
    if type_filter and type_filter in dict(PersonnelRequest.RequestType.choices):
        reqs = reqs.filter(request_type=type_filter)

    ActivityLogMiddleware.log(request, "view", "مشاهده همه درخواست‌ها")

    return render(request, "requests/all_requests.html", {
        "requests": reqs,
        "status_choices": PersonnelRequest.Status.choices,
        "type_choices": PersonnelRequest.RequestType.choices,
        "current_status": status_filter,
        "current_type": type_filter,
    })


@role_required("manager", "supervisor")
def request_review(request, pk):
    """تایید/رد درخواست"""
    obj = get_object_or_404(PersonnelRequest, pk=pk)

    if obj.status != PersonnelRequest.Status.PENDING:
        messages.error(request, "این درخواست قبلاً بررسی شده است.")
        return redirect("personnel_requests:request_detail", pk=obj.pk)

    if request.method == "POST":
        form = ReviewForm(request.POST)
        if form.is_valid():
            action = form.cleaned_data["action"]
            comment = form.cleaned_data["manager_comment"]

            obj.status = (
                PersonnelRequest.Status.APPROVED if action == "approve"
                else PersonnelRequest.Status.REJECTED
            )
            obj.manager_comment = comment
            obj.reviewed_by = request.user
            obj.reviewed_at = timezone.now()
            obj.save()

            # ذخیره کامنت در تاریخچه
            if comment:
                RequestComment.objects.create(
                    request=obj,
                    author=request.user,
                    text=comment,
                )

            ActivityLogMiddleware.log(
                request, "update",
                f"{'تایید' if action == 'approve' else 'رد'} درخواست: {obj.subject}"
            )
            messages.success(request, "درخواست بررسی شد.")
            return redirect("personnel_requests:request_detail", pk=obj.pk)
    else:
        form = ReviewForm()

    return render(request, "requests/request_review.html", {
        "req": obj,
        "form": form,
    })


# ============================================================
# نوتیفیکیشن‌ها
# ============================================================

@login_required
def notification_list(request):
    """لیست نوتیفیکیشن‌ها"""
    notifs = Notification.objects.filter(user=request.user).all()
    return render(request, "notifications/list.html", {"notifications": notifs})


@login_required
def notification_read(request, pk):
    """علامت‌گذاری به‌عنوان خوانده‌شده"""
    notif = get_object_or_404(Notification, pk=pk, user=request.user)
    notif.is_read = True
    notif.save(update_fields=["is_read"])

    if notif.link:
        return redirect(notif.link)
    return redirect("personnel_requests:notification_list")


@login_required
def notification_read_all(request):
    """همه رو خوانده‌شده کن"""
    if request.method == "POST":
        Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
    return redirect("personnel_requests:notification_list")