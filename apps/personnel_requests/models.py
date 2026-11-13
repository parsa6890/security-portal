"""
مدل‌های درخواست‌های پرسنل + نوتیفیکیشن.
"""

import os
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.validators import FileExtensionValidator
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


def request_file_path(instance, filename):
    today = timezone.now()
    return f"requests/{today.year}/{today.month:02d}/{filename}"


class PersonnelRequest(models.Model):
    class RequestType(models.TextChoices):
        LEAVE = "leave", _("مرخصی")
        EQUIPMENT = "equipment", _("کالا / تجهیزات")
        OTHER = "other", _("سایر")

    class LeaveType(models.TextChoices):
        ENTITLEMENT = "entitlement", _("استحقاقی")
        SICK = "sick", _("استعلاجی")

    class Status(models.TextChoices):
        PENDING = "pending", _("در انتظار بررسی")
        APPROVED = "approved", _("تایید‌شده")
        REJECTED = "rejected", _("رد‌شده")
        CANCELLED = "cancelled", _("لغو‌شده توسط پرسنل")

    requester = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="personnel_requests",
        verbose_name=_("درخواست‌دهنده"),
    )

    request_type = models.CharField(
        _("نوع درخواست"),
        max_length=20,
        choices=RequestType.choices,
        db_index=True,
    )

    leave_type = models.CharField(
        _("نوع مرخصی"),
        max_length=20,
        choices=LeaveType.choices,
        blank=True,
    )
    leave_start_date = models.DateField(_("شروع مرخصی"), null=True, blank=True)
    leave_end_date = models.DateField(_("پایان مرخصی"), null=True, blank=True)

    subject = models.CharField(_("موضوع"), max_length=200)
    description = models.TextField(_("توضیحات"))

    file = models.FileField(
        _("فایل پیوست"),
        upload_to=request_file_path,
        blank=True,
        null=True,
        validators=[
            FileExtensionValidator(
                allowed_extensions=["pdf", "jpg", "jpeg", "png", "doc", "docx"]
            )
        ],
    )

    status = models.CharField(
        _("وضعیت"),
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )

    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_requests",
        verbose_name=_("بررسی‌کننده"),
    )
    reviewed_at = models.DateTimeField(_("زمان بررسی"), null=True, blank=True)
    manager_comment = models.TextField(_("نظر مدیر"), blank=True)

    created_at = models.DateTimeField(_("زمان ایجاد"), auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(_("زمان بروزرسانی"), auto_now=True)

    class Meta:
        verbose_name = _("درخواست پرسنل")
        verbose_name_plural = _("درخواست‌های پرسنل")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["requester", "status"]),
            models.Index(fields=["status", "-created_at"]),
        ]

    def __str__(self):
        return f"{self.requester.username} — {self.get_request_type_display()} — {self.get_status_display()}"

    @property
    def is_leave(self):
        return self.request_type == self.RequestType.LEAVE

    @property
    def leave_days(self):
        if self.is_leave and self.leave_start_date and self.leave_end_date:
            return (self.leave_end_date - self.leave_start_date).days + 1
        return 0

    @property
    def status_color(self):
        return {
            "pending": "yellow",
            "approved": "green",
            "rejected": "red",
            "cancelled": "gray",
        }.get(self.status, "gray")

    @property
    def type_color(self):
        return {
            "leave": "blue",
            "equipment": "purple",
            "other": "gray",
        }.get(self.request_type, "gray")

    @property
    def file_size_display(self):
        if not self.file:
            return None
        try:
            size = self.file.size
        except (FileNotFoundError, OSError):
            return None
        if size < 1024 * 1024:
            return f"{size / 1024:.1f} کیلوبایت"
        return f"{size / (1024 * 1024):.1f} مگابایت"

    @property
    def file_extension(self):
        if not self.file:
            return None
        return os.path.splitext(self.file.name)[1].lower().lstrip(".")


class RequestComment(models.Model):
    request = models.ForeignKey(
        PersonnelRequest,
        on_delete=models.CASCADE,
        related_name="comments",
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="request_comments",
    )
    text = models.TextField(_("متن کامنت"))
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("کامنت درخواست")
        verbose_name_plural = _("کامنت‌های درخواست")
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.author.username}: {self.text[:50]}"


class Notification(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
        verbose_name=_("کاربر"),
    )
    title = models.CharField(_("عنوان"), max_length=200)
    message = models.TextField(_("پیام"))
    link = models.CharField(_("لینک"), max_length=500, blank=True)
    is_read = models.BooleanField(_("خوانده‌شده"), default=False, db_index=True)
    created_at = models.DateTimeField(_("زمان ایجاد"), auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = _("نوتیفیکیشن")
        verbose_name_plural = _("نوتیفیکیشن‌ها")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "is_read", "-created_at"]),
        ]

    def __str__(self):
        return f"{self.user.username} — {self.title}"

    @staticmethod
    def notify(user, title, message, link=""):
        return Notification.objects.create(
            user=user, title=title, message=message, link=link,
        )

    @staticmethod
    def notify_managers(title, message, link=""):
        User = get_user_model()
        managers = User.objects.filter(
            role__in=["manager", "supervisor"], is_active=True,
        )
        notifs = [
            Notification(user=m, title=title, message=message, link=link)
            for m in managers
        ]
        Notification.objects.bulk_create(notifs)