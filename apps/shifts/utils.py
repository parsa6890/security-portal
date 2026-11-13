"""
ابزارهای تاریخ شمسی برای شیفت‌بندی.
"""

import jdatetime
from datetime import date, timedelta


def to_jalali_str(gregorian_date):
    """تبدیل تاریخ میلادی به رشته شمسی"""
    if not gregorian_date:
        return ""
    if isinstance(gregorian_date, str):
        from datetime import datetime
        gregorian_date = datetime.strptime(gregorian_date, "%Y-%m-%d").date()
    j = jdatetime.date.fromgregorian(date=gregorian_date)
    return j.strftime("%Y/%m/%d")


def to_jalali_with_weekday(gregorian_date):
    """تاریخ شمسی با روز هفته"""
    if not gregorian_date:
        return ""
    j = jdatetime.date.fromgregorian(date=gregorian_date)
    weekdays = ["شنبه", "یک‌شنبه", "دوشنبه", "سه‌شنبه", "چهارشنبه", "پنج‌شنبه", "جمعه"]
    return f"{j.strftime('%Y/%m/%d')} — {weekdays[j.weekday()]}"


def jalali_to_gregorian(jalali_str):
    """
    تبدیل رشته شمسی (YYYY/MM/DD) به تاریخ میلادی
    """
    if not jalali_str:
        return None
    try:
        parts = jalali_str.replace("-", "/").split("/")
        if len(parts) != 3:
            return None
        year, month, day = int(parts[0]), int(parts[1]), int(parts[2])
        j = jdatetime.date(year, month, day)
        return j.togregorian()
    except (ValueError, TypeError):
        return None


def get_period_20_to_20(today=None):
    """
    محاسبه‌ی دوره‌ی ۲۰ تا ۲۰ (شمسی) بر اساس یه تاریخ.
    برمی‌گردونه: (start_gregorian, end_gregorian, start_jalali_str, end_jalali_str)
    """
    if today is None:
        today = date.today()

    # امروز به شمسی
    today_j = jdatetime.date.fromgregorian(date=today)
    year, month, day = today_j.year, today_j.month, today_j.day

    # تعیین شروع دوره
    if day >= 20:
        # دوره از ۲۰ همین ماه شروع می‌شه
        start_j = jdatetime.date(year, month, 20)
        # پایان: ۲۰ ماه بعد
        if month == 12:
            end_j = jdatetime.date(year + 1, 1, 20)
        else:
            end_j = jdatetime.date(year, month + 1, 20)
    else:
        # دوره از ۲۰ ماه قبل شروع شده
        if month == 1:
            start_j = jdatetime.date(year - 1, 12, 20)
        else:
            start_j = jdatetime.date(year, month - 1, 20)
        end_j = jdatetime.date(year, month, 20)

    return (
        start_j.togregorian(),
        end_j.togregorian(),
        start_j.strftime("%Y/%m/%d"),
        end_j.strftime("%Y/%m/%d"),
    )


def generate_shift_dates(start_date, end_date):
    """
    تولید لیست تاریخ‌های میلادی بین start_date و end_date (شامل هر دو).
    """
    dates = []
    current = start_date
    while current <= end_date:
        dates.append(current)
        current += timedelta(days=1)
    return dates


def get_day_index(day_number):
    """
    day_number: شماره روز از ۱ شروع می‌شه.
    برمی‌گردونه: 1, 2, 3 (چرخش ۳ روزه)
    """
    return ((day_number - 1) % 3) + 1