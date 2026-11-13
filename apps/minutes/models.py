"""
مدل صورت‌جلسه برای سامانه حراست.
"""

import os
from django.conf import settings
from django.core.validators import FileExtensionValidator
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from .managers import MeetingMinutesManager, AllMinutesManager


def minutes_file_path(instance, filename):
    """مسیر ذخیره‌ی فایل صورت‌جلسه: media/minutes/YYYY/MM/filename"""
    today = timezone.now()
    return f"minutes/{today.year}/{today.month:02d}/{filename}"


class MeetingMinutes(models.Model):
    title = models.CharField(_("عنوان جلسه"), max_length=300)
    meeting_date = models.DateField(_("تاریخ جلسه (میلادی ذخیره می‌شه)"))

    attendees = models.TextField(
        _("حاضران جلسه"),
        help_text=_("اسامی حاضران را با کاما یا خط جدید جدا کنید."),
    )

    content = models.TextField(
        _("متن صورت‌جلسه"),
        blank=True,
        help_text=_("می‌توانید متن صورت‌جلسه را اینجا وارد کنید (اختیاری)"),
    )

    file = models.FileField(
        _("فایل پیوست"),
        upload_to=minutes_file_path,
        blank=True,
        null=True,
        validators=[
            FileExtensionValidator(
                allowed_extensions=["pdf", "doc", "docx", "jpg", "jpeg", "png"]
            )
        ],
        help_text=_("فرمت‌های مجاز: PDF, DOC, DOCX, JPG, PNG — حداکثر ۱۰ مگابایت"),
    )

    # === Soft delete ===
    is_deleted = models.BooleanField(_("حذف‌شده"), default=False, db_index=True)
    deleted_at = models.DateTimeField(_("زمان حذف"), null=True, blank=True)
    deleted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="deleted_minutes",
        verbose_name=_("حذف‌کننده"),
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_minutes",
        verbose_name=_("ایجاد‌کننده"),
    )

    created_at = models.DateTimeField(_("زمان ایجاد"), auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(_("زمان بروزرسانی"), auto_now=True)
        # === Managers ===
    objects = MeetingMinutesManager()
    all_objects = AllMinutesManager()

    class Meta:
        verbose_name = _("صورت‌جلسه")
        verbose_name_plural = _("صورت‌جلسه‌ها")
        ordering = ["-meeting_date", "-created_at"]
        indexes = [
            models.Index(fields=["meeting_date", "is_deleted"]),
        ]

    def __str__(self):
        return f"{self.title} ({self.meeting_date})"

    def soft_delete(self, user):
        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.deleted_by = user
        self.save(update_fields=["is_deleted", "deleted_at", "deleted_by", "updated_at"])

    @property
    def file_size_display(self):
        """نمایش حجم فایل به صورت خوانا"""
        if not self.file:
            return None
        try:
            size = self.file.size
        except (FileNotFoundError, OSError):
            return None
        if size < 1024:
            return f"{size} بایت"
        elif size < 1024 * 1024:
            return f"{size / 1024:.1f} کیلوبایت"
        else:
            return f"{size / (1024 * 1024):.1f} مگابایت"

    @property
    def file_extension(self):
        """پسوند فایل (برای آیکون)"""
        if not self.file:
            return None
        return os.path.splitext(self.file.name)[1].lower().lstrip(".")