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
    # اسنپ
    path("snapshots/", views.snapshot_list, name="snapshot_list"),
    path("snapshots/create/", views.snapshot_create, name="snapshot_create"),
    path("snapshots/<int:pk>/", views.snapshot_detail, name="snapshot_detail"),
    path("snapshots/<int:pk>/edit/", views.snapshot_update, name="snapshot_update"),
    path("snapshots/<int:pk>/delete/", views.snapshot_delete, name="snapshot_delete"),
    path("snapshots/export/", views.snapshot_export_excel, name="snapshot_export_excel"),
    # تردد پرسنل حراست
    path("shift-handovers/", views.shift_handover_list, name="shift_handover_list"),
    path("shift-handovers/create/", views.shift_handover_create, name="shift_handover_create"),
    path("shift-handovers/<int:pk>/", views.shift_handover_detail, name="shift_handover_detail"),
    path("shift-handovers/<int:pk>/edit/", views.shift_handover_update, name="shift_handover_update"),
    path("shift-handovers/<int:pk>/delete/", views.shift_handover_delete, name="shift_handover_delete"),
    path("shift-handovers/export/", views.shift_handover_export_excel, name="shift_handover_export_excel"),
]