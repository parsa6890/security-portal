"""
پنل ادمین وظایف.
"""

from django.contrib import admin
from django.utils.translation import gettext_lazy as _

from .models import Task


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "assigned_to",
        "priority",
        "status",
        "deadline",
        "is_deleted",
        "created_at",
    )
    list_filter = ("status", "priority", "is_deleted", "created_at")
    search_fields = ("title", "description", "assigned_to__username", "assigned_to__first_name")
    readonly_fields = ("created_at", "updated_at", "report_submitted_at", "deleted_at", "deleted_by")
    ordering = ("-created_at",)

    fieldsets = (
        (None, {"fields": ("title", "description")}),
        (_("اختصاص"), {"fields": ("assigned_to", "created_by", "deadline")}),
        (_("وضعیت"), {"fields": ("priority", "status")}),
        (_("گزارش کار"), {"fields": ("report", "report_submitted_at")}),
        (_("حذف"), {"fields": ("is_deleted", "deleted_at", "deleted_by"), "classes": ("collapse",)}),
        (_("تاریخ‌ها"), {"fields": ("created_at", "updated_at"), "classes": ("collapse",)}),
    )

    def get_queryset(self, request):
        # توی ادمین، همه رو نشون بده (شامل حذف‌شده‌ها)
        return Task.all_objects.all()