from django.apps import AppConfig


class PersonnelRequestsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.personnel_requests"
    verbose_name = "درخواست‌های پرسنل"

    def ready(self):
        # ایمپورت سیگنال‌ها
        import apps.personnel_requests.signals  # noqa