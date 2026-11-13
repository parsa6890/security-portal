"""
URLs درخواست‌های پرسنل + نوتیفیکیشن.
"""

from django.urls import path
from . import views

app_name = "personnel_requests"

urlpatterns = [
    # پرسنل
    path("mine/", views.my_requests, name="my_requests"),
    path("create/", views.request_create, name="request_create"),
    path("<int:pk>/", views.request_detail, name="request_detail"),
    path("<int:pk>/cancel/", views.request_cancel, name="request_cancel"),
    path("<int:pk>/download/", views.request_download, name="request_download"),

    # مدیر/سرپرست
    path("all/", views.all_requests, name="all_requests"),
    path("<int:pk>/review/", views.request_review, name="request_review"),

    # نوتیفیکیشن
    path("notifications/", views.notification_list, name="notification_list"),
    path("notifications/<int:pk>/read/", views.notification_read, name="notification_read"),
    path("notifications/read-all/", views.notification_read_all, name="notification_read_all"),
]