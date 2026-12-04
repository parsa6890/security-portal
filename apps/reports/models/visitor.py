"""
مدل تردد مراجعین.
"""

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from .base import BaseReport


class VisitorLog(BaseReport):
    """تردد مراجعین"""

    # اطلاعات مراجع
    full_name = models.CharField(_("نام و نام خانوادگی"), max_length=200)
    national_id = models.CharField(_("کد ملی"), max_length=10, blank=True)
    company = models.CharField(_("شرکت یا سازمان"), max_length=200, blank=True)
    position = models.CharField(_("پست سازمانی"), max_length=200, blank=True)

    # ساعت ورود/خروج
    entry_time = models.TimeField(_("ساعت ورود"))
    exit_time = models.TimeField(_("ساعت خروج"), null=True, blank=True)

    # ملاقات
    visited_person = models.CharField(_("شخص ملاقات‌شونده"), max_length=200)
    coordinator = models.CharField(_("نام شخص هماهنگ‌کننده"), max_length=200, blank=True)

    # مجوز
    permit_number = models.CharField(_("شماره مجوز"), max_length=100, blank=True)
    permit_issue_date = models.DateField(_("تاریخ صدور مجوز"), null=True, blank=True)
    permit_issue_date_jalali = models.CharField(_("تاریخ صدور (شمسی)"), max_length=10, blank=True)
    permit_expiry_date = models.DateField(_("تاریخ پایان مجوز"), null=True, blank=True)
    permit_expiry_date_jalali = models.CharField(_("تاریخ پایان (شمسی)"), max_length=10, blank=True)

    # تجهیزات همراه
    authorized_media = models.TextField(
        _("رسانه دارای مجوز"),
        blank=True,
        help_text=_("مثلاً: فلش - شماره سریال 1234، لپ‌تاپ - شماره سریال 5678"),
    )

    # پاسخگو (از کاربران سامانه)
    responding_colleague = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="visitor_logs_responsible",
        verbose_name=_("همکار پاسخگو"),
    )

    description = models.TextField(_("توضیحات"), blank=True)

    class Meta:
        verbose_name = _("تردد مراجع")
        verbose_name_plural = _("تردد مراجعین")
        ordering = ["-report_date", "-entry_time"]

    def __str__(self):
        return f"{self.full_name} — {self.report_date_jalali}"