"""
URLs وظایف.
"""

from django.urls import path
from . import views

app_name = "tasks"

urlpatterns = [
    # مدیر/سرپرست
    path("", views.task_list, name="task_list"),
    path("create/", views.task_create, name="task_create"),
    path("<int:pk>/edit/", views.task_update, name="task_update"),
    path("<int:pk>/delete/", views.task_delete, name="task_delete"),
    path("export/excel/", views.task_export_excel, name="task_export_excel"),
    path("<int:pk>/rate/", views.task_rate, name="task_rate"),
    path("reports/performance/", views.performance_report, name="performance_report"),

    # پرسنل
    path("my/", views.my_tasks, name="my_tasks"),

    # مشترک
    path("<int:pk>/", views.task_detail, name="task_detail"),
    path("<int:pk>/report/", views.task_report, name="task_report"),
]