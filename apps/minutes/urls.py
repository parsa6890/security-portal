"""
URLs صورت‌جلسه.
"""

from django.urls import path
from . import views

app_name = "minutes"

urlpatterns = [
    path("", views.minutes_list, name="minutes_list"),
    path("create/", views.minutes_create, name="minutes_create"),
    path("<int:pk>/", views.minutes_detail, name="minutes_detail"),
    path("<int:pk>/edit/", views.minutes_update, name="minutes_update"),
    path("<int:pk>/delete/", views.minutes_delete, name="minutes_delete"),
    path("<int:pk>/download/", views.minutes_download, name="minutes_download"),
]