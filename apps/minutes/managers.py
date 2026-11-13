"""
Manager سفارشی برای MeetingMinutes.
"""

from django.db import models


class MeetingMinutesManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(is_deleted=False)


class AllMinutesManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset()