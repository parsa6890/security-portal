"""
مدل اسنپ (مأموریت با اسنپ).
"""

from django.db import models
from django.utils.translation import gettext_lazy as _

from .base import BaseReport


class Snapshot(BaseReport):
    """اسنپ (سفر با اسنپ)"""

    class RoundTrip(models.TextChoices):
        GO = "go", _("رفت")
        RETURN = "return", _("برگشت")
        ROUND = "round", _("رفت و برگشت")

    full_name = models.CharField(_("نام و نام خانوادگی"), max_length=200)
    requested_route = models.CharField(_("مسیر درخواستی"), max_length=300)
    amount = models.DecimalField(_("مبلغ (تومان)"), max_digits=12, decimal_places=0)
    request_time = models.TimeField(_("ساعت درخواست"))
    round_trip = models.CharField(
        _("رفت و برگشت"),
        max_length=20,
        choices=RoundTrip.choices,
        default=RoundTrip.GO,
    )
    stop_on_route = models.CharField(_("توقف در مسیر"), max_length=200, blank=True)
    description = models.TextField(_("توضیحات"), blank=True)

    class Meta:
        verbose_name = _("اسنپ")
        verbose_name_plural = _("اسنپ‌ها")
        ordering = ["-report_date", "-request_time"]

    def __str__(self):
        return f"{self.full_name} — {self.requested_route} — {self.report_date_jalali}"