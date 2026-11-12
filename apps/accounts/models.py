"""
مدل کاربر سفارشی برای سامانه حراست.
"""

from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils.translation import gettext_lazy as _

from .managers import UserManager


class User(AbstractUser):
    class Role(models.TextChoices):
        MANAGER = "manager", _("مدیر حراست")
        SUPERVISOR = "supervisor", _("سرپرست")
        GUARD = "guard", _("پرسنل حراست")

    email = models.EmailField(_("ایمیل"), unique=True)

    role = models.CharField(
        _("نقش"),
        max_length=20,
        choices=Role.choices,
        default=Role.GUARD,
        db_index=True,
        help_text=_("نقش کاربر در سامانه را مشخص می‌کند."),
    )

    phone = models.CharField(
        _("شماره تماس"),
        max_length=15,
        blank=True,
        help_text=_("مثال: 09121234567"),
    )

    personnel_code = models.CharField(
        _("کد پرسنلی"),
        max_length=20,
        blank=True,
        null=True,
        unique=True,
        help_text=_("فقط برای پرسنل حراست"),
    )

    created_at = models.DateTimeField(_("تاریخ ایجاد"), auto_now_add=True)
    updated_at = models.DateTimeField(_("تاریخ بروزرسانی"), auto_now=True)

    objects = UserManager()

    class Meta:
        verbose_name = _("کاربر")
        verbose_name_plural = _("کاربران")
        ordering = ["-date_joined"]

    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.get_role_display()})"

    @property
    def is_manager(self):
        return self.role == self.Role.MANAGER

    @property
    def is_supervisor(self):
        return self.role == self.Role.SUPERVISOR

    @property
    def is_guard(self):
        return self.role == self.Role.GUARD

    @property
    def is_admin_role(self):
        return self.role in (self.Role.MANAGER, self.Role.SUPERVISOR)