"""
پنل ادمین شیفت‌بندی.
"""

from django.contrib import admin
from django.utils.translation import gettext_lazy as _

from .models import ShiftPeriod, ShiftGroup, ShiftAssignment, Leave, Substitute


class ShiftGroupInline(admin.TabularInline):
    model = ShiftGroup
    extra = 0
    filter_horizontal = ("members",)


@admin.register(ShiftPeriod)
class ShiftPeriodAdmin(admin.ModelAdmin):
    list_display = ("start_date_jalali", "end_date_jalali", "is_generated", "is_finalized", "created_by", "created_at")
    list_filter = ("is_finalized", "is_generated")
    readonly_fields = ("created_at", "updated_at")
    inlines = [ShiftGroupInline]

    fieldsets = (
        (None, {"fields": ("start_date_jalali", "end_date_jalali", "start_date", "end_date", "created_by")}),
        (_("وضعیت"), {"fields": ("is_generated", "is_finalized")}),
        (_("تاریخ‌ها"), {"fields": ("created_at", "updated_at"), "classes": ("collapse",)}),
    )


@admin.register(ShiftAssignment)
class ShiftAssignmentAdmin(admin.ModelAdmin):
    list_display = ("date_jalali", "weekday_jalali", "group", "period", "is_manual_override")
    list_filter = ("period", "group", "is_manual_override")
    search_fields = ("date_jalali",)
    ordering = ("-date",)


@admin.register(Leave)
class LeaveAdmin(admin.ModelAdmin):
    list_display = ("personnel", "date_jalali", "leave_type", "period", "registered_by")
    list_filter = ("leave_type", "period")
    search_fields = ("personnel__username", "personnel__first_name", "date_jalali")


@admin.register(Substitute)
class SubstituteAdmin(admin.ModelAdmin):
    list_display = ("substitute_person", "shift_part", "leave", "registered_by")
    list_filter = ("shift_part",)