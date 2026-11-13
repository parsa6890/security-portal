"""
URLconf اصلی پروژه.
"""

from django.contrib import admin
from django.urls import path, include
from django.contrib.auth import views as auth_views
from django.views.generic import RedirectView

from apps.core.views import home

urlpatterns = [
    path("admin/", admin.site.urls),

    # صفحه‌ی اصلی
    path("", RedirectView.as_view(pattern_name="home", permanent=False)),

    # لاگین / لاگ‌اوت
    path(
        "login/",
        auth_views.LoginView.as_view(
            template_name="core/login.html",
            redirect_authenticated_user=True,
        ),
        name="login",
    ),
    path(
        "logout/",
        auth_views.LogoutView.as_view(),
        name="logout",
    ),

    # داشبورد
    path("dashboard/", home, name="home"),

    # اپ‌ها
    path("tasks/", include("apps.tasks.urls")),
]