"""
فرم‌های وظایف.
"""

from django import forms
from django.utils.translation import gettext_lazy as _

from apps.accounts.models import User
from .models import Task


class TaskCreateForm(forms.ModelForm):
    """فرم ایجاد/ویرایش تسک توسط مدیر/سرپرست"""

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
            # فیلد مهلت انجام: یه فیلد متنی معمولی با کلاس data-jdp
            "deadline": forms.TextInput(attrs={
                "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 focus:ring-1 focus:ring-brand-500 outline-none transition text-center",
                "placeholder": "1405/08/30",
                "autocomplete": "off",
                "data-jdp": "",  # این باعث میشه تقویم باز بشه
            }),
        }

    def __init__(self, *args, **kwargs):
        current_user = kwargs.pop("current_user", None)
        super().__init__(*args, **kwargs)

        # مقدار اولیه برای فیلد تاریخ (تبدیل تاریخ میلادی دیتابیس به شمسی)
        if self.instance and self.instance.pk and self.instance.deadline:
            from apps.shifts.utils import to_jalali_str
            self.fields["deadline"].initial = to_jalali_str(self.instance.deadline)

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
        """تبدیل رشته تاریخ شمسی به تاریخ/ساعت برای ذخیره در دیتابیس"""
        deadline_j = self.cleaned_data.get("deadline")
        if not deadline_j:
            return None

        from apps.shifts.utils import jalali_to_gregorian
        from datetime import datetime, time

        # اگه رشته شمسی بود تبدیل کن
        if isinstance(deadline_j, str):
            g = jalali_to_gregorian(deadline_j)
            if not g:
                raise forms.ValidationError(_("تاریخ مهلت نامعتبر است. فرمت: YYYY/MM/DD"))
            return datetime.combine(g, time(23, 59))
        
        return deadline_j


class TaskReportForm(forms.ModelForm):
    """فرم ثبت گزارش کار توسط پرسنل"""
    # (همون کد قبلی، بدون تغییر)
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