"""
خروجی Excel گزارش‌ها.
"""

from datetime import datetime
from io import BytesIO

from django.http import HttpResponse
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

from .models import VisitorLog


def _style_header(ws, headers):
    """استایل هدر Excel"""
    header_fill = PatternFill(start_color="C9971B", end_color="C9971B", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF", size=11)
    for col, h in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=h)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 25


def export_visitor_logs():
    """خروجی Excel از تردد مراجعین"""
    logs = VisitorLog.objects.filter(is_deleted=False).select_related(
        "responding_colleague", "created_by"
    ).order_by("-report_date", "-entry_time")

    wb = Workbook()
    ws = wb.active
    ws.title = "تردد مراجعین"
    ws.sheet_view.rightToLeft = True

    headers = [
        "تاریخ", "نام و نام خانوادگی", "کد ملی", "شرکت/سازمان", "پست سازمانی",
        "ساعت ورود", "ساعت خروج", "شخص ملاقات‌شونده", "هماهنگ‌کننده",
        "شماره مجوز", "تاریخ صدور مجوز", "تاریخ پایان مجوز",
        "رسانه دارای مجوز", "همکار پاسخگو", "توضیحات",
    ]
    _style_header(ws, headers)

    for row, log in enumerate(logs, 2):
        ws.cell(row=row, column=1, value=log.report_date_jalali)
        ws.cell(row=row, column=2, value=log.full_name)
        ws.cell(row=row, column=3, value=log.national_id or "*")
        ws.cell(row=row, column=4, value=log.company or "*")
        ws.cell(row=row, column=5, value=log.position or "*")
        ws.cell(row=row, column=6, value=log.entry_time.strftime("%H:%M") if log.entry_time else "*")
        ws.cell(row=row, column=7, value=log.exit_time.strftime("%H:%M") if log.exit_time else "*")
        ws.cell(row=row, column=8, value=log.visited_person or "*")
        ws.cell(row=row, column=9, value=log.coordinator or "*")
        ws.cell(row=row, column=10, value=log.permit_number or "*")
        ws.cell(row=row, column=11, value=log.permit_issue_date_jalali or "*")
        ws.cell(row=row, column=12, value=log.permit_expiry_date_jalali or "*")
        ws.cell(row=row, column=13, value=log.authorized_media or "*")
        ws.cell(row=row, column=14, value=log.responding_colleague.get_full_name() if log.responding_colleague else "*")
        ws.cell(row=row, column=15, value=log.description or "*")

    widths = [12, 25, 12, 25, 20, 12, 12, 25, 20, 15, 15, 15, 30, 20, 30]
    for col, w in enumerate(widths, 1):
        ws.column_dimensions[chr(64 + col) if col <= 26 else "A" + chr(64 + col - 26)].width = w

    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)

    filename = f"visitor_logs_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx"
    response = HttpResponse(
        buffer.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response

def export_snapshots():
    """خروجی Excel از اسنپ‌ها"""
    from .models import Snapshot

    logs = Snapshot.objects.filter(is_deleted=False).select_related(
        "created_by"
    ).order_by("-report_date", "-request_time")

    wb = Workbook()
    ws = wb.active
    ws.title = "اسنپ"
    ws.sheet_view.rightToLeft = True

    headers = [
        "تاریخ", "نام و نام خانوادگی", "مسیر درخواستی", "مبلغ (تومان)",
        "ساعت درخواست", "رفت و برگشت", "توقف در مسیر", "توضیحات",
    ]
    _style_header(ws, headers)

    for row, log in enumerate(logs, 2):
        ws.cell(row=row, column=1, value=log.report_date_jalali)
        ws.cell(row=row, column=2, value=log.full_name)
        ws.cell(row=row, column=3, value=log.requested_route)
        ws.cell(row=row, column=4, value=log.amount)
        ws.cell(row=row, column=5, value=log.request_time.strftime("%H:%M") if log.request_time else "*")
        ws.cell(row=row, column=6, value=log.get_round_trip_display() or "*")
        ws.cell(row=row, column=7, value=log.stop_on_route or "*")
        ws.cell(row=row, column=8, value=log.description or "*")

    widths = [12, 25, 30, 15, 12, 15, 25, 30]
    for col, w in enumerate(widths, 1):
        ws.column_dimensions[chr(64 + col)].width = w

    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)

    filename = f"snapshots_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx"
    response = HttpResponse(
        buffer.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response

def export_shift_handovers():
    """خروجی Excel از تردد پرسنل حراست"""
    from .models import ShiftHandover

    logs = ShiftHandover.objects.filter(is_deleted=False).select_related(
        "shift_assignment"
    ).prefetch_related("outgoing_personnel", "incoming_personnel").order_by("-report_date")

    wb = Workbook()
    ws = wb.active
    ws.title = "تردد پرسنل حراست"
    ws.sheet_view.rightToLeft = True

    headers = [
        "تاریخ", "گروه شیفت", "پرسنل خروجی", "ساعت خروج", "توضیح خروج",
        "پرسنل ورودی", "ساعت ورود", "توضیح ورود",
    ]
    _style_header(ws, headers)

    for row, log in enumerate(logs, 2):
        outgoing = ", ".join(p.get_full_name() or p.username for p in log.outgoing_personnel.all())
        incoming = ", ".join(p.get_full_name() or p.username for p in log.incoming_personnel.all())

        ws.cell(row=row, column=1, value=log.report_date_jalali)
        ws.cell(row=row, column=2, value=f"گروه {log.shift_assignment.group.group_number}")
        ws.cell(row=row, column=3, value=outgoing or "*")
        ws.cell(row=row, column=4, value=log.exit_time.strftime("%H:%M") if log.exit_time else "*")
        ws.cell(row=row, column=5, value=log.exit_note or "*")
        ws.cell(row=row, column=6, value=incoming or "*")
        ws.cell(row=row, column=7, value=log.entry_time.strftime("%H:%M") if log.entry_time else "*")
        ws.cell(row=row, column=8, value=log.entry_note or "*")

    widths = [12, 12, 30, 12, 25, 30, 12, 25]
    for col, w in enumerate(widths, 1):
        ws.column_dimensions[chr(64 + col)].width = w

    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)

    filename = f"shift_handovers_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx"
    response = HttpResponse(
        buffer.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response