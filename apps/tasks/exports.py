"""
خروجی Excel وظایف.
"""

from datetime import datetime
from io import BytesIO

from django.http import HttpResponse
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

from .models import Task


def export_tasks_excel(tasks_qs):
    """خروجی Excel از لیست وظایف"""
    wb = Workbook()
    ws = wb.active
    ws.title = "وظایف"
    ws.sheet_view.rightToLeft = True

    # هدر
    headers = [
        "عنوان", "توضیحات", "اختصاص‌یافته به", "ایجاد‌کننده",
        "اولویت", "وضعیت", "مهلت", "گزارش کار", "زمان ثبت گزارش", "زمان ایجاد",
    ]
    header_fill = PatternFill(start_color="C9971B", end_color="C9971B", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF", size=11)

    for col, h in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=h)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    # داده‌ها
    for row, task in enumerate(tasks_qs, 2):
        ws.cell(row=row, column=1, value=task.title)
        ws.cell(row=row, column=2, value=task.description or "")
        ws.cell(row=row, column=3, value=task.assigned_to.get_full_name() or task.assigned_to.username)
        ws.cell(row=row, column=4, value=task.created_by.get_full_name() or task.created_by.username)
        ws.cell(row=row, column=5, value=task.get_priority_display())
        ws.cell(row=row, column=6, value=task.get_status_display())
        ws.cell(row=row, column=7, value=task.deadline.strftime("%Y-%m-%d %H:%M") if task.deadline else "")
        ws.cell(row=row, column=8, value=task.report or "")
        ws.cell(row=row, column=9, value=task.report_submitted_at.strftime("%Y-%m-%d %H:%M") if task.report_submitted_at else "")
        ws.cell(row=row, column=10, value=task.created_at.strftime("%Y-%m-%d %H:%M") if task.created_at else "")

    # عرض ستون‌ها
    widths = [25, 40, 20, 20, 12, 15, 18, 40, 18, 18]
    for col, w in enumerate(widths, 1):
        ws.column_dimensions[chr(64 + col)].width = w

    # ارتفاع هدر
    ws.row_dimensions[1].height = 25

    # ذخیره
    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)

    filename = f"tasks_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx"
    response = HttpResponse(
        buffer.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response