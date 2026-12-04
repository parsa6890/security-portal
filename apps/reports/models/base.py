"""
مدل پایه برای همه‌ی گزارش‌ها.
"""

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _


class BaseReport(models.Model):
    """مدل پایه برای همه‌ی گزارش‌ها"""

    report_date = models.DateField(_("تاریخ گزارش (میلادی)"))
    report_date_jalali = models.CharField(_("تاریخ شمسی"), max_length=10, blank=True)

    shift = models.ForeignKey(
        "shifts.ShiftPeriod",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
        verbose_name=_("دوره شیفت"),
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="+",
        verbose_name=_("ایجاد‌کننده"),
    )
    created_at = models.DateTimeField(_("زمان ایجاد"), auto_now_add=True)

    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="+",
        null=True,
        blank=True,
        verbose_name=_("آخرین ویرایش‌کننده"),
    )
    updated_at = models.DateTimeField(_("زمان بروزرسانی"), auto_now=True)

    is_deleted = models.BooleanField(_("حذف‌شده"), default=False, db_index=True)

    class Meta:
        abstract = True
        ordering = ["-report_date", "-created_at"]