"""
URLs گزارش‌ها.
"""

from django.urls import path
from . import views

app_name = "reports"

urlpatterns = [
    # تردد مراجعین
    path("visitors/", views.visitor_list, name="visitor_list"),
    path("visitors/create/", views.visitor_create, name="visitor_create"),
    path("visitors/<int:pk>/edit/", views.visitor_update, name="visitor_update"),
    path("visitors/<int:pk>/delete/", views.visitor_delete, name="visitor_delete"),
    path("visitors/export/", views.visitor_export_excel, name="visitor_export_excel"),
    path("visitors/<int:pk>/", views.visitor_detail, name="visitor_detail"),
]