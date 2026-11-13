"""
مدل‌های شیفت‌بندی.
"""

from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class ShiftPeriod(models.Model):
    """دوره‌ی شیفت‌بندی (۲۰ تا ۲۰)"""

    start_date = models.DateField(_("تاریخ شروع (میلادی)"))
    end_date = models.DateField(_("تاریخ پایان (میلادی)"))

    start_date_jalali = models.CharField(
        _("شروع (شمسی)"), max_length=10, blank=True
    )
    end_date_jalali = models.CharField(
        _("پایان (شمسی)"), max_length=10, blank=True
    )

    is_finalized = models.BooleanField(
        _("قفل‌شده"), default=False, db_index=True,
        help_text=_("بعد از پایان دوره، قفل می‌شود و فقط خواندنی است."),
    )
    is_generated = models.BooleanField(
        _("تولید‌شده"), default=False,
        help_text=_("آیا شیفت‌ها تا آخر دوره تولید شده‌اند؟"),
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_shift_periods",
        verbose_name=_("ایجاد‌کننده"),
    )

    created_at = models.DateTimeField(_("زمان ایجاد"), auto_now_add=True)
    updated_at = models.DateTimeField(_("زمان بروزرسانی"), auto_now=True)

    class Meta:
        verbose_name = _("دوره شیفت")
        verbose_name_plural = _("دوره‌های شیفت")
        ordering = ["-start_date"]

    def __str__(self):
        return f"{self.start_date_jalali} تا {self.end_date_jalali}"

    @property
    def total_days(self):
        return (self.end_date - self.start_date).days + 1

    @property
    def is_active(self):
        """آیا الان توی این دوره هستیم؟"""
        today = timezone.now().date()
        return self.start_date <= today <= self.end_date


class ShiftGroup(models.Model):
    """گروه ۳ نفره‌ی شیفت"""

    period = models.ForeignKey(
        ShiftPeriod,
        on_delete=models.CASCADE,
        related_name="groups",
        verbose_name=_("دوره"),
    )
    group_number = models.PositiveSmallIntegerField(
        _("شماره گروه"),
        choices=[(1, "گروه ۱"), (2, "گروه ۲"), (3, "گروه ۳")],
    )
    members = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name="shift_groups",
        verbose_name=_("اعضا"),
    )

    created_at = models.DateTimeField(_("زمان ایجاد"), auto_now_add=True)

    class Meta:
        verbose_name = _("گروه شیفت")
        verbose_name_plural = _("گروه‌های شیفت")
        unique_together = [("period", "group_number")]
        ordering = ["group_number"]

    def __str__(self):
        return f"گروه {self.group_number} — {self.period}"

    def members_display(self):
        return ", ".join(
            m.get_full_name() or m.username for m in self.members.all()
        )


class ShiftAssignment(models.Model):
    """شیفت هر روز برای هر گروه"""

    period = models.ForeignKey(
        ShiftPeriod,
        on_delete=models.CASCADE,
        related_name="assignments",
        verbose_name=_("دوره"),
    )
    group = models.ForeignKey(
        ShiftGroup,
        on_delete=models.CASCADE,
        related_name="assignments",
        verbose_name=_("گروه"),
    )
    date = models.DateField(_("تاریخ (میلادی)"), db_index=True)
    date_jalali = models.CharField(_("تاریخ شمسی"), max_length=10, blank=True)
    weekday_jalali = models.CharField(_("روز هفته"), max_length=10, blank=True)

    is_manual_override = models.BooleanField(_("ویرایش دستی"), default=False)

    created_at = models.DateTimeField(_("زمان ایجاد"), auto_now_add=True)

    class Meta:
        verbose_name = _("شیفت روزانه")
        verbose_name_plural = _("شیفت‌های روزانه")
        unique_together = [("period", "date")]
        ordering = ["date"]

    def __str__(self):
        return f"{self.date_jalali} — گروه {self.group.group_number}"


class Leave(models.Model):
    """مرخصی پرسنل"""

    class LeaveType(models.TextChoices):
        ENTITLEMENT = "entitlement", _("استحقاقی")
        SICK = "sick", _("استعلاجی")

    period = models.ForeignKey(
        ShiftPeriod,
        on_delete=models.CASCADE,
        related_name="leaves",
        verbose_name=_("دوره"),
    )
    personnel = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="leaves",
        verbose_name=_("پرسنل"),
    )
    date = models.DateField(_("تاریخ (میلادی)"), db_index=True)
    date_jalali = models.CharField(_("تاریخ شمسی"), max_length=10, blank=True)

    leave_type = models.CharField(
        _("نوع مرخصی"),
        max_length=20,
        choices=LeaveType.choices,
    )
    reason = models.TextField(_("دلیل"), blank=True)

    registered_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="registered_leaves",
        verbose_name=_("ثبت‌کننده"),
    )

    created_at = models.DateTimeField(_("زمان ایجاد"), auto_now_add=True)

    class Meta:
        verbose_name = _("مرخصی")
        verbose_name_plural = _("مرخصی‌ها")
        unique_together = [("period", "personnel", "date")]
        ordering = ["-date"]

    def __str__(self):
        return f"{self.personnel.username} — {self.date_jalali} — {self.get_leave_type_display()}"


class Substitute(models.Model):
    """جایگزین برای مرخصی"""

    class ShiftPart(models.TextChoices):
        MORNING = "morning", _("شیفت صبح")
        NIGHT = "night", _("شیفت شب")
        FULL = "full", _("۲۴ ساعته")

    leave = models.ForeignKey(
        Leave,
        on_delete=models.CASCADE,
        related_name="substitutes",
        verbose_name=_("مرخصی"),
    )
    substitute_person = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="substitute_assignments",
        verbose_name=_("نفر جایگزین"),
    )
    shift_part = models.CharField(
        _("بخش شیفت"),
        max_length=20,
        choices=ShiftPart.choices,
        default=ShiftPart.MORNING,
    )

    registered_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="registered_substitutes",
        verbose_name=_("ثبت‌کننده"),
    )

    created_at = models.DateTimeField(_("زمان ایجاد"), auto_now_add=True)

    class Meta:
        verbose_name = _("جایگزین")
        verbose_name_plural = _("جایگزین‌ها")
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.substitute_person.username} — {self.get_shift_part_display()} (جایگزین {self.leave.personnel.username})"