"""
فرم‌های وظایف.
"""

from django import forms
from django.utils.translation import gettext_lazy as _

from apps.accounts.models import User
from .models import Task


class TaskCreateForm(forms.ModelForm):
    """فرم ایجاد/ویرایش تسک توسط مدیر/سرپرست"""

    # فیلد تاریخ رو به صورت CharField تعریف می‌کنیم تا هر رشته‌ای رو قبول کنه
    deadline = forms.CharField(
        label=_("مهلت انجام"),
        required=False,
        widget=forms.TextInput(attrs={
            "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 focus:ring-1 focus:ring-brand-500 outline-none transition text-center",
            "placeholder": "1405/08/30 14:30",
            "autocomplete": "off",
            "data-jdp": "",  # فعال‌سازی تقویم شمسی
        }),
    )

    class Meta:
        model = Task
        fields = ["title", "description", "assigned_to", "priority", "deadline"]
        widgets = {
            "title": forms.TextInput(attrs={
                "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 focus:ring-1 focus:ring-brand-500 outline-none transition",
                "placeholder": "عنوان وظیفه",
            }),
            "description": forms.Textarea(attrs={
                "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 focus:ring-1 focus:ring-brand-500 outline-none transition",
                "rows": 4,
                "placeholder": "توضیحات وظیفه (اختیاری)",
            }),
            "assigned_to": forms.Select(attrs={
                "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 focus:ring-1 focus:ring-brand-500 outline-none transition",
            }),
            "priority": forms.Select(attrs={
                "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 focus:ring-1 focus:ring-brand-500 outline-none transition",
            }),
        }

    def __init__(self, *args, **kwargs):
        current_user = kwargs.pop("current_user", None)
        super().__init__(*args, **kwargs)

        # مقدار اولیه برای فیلد تاریخ (تبدیل تاریخ میلادی دیتابیس به شمسی)
        if self.instance and self.instance.pk and self.instance.deadline:
            from apps.shifts.utils import to_jalali_str
            jalali_date = to_jalali_str(self.instance.deadline)
            time_str = self.instance.deadline.strftime("%H:%M")
            self.fields["deadline"].initial = f"{jalali_date} {time_str}"

        if current_user is None:
            self.fields["assigned_to"].queryset = User.objects.none()
        elif current_user.is_superuser or current_user.role == "manager":
            self.fields["assigned_to"].queryset = User.objects.filter(
                is_active=True
            ).order_by("role", "first_name", "last_name")
        elif current_user.role == "supervisor":
            self.fields["assigned_to"].queryset = User.objects.filter(
                is_active=True,
                role__in=["supervisor", "guard"],
            ).order_by("role", "first_name", "last_name")
        else:
            self.fields["assigned_to"].queryset = User.objects.filter(
                pk=current_user.pk
            )

        if current_user and current_user.role == "guard":
            self.fields["assigned_to"].widget = forms.HiddenInput()
            self.fields["assigned_to"].initial = current_user

    def clean_deadline(self):
        """تبدیل رشته تاریخ و ساعت شمسی به datetime میلادی برای ذخیره در دیتابیس"""
        deadline_str = self.cleaned_data.get("deadline")
        if not deadline_str:
            return None

        from apps.shifts.utils import jalali_to_gregorian
        from datetime import datetime, time
        import re

        # اگه رشته شامل ساعت بود (مثل "1405/08/30 14:30")
        if " " in deadline_str:
            parts = deadline_str.split(" ")
            date_part = parts[0]
            time_part = parts[1] if len(parts) > 1 else "23:59"
            
            g_date = jalali_to_gregorian(date_part)
            if not g_date:
                raise forms.ValidationError(_("تاریخ مهلت نامعتبر است. فرمت: YYYY/MM/DD"))
            
            try:
                hour, minute = map(int, time_part.split(":"))
            except (ValueError, AttributeError):
                hour, minute = 23, 59
            
            return datetime.combine(g_date, time(hour, minute))

        # اگه فقط تاریخ بود (بدون ساعت)
        g_date = jalali_to_gregorian(deadline_str)
        if not g_date:
            raise forms.ValidationError(_("تاریخ مهلت نامعتبر است. فرمت: YYYY/MM/DD"))
        return datetime.combine(g_date, time(23, 59))


class TaskReportForm(forms.ModelForm):
    """فرم ثبت گزارش کار توسط پرسنل"""

    class Meta:
        model = Task
        fields = ["report", "status"]
        widgets = {
            "report": forms.Textarea(attrs={
                "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 outline-none transition",
                "rows": 6,
                "placeholder": "گزارش کار خود را اینجا بنویسید...",
            }),
            "status": forms.Select(attrs={
                "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 outline-none transition",
            }),
        }

    def clean_status(self):
        status = self.cleaned_data.get("status")
        if status == Task.Status.CANCELLED:
            raise forms.ValidationError(_("شما نمی‌توانید وظیفه را لغو کنید."))
        return status


class TaskRatingForm(forms.Form):
    """فرم امتیازدهی 10 ستاره به وظیفه"""

    rating = forms.ChoiceField(
        label=_("امتیاز"),
        choices=[(i, f"{i} ستاره") for i in range(1, 11)],
        widget=forms.RadioSelect(attrs={
            "class": "flex gap-2",
        }),
    )