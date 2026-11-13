"""
Manager سفارشی برای Task.
به‌صورت پیش‌فرض تسک‌های حذف‌شده رو نشون نمی‌ده.
"""

from django.db import models


class TaskManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(is_deleted=False)


class AllTasksManager(models.Manager):
    """برای دیدن همه‌ی تسک‌ها (شامل حذف‌شده‌ها) — برای مدیر"""

    def get_queryset(self):
        return super().get_queryset()