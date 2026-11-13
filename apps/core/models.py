"""
مدل‌های هسته‌ی سامانه: لاگ فعالیت‌ها.
"""

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _


class ActivityLog(models.Model):
    """
    ثبت فعالیت‌های مهم کاربران برای حسابرسی و امنیت.
    """

    class Action(models.TextChoices):
        LOGIN = "login", _("ورود")
        LOGOUT = "logout", _("خروج")
        LOGIN_FAILED = "login_failed", _("ورود ناموفق")
        CREATE = "create", _("ایجاد")
        UPDATE = "update", _("ویرایش")
        DELETE = "delete", _("حذف")
        VIEW = "view", _("مشاهده")

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="activity_logs",
        verbose_name=_("کاربر"),
    )
    action = models.CharField(
        _("نوع فعالیت"),
        max_length=20,
        choices=Action.choices,
        db_index=True,
    )
    description = models.TextField(_("توضیحات"), blank=True)
    ip_address = models.GenericIPAddressField(_("آدرس IP"), null=True, blank=True)
    user_agent = models.CharField(_("مرورگر"), max_length=255, blank=True)
    path = models.CharField(_("مسیر"), max_length=255, blank=True)
    created_at = models.DateTimeField(_("زمان"), auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = _("لاگ فعالیت")
        verbose_name_plural = _("لاگ فعالیت‌ها")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "-created_at"]),
            models.Index(fields=["action", "-created_at"]),
        ]

    def __str__(self):
        return f"{self.user} - {self.get_action_display()} - {self.created_at:%Y-%m-%d %H:%M}"