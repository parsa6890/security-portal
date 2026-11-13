"""
URLconf اصلی پروژه.
"""

from django.contrib import admin
from django.urls import path, include
from django.contrib.auth import views as auth_views
from django.views.generic import RedirectView
from django.conf import settings
from django.conf.urls.static import static

from apps.core.views import home
from apps.personnel_requests.views import notification_list

urlpatterns = [
    path("admin/", admin.site.urls),

    path("", RedirectView.as_view(pattern_name="home", permanent=False)),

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

    path("dashboard/", home, name="home"),

    # اپ‌ها
    path("tasks/", include("apps.tasks.urls")),
    path("minutes/", include("apps.minutes.urls")),
    path("shifts/", include("apps.shifts.urls")),
    path("requests/", include("apps.personnel_requests.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)