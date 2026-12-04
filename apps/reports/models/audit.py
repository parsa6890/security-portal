"""
ثبت تاریخچه‌ی تغییرات گزارش‌ها.
"""

from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models
from django.utils.translation import gettext_lazy as _


class AuditLog(models.Model):
    class Action(models.TextChoices):
        CREATE = "create", _("ایجاد")
        UPDATE = "update", _("ویرایش")
        DELETE = "delete", _("حذف")

    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.PositiveIntegerField()
    content_object = GenericForeignKey("content_type", "object_id")

    action = models.CharField(_("عملیات"), max_length=20, choices=Action.choices)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="audit_logs",
        verbose_name=_("تغییردهنده"),
    )
    changed_at = models.DateTimeField(_("زمان"), auto_now_add=True)
    changes = models.JSONField(_("تغییرات"), default=dict, blank=True)

    class Meta:
        verbose_name = _("تاریخچه تغییر")
        verbose_name_plural = _("تاریخچه تغییرات")
        ordering = ["-changed_at"]
        indexes = [
            models.Index(fields=["content_type", "object_id", "-changed_at"]),
        ]

    def __str__(self):
        return f"{self.changed_by} - {self.get_action_display()} - {self.changed_at:%Y-%m-%d %H:%M}"