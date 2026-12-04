"""
مدل تردد پرسنل حراست در روز تحویل شیفت.
"""

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from .base import BaseReport


class ShiftHandover(BaseReport):
    """تردد پرسنل حراست در روز تحویل شیفت"""

    shift_assignment = models.ForeignKey(
        "shifts.ShiftAssignment",
        on_delete=models.PROTECT,
        related_name="handovers",
        verbose_name=_("شیفت"),
    )

    # === خروجی شیفت قبل ===
    outgoing_personnel = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name="shift_handovers_outgoing",
        verbose_name=_("پرسنل خروجی شیفت قبل"),
        blank=True,
        through="OutgoingPersonnel",
    )

    # === ورودی شیفت جدید ===
    incoming_personnel = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name="shift_handovers_incoming",
        verbose_name=_("پرسنل ورودی شیفت جدید"),
        blank=True,
        through="IncomingPersonnel",
    )

    exit_note = models.TextField(
        _("توضیح کلی خروج"),
        blank=True,
        help_text=_("توضیحات کلی درباره‌ی خروج شیفت قبل (اختیاری)"),
    )
    entry_note = models.TextField(
        _("توضیح کلی ورود"),
        blank=True,
        help_text=_("توضیحات کلی درباره‌ی ورود شیفت جدید (اختیاری)"),
    )

    class Meta:
        verbose_name = _("تردد پرسنل حراست")
        verbose_name_plural = _("تردد پرسنل حراست")
        ordering = ["-report_date"]

    def __str__(self):
        return f"تحویل شیفت — {self.report_date_jalali}"


class OutgoingPersonnel(models.Model):
    """ساعت خروج هر نفر از شیفت قبل"""

    handover = models.ForeignKey(
        ShiftHandover,
        on_delete=models.CASCADE,
        related_name="outgoing_entries",
    )
    personnel = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="+",
    )
    exit_time = models.TimeField(_("ساعت خروج"), null=True, blank=True)
    is_on_leave = models.BooleanField(_("مرخصی"), default=False)
    leave_type = models.CharField(
        _("نوع مرخصی"),
        max_length=20,
        choices=[
            ("entitlement", "استحقاقی"),
            ("sick", "استعلاجی"),
        ],
        blank=True,
    )
    note = models.CharField(_("توضیح"), max_length=200, blank=True)

    class Meta:
        verbose_name = _("خروجی شیفت قبل")
        verbose_name_plural = _("خروجی‌های شیفت قبل")
        unique_together = [("handover", "personnel")]

    def __str__(self):
        return f"{self.personnel.username} — {self.exit_time}"


class IncomingPersonnel(models.Model):
    """ساعت ورود هر نفر به شیفت جدید"""

    handover = models.ForeignKey(
        ShiftHandover,
        on_delete=models.CASCADE,
        related_name="incoming_entries",
    )
    personnel = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="+",
    )
    entry_time = models.TimeField(_("ساعت ورود"), null=True, blank=True)
    is_on_leave = models.BooleanField(_("مرخصی"), default=False)
    leave_type = models.CharField(
        _("نوع مرخصی"),
        max_length=20,
        choices=[
            ("entitlement", "استحقاقی"),
            ("sick", "استعلاجی"),
        ],
        blank=True,
    )
    note = models.CharField(_("توضیح"), max_length=200, blank=True)

    class Meta:
        verbose_name = _("ورودی شیفت جدید")
        verbose_name_plural = _("ورودی‌های شیفت جدید")
        unique_together = [("handover", "personnel")]

    def __str__(self):
        return f"{self.personnel.username} — {self.entry_time}"