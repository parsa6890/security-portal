"""
سیگنال‌های درخواست‌های پرسنل.
"""

from datetime import timedelta

from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.utils import timezone

from apps.shifts.models import Leave, ShiftPeriod
from apps.shifts.utils import to_jalali_str

from .models import PersonnelRequest, Notification


@receiver(pre_save, sender=PersonnelRequest)
def request_pre_save(sender, instance, **kwargs):
    """ذخیره وضعیت قبلی برای تشخیص تغییر"""
    if instance.pk:
        try:
            old = PersonnelRequest.objects.get(pk=instance.pk)
            instance._old_status = old.status
        except PersonnelRequest.DoesNotExist:
            instance._old_status = None
    else:
        instance._old_status = None


@receiver(post_save, sender=PersonnelRequest)
def request_post_save(sender, instance, created, **kwargs):
    """بعد از ذخیره"""
    old_status = getattr(instance, "_old_status", None)

    # ۱. درخواست جدید
    if created:
        Notification.notify_managers(
            title="درخواست جدید",
            message=f"{instance.requester.get_full_name() or instance.requester.username} درخواست {instance.get_request_type_display()} ارسال کرد.",
            link=f"/requests/{instance.pk}/",
        )
        return

    # ۲. تغییر وضعیت
    if old_status and old_status != instance.status:
        if instance.status == PersonnelRequest.Status.APPROVED:
            Notification.notify(
                user=instance.requester,
                title="درخواست شما تایید شد",
                message=f"درخواست {instance.get_request_type_display()} شما تایید شد. نظر مدیر: {instance.manager_comment or '—'}",
                link=f"/requests/{instance.pk}/",
            )

            if instance.is_leave and instance.leave_start_date and instance.leave_end_date:
                _apply_leave_to_shifts(instance)

        elif instance.status == PersonnelRequest.Status.REJECTED:
            Notification.notify(
                user=instance.requester,
                title="درخواست شما رد شد",
                message=f"متاسفانه درخواست {instance.get_request_type_display()} شما رد شد. دلیل: {instance.manager_comment or '—'}",
                link=f"/requests/{instance.pk}/",
            )


def _apply_leave_to_shifts(request_obj):
    """
    اعمال مرخصی تاییدشده به لوحه شیفت.
    برای هر روزی از بازه که توی یه دوره‌ی فعال هست، Leave ثبت می‌کنه.
    """
    start = request_obj.leave_start_date
    end = request_obj.leave_end_date
    if not start or not end:
        return

    leave_type_map = {
        "entitlement": Leave.LeaveType.ENTITLEMENT,
        "sick": Leave.LeaveType.SICK,
    }
    leave_type = leave_type_map.get(request_obj.leave_type, Leave.LeaveType.ENTITLEMENT)

    current = start
    while current <= end:
        period = ShiftPeriod.objects.filter(
            start_date__lte=current,
            end_date__gte=current,
            is_finalized=False,
        ).first()

        if period:
            exists = Leave.objects.filter(
                period=period,
                personnel=request_obj.requester,
                date=current,
            ).exists()

            if not exists:
                Leave.objects.create(
                    period=period,
                    personnel=request_obj.requester,
                    date=current,
                    date_jalali=to_jalali_str(current),
                    leave_type=leave_type,
                    reason=f"تایید درخواست مرخصی #{request_obj.pk}",
                    registered_by=request_obj.reviewed_by or request_obj.requester,
                )

        current += timedelta(days=1)