"""
میدل‌ور ثبت لاگ فعالیت‌های کاربران.
"""

from .models import ActivityLog


class ActivityLogMiddleware:
    """
    ثبت لاگ ورود/خروج کاربران.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        return response

    @staticmethod
    def get_client_ip(request):
        x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
        if x_forwarded_for:
            return x_forwarded_for.split(",")[0].strip()
        return request.META.get("REMOTE_ADDR")

    @classmethod
    def log(cls, request, action, description=""):
        """ثبت دستی لاگ"""
        try:
            ActivityLog.objects.create(
                user=request.user if request.user.is_authenticated else None,
                action=action,
                description=description,
                ip_address=cls.get_client_ip(request),
                user_agent=request.META.get("HTTP_USER_AGENT", "")[:255],
                path=request.path[:255],
            )
        except Exception:
            # لاگ نباید اپ رو crash کنه
            pass