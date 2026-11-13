"""
Context processors سراسری.
"""


def notifications(request):
    """شمارش نوتیفیکیشن‌های خوانده‌نشده برای کاربر لاگین‌کرده"""
    if not request.user.is_authenticated:
        return {"unread_notifications_count": 0}

    try:
        from apps.personnel_requests.models import Notification
        count = Notification.objects.filter(
            user=request.user, is_read=False
        ).count()
    except Exception:
        count = 0

    return {"unread_notifications_count": count}