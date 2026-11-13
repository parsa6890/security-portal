"""
فرم‌های درخواست‌های پرسنل.
"""

from django import forms
from django.utils.translation import gettext_lazy as _

from .models import PersonnelRequest


class PersonnelRequestForm(forms.ModelForm):
    """فرم ارسال درخواست جدید"""

    class Meta:
        model = PersonnelRequest
        fields = [
            "request_type", "subject", "description",
            "leave_type", "leave_start_date", "leave_end_date",
            "file",
        ]
        widgets = {
            "request_type": forms.Select(attrs={
                "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 outline-none transition",
                "id": "id_request_type",
            }),
            "subject": forms.TextInput(attrs={
                "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 outline-none transition",
                "placeholder": "موضوع درخواست",
            }),
            "description": forms.Textarea(attrs={
                "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 outline-none transition",
                "rows": 5,
                "placeholder": "توضیحات کامل درخواست...",
            }),
            "leave_type": forms.Select(attrs={
                "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 outline-none transition",
                "id": "id_leave_type",
            }),
            "leave_start_date": forms.DateInput(attrs={
                "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 outline-none transition",
                "type": "date",
                "id": "id_leave_start_date",
            }),
            "leave_end_date": forms.DateInput(attrs={
                "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 outline-none transition",
                "type": "date",
                "id": "id_leave_end_date",
            }),
            "file": forms.FileInput(attrs={
                "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 outline-none transition file:mr-4 file:py-1 file:px-3 file:rounded file:border-0 file:bg-brand-600 file:text-white file:cursor-pointer",
                "accept": ".pdf,.jpg,.jpeg,.png,.doc,.docx",
            }),
        }

    def clean(self):
        cleaned = super().clean()
        rt = cleaned.get("request_type")

        if rt == PersonnelRequest.RequestType.LEAVE:
            if not cleaned.get("leave_type"):
                self.add_error("leave_type", _("برای درخواست مرخصی، نوع مرخصی الزامی است."))
            start = cleaned.get("leave_start_date")
            end = cleaned.get("leave_end_date")
            if not start:
                self.add_error("leave_start_date", _("تاریخ شروع مرخصی الزامی است."))
            if not end:
                self.add_error("leave_end_date", _("تاریخ پایان مرخصی الزامی است."))
            if start and end and end < start:
                self.add_error("leave_end_date", _("تاریخ پایان نمی‌تواند قبل از شروع باشد."))

        return cleaned

    def clean_file(self):
        f = self.cleaned_data.get("file")
        if f and f.size > 5 * 1024 * 1024:
            raise forms.ValidationError(_("حجم فایل نباید بیشتر از ۵ مگابایت باشد."))
        return f


class ReviewForm(forms.Form):
    """فرم تایید/رد درخواست توسط مدیر"""

    ACTION_CHOICES = [
        ("approve", _("تایید")),
        ("reject", _("رد")),
    ]

    action = forms.ChoiceField(
        label=_("عملیات"),
        choices=ACTION_CHOICES,
        widget=forms.RadioSelect(attrs={
            "class": "text-brand-500",
        }),
    )

    manager_comment = forms.CharField(
        label=_("نظر مدیر"),
        required=False,
        widget=forms.Textarea(attrs={
            "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 outline-none transition",
            "rows": 4,
            "placeholder": "دلیل تایید یا رد درخواست...",
        }),
    )

    def clean(self):
        cleaned = super().clean()
        action = cleaned.get("action")
        comment = cleaned.get("manager_comment", "").strip()
        if action == "reject" and not comment:
            self.add_error("manager_comment", _("برای رد درخواست، دلیل الزامی است."))
        return cleaned