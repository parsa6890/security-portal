"""
پنل ادمین صورت‌جلسه.
"""

from django.contrib import admin
from django.utils.translation import gettext_lazy as _

from .models import MeetingMinutes


@admin.register(MeetingMinutes)
class MeetingMinutesAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "meeting_date",
        "created_by",
        "is_deleted",
        "created_at",
    )
    list_filter = ("is_deleted", "meeting_date", "created_at")
    search_fields = ("title", "attendees", "content")
    readonly_fields = ("created_at", "updated_at", "deleted_at", "deleted_by")
    ordering = ("-meeting_date",)

    fieldsets = (
        (None, {"fields": ("title", "meeting_date", "created_by")}),
        (_("محتوا"), {"fields": ("attendees", "content", "file")}),
        (_("حذف"), {"fields": ("is_deleted", "deleted_at", "deleted_by"), "classes": ("collapse",)}),
        (_("تاریخ‌ها"), {"fields": ("created_at", "updated_at"), "classes": ("collapse",)}),
    )

    def get_queryset(self, request):
        return MeetingMinutes.all_objects.all()