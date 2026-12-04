"""
مدل تردد پرسنل حراست در روز تحویل شیفت.
"""

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from .base import BaseReport


class ShiftHandover(BaseReport):
    """تردد پرسنل حراست در روز تحویل شیفت"""

    # شیفت مربوطه
    shift_assignment = models.ForeignKey(
        "shifts.ShiftAssignment",
        on_delete=models.PROTECT,
        related_name="handovers",
        verbose_name=_("شیفت"),
    )

    # ۳ نفر خروجی شیفت قبل (که شیفتشون تموم شده)
    outgoing_personnel = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name="shift_handovers_outgoing",
        verbose_name=_("پرسنل خروجی شیفت قبل"),
        blank=True,
    )
    exit_time = models.TimeField(_("ساعت خروج"), null=True, blank=True)
    exit_note = models.TextField(
        _("توضیح خروج"),
        blank=True,
        help_text=_("اگه کسی مرخصی بوده، اینجا بنویسید"),
    )

    # ۳ نفر ورودی شیفت جدید
    incoming_personnel = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name="shift_handovers_incoming",
        verbose_name=_("پرسنل ورودی شیفت جدید"),
        blank=True,
    )
    entry_time = models.TimeField(_("ساعت ورود"), null=True, blank=True)
    entry_note = models.TextField(
        _("توضیح ورود"),
        blank=True,
        help_text=_("اگه کسی مرخصی بوده، اینجا بنویسید"),
    )

    class Meta:
        verbose_name = _("تردد پرسنل حراست")
        verbose_name_plural = _("تردد پرسنل حراست")
        ordering = ["-report_date"]

    def __str__(self):
        return f"تحویل شیفت — {self.report_date_jalali}"