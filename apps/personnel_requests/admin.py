"""
پنل ادمین درخواست‌های پرسنل + نوتیفیکیشن.
"""

from django.contrib import admin
from django.utils.translation import gettext_lazy as _

from .models import PersonnelRequest, RequestComment, Notification


class RequestCommentInline(admin.TabularInline):
    model = RequestComment
    extra = 0
    readonly_fields = ("created_at",)


@admin.register(PersonnelRequest)
class PersonnelRequestAdmin(admin.ModelAdmin):
    list_display = (
        "subject", "requester", "request_type", "status",
        "is_leave", "leave_days", "created_at",
    )
    list_filter = ("request_type", "status", "leave_type", "created_at")
    search_fields = ("subject", "description", "requester__username", "requester__first_name")
    readonly_fields = ("created_at", "updated_at", "reviewed_at")
    inlines = [RequestCommentInline]

    fieldsets = (
        (None, {"fields": ("requester", "request_type", "subject", "description")}),
        (_("مرخصی"), {"fields": ("leave_type", "leave_start_date", "leave_end_date")}),
        (_("پیوست"), {"fields": ("file",)}),
        (_("بررسی"), {"fields": ("status", "reviewed_by", "reviewed_at", "manager_comment")}),
        (_("تاریخ‌ها"), {"fields": ("created_at", "updated_at"), "classes": ("collapse",)}),
    )


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("user", "title", "is_read", "created_at")
    list_filter = ("is_read", "created_at")
    search_fields = ("user__username", "title", "message")
    readonly_fields = ("created_at",)