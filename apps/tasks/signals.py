"""
سیگنال‌های وظایف.
- اختصاص وظیفه‌ی جدید به پرسنل → نوتیفیکیشن به پرسنل
- تغییر وضعیت/گزارش توسط پرسنل → نوتیفیکیشن به ایجادکننده (مدیر/سرپرست)
"""

from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from apps.personnel_requests.models import Notification

from .models import Task


@receiver(pre_save, sender=Task)
def task_pre_save(sender, instance, **kwargs):
    """ذخیره وضعیت قبلی برای تشخیص تغییر"""
    if instance.pk:
        try:
            old = Task.all_objects.get(pk=instance.pk)
            instance._old_status = old.status
            instance._old_assigned_to_id = old.assigned_to_id
        except Task.DoesNotExist:
            instance._old_status = None
            instance._old_assigned_to_id = None
    else:
        instance._old_status = None
        instance._old_assigned_to_id = None


@receiver(post_save, sender=Task)
def task_post_save(sender, instance, created, **kwargs):
    """بعد از ذخیره"""

    # ۱. وظیفه‌ی جدید → نوتیف به اختصاص‌یافته
    if created:
        Notification.notify(
            user=instance.assigned_to,
            title="وظیفه جدید",
            message=f"وظیفه‌ی «{instance.title}» توسط {instance.created_by.get_full_name() or instance.created_by.username} به شما اختصاص یافت.",
            link=f"/tasks/{instance.pk}/",
        )
        return

    # ۲. تغییر اختصاص‌یافته → نوتیف به نفر جدید
    old_assigned = getattr(instance, "_old_assigned_to_id", None)
    if old_assigned and old_assigned != instance.assigned_to_id:
        Notification.notify(
            user=instance.assigned_to,
            title="وظیفه‌ی جدید",
            message=f"وظیفه‌ی «{instance.title}» به شما اختصاص یافت.",
            link=f"/tasks/{instance.pk}/",
        )

    # ۳. تغییر وضعیت توسط پرسنل → نوتیف به ایجادکننده
    old_status = getattr(instance, "_old_status", None)
    if old_status and old_status != instance.status:
        if instance.status == Task.Status.DONE:
            Notification.notify(
                user=instance.created_by,
                title="وظیفه انجام شد",
                message=f"{instance.assigned_to.get_full_name() or instance.assigned_to.username} وظیفه‌ی «{instance.title}» را انجام داد.",
                link=f"/tasks/{instance.pk}/",
            )
        elif instance.status == Task.Status.IN_PROGRESS and old_status == Task.Status.PENDING:
            Notification.notify(
                user=instance.created_by,
                title="وظیفه شروع شد",
                message=f"{instance.assigned_to.get_full_name() or instance.assigned_to.username} کار روی وظیفه‌ی «{instance.title}» را شروع کرد.",
                link=f"/tasks/{instance.pk}/",
            )