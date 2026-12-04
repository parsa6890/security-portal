"""
مدل وظایف (Tasks) برای سامانه حراست.
"""

from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from .managers import TaskManager, AllTasksManager


class Task(models.Model):
    class Priority(models.TextChoices):
        LOW = "low", _("کم")
        MEDIUM = "medium", _("متوسط")
        HIGH = "high", _("زیاد")
        CRITICAL = "critical", _("بحرانی")

    class Status(models.TextChoices):
        PENDING = "pending", _("در انتظار شروع")
        IN_PROGRESS = "in_progress", _("در حال انجام")
        DONE = "done", _("انجام‌شده")
        CANCELLED = "cancelled", _("لغو‌شده")

    title = models.CharField(_("عنوان"), max_length=200)
    description = models.TextField(_("توضیحات"), blank=True)

    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="assigned_tasks",
        verbose_name=_("اختصاص‌یافته به"),
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_tasks",
        verbose_name=_("ایجاد‌کننده"),
    )

    priority = models.CharField(
        _("اولویت"),
        max_length=20,
        choices=Priority.choices,
        default=Priority.MEDIUM,
        db_index=True,
    )
    status = models.CharField(
        _("وضعیت"),
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    deadline = models.DateTimeField(_("مهلت انجام"), null=True, blank=True)

    # === گزارش کار توسط پرسنل ===
    report = models.TextField(_("گزارش کار"), blank=True)
    report_submitted_at = models.DateTimeField(
        _("زمان ثبت گزارش"), null=True, blank=True
    )

    # === امتیازدهی توسط مدیر/سرپرست ===
    rating = models.PositiveSmallIntegerField(
        _("امتیاز"),
        null=True,
        blank=True,
        choices=[(i, f"{i} ستاره") for i in range(1, 11)],
        help_text=_("امتیاز ۱ تا 10 توسط سرپرست/مدیر پس از انجام وظیفه"),
    )
    rated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="rated_tasks",
        verbose_name=_("امتیازدهنده"),
    )
    rated_at = models.DateTimeField(_("زمان امتیازدهی"), null=True, blank=True)

    # === Soft delete ===
    is_deleted = models.BooleanField(_("حذف‌شده"), default=False, db_index=True)
    deleted_at = models.DateTimeField(_("زمان حذف"), null=True, blank=True)
    deleted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="deleted_tasks",
        verbose_name=_("حذف‌کننده"),
    )

    created_at = models.DateTimeField(_("زمان ایجاد"), auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(_("زمان بروزرسانی"), auto_now=True)

    # === Managers ===
    objects = TaskManager()
    all_objects = AllTasksManager()

    class Meta:
        verbose_name = _("وظیفه")
        verbose_name_plural = _("وظایف")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["assigned_to", "status", "is_deleted"]),
            models.Index(fields=["status", "is_deleted"]),
        ]

    def __str__(self):
        return f"{self.title} → {self.assigned_to.get_full_name() or self.assigned_to.username}"

    @property
    def is_overdue(self):
        if self.deadline and self.status not in (self.Status.DONE, self.Status.CANCELLED):
            return timezone.now() > self.deadline
        return False

    @property
    def priority_color(self):
        return {
            "low": "gray",
            "medium": "blue",
            "high": "orange",
            "critical": "red",
        }.get(self.priority, "gray")

    @property
    def status_color(self):
        return {
            "pending": "yellow",
            "in_progress": "blue",
            "done": "green",
            "cancelled": "gray",
        }.get(self.status, "gray")

    def soft_delete(self, user):
        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.deleted_by = user
        self.save(update_fields=["is_deleted", "deleted_at", "deleted_by", "updated_at"])