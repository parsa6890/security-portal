"""
خروجی Excel لوحه شیفت.
"""

from datetime import datetime
from io import BytesIO

from django.http import HttpResponse
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

from .models import ShiftAssignment, Leave


def export_shift_period_excel(period):
    """خروجی Excel لوحه‌ی شیفت یک دوره"""
    wb = Workbook()
    ws = wb.active
    # عنوان sheet نباید شامل / باشد
    safe_title = period.start_date_jalali.replace("/", "-")
    ws.title = f"شیفت {safe_title}"[:31]  # حداکثر ۳۱ کاراکتر
    ws.sheet_view.rightToLeft = True

    # هدر
    headers = ["تاریخ", "روز هفته", "گروه", "نفرات شیفت", "مرخصی", "اضافه‌کار (جایگزین)"]
    header_fill = PatternFill(start_color="C9971B", end_color="C9971B", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF", size=11)

    for col, h in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=h)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    # داده‌ها
    assignments = (
        ShiftAssignment.objects
        .filter(period=period)
        .select_related("group")
        .prefetch_related("group__members")
        .order_by("date")
    )

    leaves = (
        Leave.objects
        .filter(period=period)
        .select_related("personnel")
        .prefetch_related("substitutes__substitute_person")
    )
    leaves_by_date = {}
    for lv in leaves:
        leaves_by_date.setdefault(lv.date, []).append(lv)

    for row, a in enumerate(assignments, 2):
        ws.cell(row=row, column=1, value=a.date_jalali)
        ws.cell(row=row, column=2, value=a.weekday_jalali)
        ws.cell(row=row, column=3, value=f"گروه {a.group.group_number}")
        ws.cell(row=row, column=4, value=", ".join(
            m.get_full_name() or m.username for m in a.group.members.all()
        ))

        day_leaves = leaves_by_date.get(a.date, [])
        leave_text = "\n".join(
            f"{lv.personnel.get_full_name() or lv.personnel.username} — {lv.get_leave_type_display()}"
            for lv in day_leaves
        ) if day_leaves else "—"
        ws.cell(row=row, column=5, value=leave_text)

        sub_text = ""
        for lv in day_leaves:
            for sub in lv.substitutes.all():
                sub_text += f"{sub.substitute_person.get_full_name() or sub.substitute_person.username} — {sub.get_shift_part_display()}\n"
        ws.cell(row=row, column=6, value=sub_text.strip() or "—")

    # عرض ستون‌ها
    widths = [12, 12, 10, 30, 30, 30]
    for col, w in enumerate(widths, 1):
        ws.column_dimensions[chr(64 + col)].width = w

    ws.row_dimensions[1].height = 25

    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)

    filename = f"shift_{period.start_date_jalali.replace('/', '-')}.xlsx"
    response = HttpResponse(
        buffer.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response