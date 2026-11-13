"""
فرم‌های وظایف.
"""

from django import forms
from django.utils.translation import gettext_lazy as _

from apps.accounts.models import User
from .models import Task


class TaskCreateForm(forms.ModelForm):
    """فرم ایجاد تسک توسط مدیر/سرپرست"""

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
            "deadline": forms.DateTimeInput(attrs={
                "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 focus:ring-1 focus:ring-brand-500 outline-none transition",
                "type": "datetime-local",
            }),
        }

    def __init__(self, *args, **kwargs):
        # کاربر فعلی رو از ویو می‌گیریم
        current_user = kwargs.pop("current_user", None)
        super().__init__(*args, **kwargs)

        if current_user is None:
            # اگه کاربر داده نشده، فقط خود کاربر (fallback امن)
            self.fields["assigned_to"].queryset = User.objects.none()
        elif current_user.is_superuser or current_user.role == "manager":
            # مدیر: همه (شامل خودش)
            self.fields["assigned_to"].queryset = User.objects.filter(
                is_active=True
            ).order_by("role", "first_name", "last_name")
        elif current_user.role == "supervisor":
            # سرپرست: همه به‌جز مدیر (شامل خودش)
            self.fields["assigned_to"].queryset = User.objects.filter(
                is_active=True,
                role__in=["supervisor", "guard"],
            ).order_by("role", "first_name", "last_name")
        else:
            # پرسنل: فقط خودش
            self.fields["assigned_to"].queryset = User.objects.filter(
                pk=current_user.pk
            )

        # اگه کاربر پرسنل هست، فیلد assigned_to رو مخفی کن (همیشه خودش)
        if current_user and current_user.role == "guard":
            self.fields["assigned_to"].widget = forms.HiddenInput()
            self.fields["assigned_to"].initial = current_user

        self.fields["deadline"].required = False


class TaskReportForm(forms.ModelForm):
    """فرم ثبت گزارش کار توسط پرسنل"""

    class Meta:
        model = Task
        fields = ["report", "status"]
        widgets = {
            "report": forms.Textarea(attrs={
                "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 focus:ring-1 focus:ring-brand-500 outline-none transition",
                "rows": 6,
                "placeholder": "گزارش کار خود را اینجا بنویسید...",
            }),
            "status": forms.Select(attrs={
                "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 focus:ring-1 focus:ring-brand-500 outline-none transition",
            }),
        }

    def clean_status(self):
        status = self.cleaned_data.get("status")
        if status == Task.Status.CANCELLED:
            raise forms.ValidationError(_("شما نمی‌توانید وظیفه را لغو کنید."))
        return status