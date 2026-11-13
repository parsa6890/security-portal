"""
URLs شیفت‌بندی.
"""

from django.urls import path
from . import views

app_name = "shifts"

urlpatterns = [
    # دوره‌ها
    path("", views.period_list, name="period_list"),
    path("create/", views.period_create, name="period_create"),
    path("<int:pk>/", views.period_detail, name="period_detail"),
    path("<int:pk>/regenerate/", views.period_regenerate, name="period_regenerate"),
    path("<int:pk>/toggle-lock/", views.period_toggle_lock, name="period_toggle_lock"),
    path("<int:pk>/export/excel/", views.period_export_excel, name="period_export_excel"),

    # مرخصی
    path("<int:period_pk>/leave/create/", views.leave_create, name="leave_create"),
    path("leave/<int:pk>/substitute/", views.leave_substitute, name="leave_substitute"),
    path("leave/<int:pk>/delete/", views.leave_delete, name="leave_delete"),
]