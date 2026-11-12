"""
پنل مدیریت کاربران.

فقط ادمین‌ها (manager یا supervisor) می‌تونن کاربر بسازن.
کاربران عادی به این پنل دسترسی ندارن.
"""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from django.utils.translation import gettext_lazy as _

from .models import User


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    """پنل مدیریت کاربران سفارشی."""

    list_display = (
        "username",
        "get_full_name",
        "email",
        "role",
        "personnel_code",
        "is_active",
        "date_joined",
    )
    list_filter = ("role", "is_active", "is_staff", "is_superuser")
    search_fields = ("username", "email", "first_name", "last_name", "personnel_code")
    ordering = ("-date_joined",)
    readonly_fields = ("created_at", "updated_at", "last_login", "date_joined")

    fieldsets = (
        (None, {"fields": ("username", "password")}),
        (_("اطلاعات شخصی"), {
            "fields": ("first_name", "last_name", "email", "phone", "personnel_code")
        }),
        (_("نقش و دسترسی"), {
            "fields": ("role", "is_active", "is_staff", "is_superuser", "groups", "user_permissions")
        }),
        (_("تاریخ‌ها"), {
            "fields": ("last_login", "date_joined", "created_at", "updated_at"),
            "classes": ("collapse",),
        }),
    )

    add_fieldsets = (
        (None, {
            "classes": ("wide",),
            "fields": (
                "username", "email", "password1", "password2",
                "first_name", "last_name", "role", "phone", "personnel_code",
                "is_active", "is_staff",
            ),
        }),
    )