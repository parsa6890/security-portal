"""
سیگنال‌های ثبت AuditLog برای همه‌ی گزارش‌ها.
"""

from django.db.models.signals import post_save, pre_delete
from django.dispatch import receiver
from django.forms.models import model_to_dict

from .models import VisitorLog, Snapshot, ShiftHandover, AuditLog


REPORT_MODELS = [VisitorLog, Snapshot, ShiftHandover]


def _log_change(instance, action, changed_by=None):
    """ثبت تغییر در AuditLog"""
    from django.contrib.contenttypes.models import ContentType

    try:
        ct = ContentType.objects.get_for_model(instance)
        AuditLog.objects.create(
            content_type=ct,
            object_id=instance.pk,
            action=action,
            changed_by=changed_by or instance.updated_by or instance.created_by,
            changes={},
        )
    except Exception:
        pass


@receiver(post_save)
def report_post_save(sender, instance, created, **kwargs):
    if sender not in REPORT_MODELS:
        return
    action = AuditLog.Action.CREATE if created else AuditLog.Action.UPDATE
    _log_change(instance, action)


@receiver(pre_delete)
def report_pre_delete(sender, instance, **kwargs):
    if sender not in REPORT_MODELS:
        return
    _log_change(instance, AuditLog.Action.DELETE)