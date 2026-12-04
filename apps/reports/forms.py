"""
فرم‌های گزارش‌ها.
"""

from django import forms
from django.utils.translation import gettext_lazy as _
from django.forms import inlineformset_factory

from apps.accounts.models import User
from apps.shifts.models import ShiftAssignment
from apps.shifts.utils import jalali_to_gregorian
from .models import (
    VisitorLog, Snapshot, ShiftHandover,
    OutgoingPersonnel, IncomingPersonnel,
)


class VisitorLogForm(forms.ModelForm):
    """فرم ایجاد/ویرایش تردد مراجعین"""

    report_date_jalali = forms.CharField(
        label=_("تاریخ گزارش"),
        max_length=10,
        widget=forms.TextInput(attrs={
            "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 outline-none transition text-center",
            "placeholder": "1405/09/10",
            "autocomplete": "off",
            "data-jdp": "",
        }),
    )
    permit_issue_date_jalali = forms.CharField(
        label=_("تاریخ صدور مجوز"),
        max_length=10,
        required=False,
        widget=forms.TextInput(attrs={
            "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 outline-none transition text-center",
            "placeholder": "1405/09/01",
            "autocomplete": "off",
            "data-jdp": "",
        }),
    )
    permit_expiry_date_jalali = forms.CharField(
        label=_("تاریخ پایان مجوز"),
        max_length=10,
        required=False,
        widget=forms.TextInput(attrs={
            "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 outline-none transition text-center",
            "placeholder": "1405/10/01",
            "autocomplete": "off",
            "data-jdp": "",
        }),
    )

    class Meta:
        model = VisitorLog
        fields = [
            "full_name", "national_id", "company", "position",
            "entry_time", "exit_time",
            "visited_person", "coordinator",
            "permit_number", "authorized_media",
            "responding_colleague", "description",
        ]
        widgets = {
            "full_name": forms.TextInput(attrs={
                "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 outline-none transition",
                "placeholder": "نام و نام خانوادگی",
            }),
            "national_id": forms.TextInput(attrs={
                "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 outline-none transition",
                "placeholder": "کد ملی (اختیاری)",
                "maxlength": "10",
            }),
            "company": forms.TextInput(attrs={
                "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 outline-none transition",
                "placeholder": "شرکت یا سازمان (اختیاری)",
            }),
            "position": forms.TextInput(attrs={
                "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 outline-none transition",
                "placeholder": "پست سازمانی (اختیاری)",
            }),
            "entry_time": forms.TimeInput(attrs={
                "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 outline-none transition text-center",
                "type": "time",
            }),
            "exit_time": forms.TimeInput(attrs={
                "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 outline-none transition text-center",
                "type": "time",
            }),
            "visited_person": forms.TextInput(attrs={
                "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 outline-none transition",
                "placeholder": "شخص ملاقات‌شونده",
            }),
            "coordinator": forms.TextInput(attrs={
                "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 outline-none transition",
                "placeholder": "نام شخص هماهنگ‌کننده (اختیاری)",
            }),
            "permit_number": forms.TextInput(attrs={
                "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 outline-none transition",
                "placeholder": "شماره مجوز (اختیاری)",
            }),
            "authorized_media": forms.Textarea(attrs={
                "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 outline-none transition",
                "rows": 2,
                "placeholder": "فلش - شماره سریال 1234، لپ‌تاپ - شماره سریال 5678 (اختیاری)",
            }),
            "responding_colleague": forms.Select(attrs={
                "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 outline-none transition",
            }),
            "description": forms.Textarea(attrs={
                "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 outline-none transition",
                "rows": 3,
                "placeholder": "توضیحات (اختیاری)",
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["responding_colleague"].queryset = User.objects.filter(
            is_active=True,
            role__in=["guard", "supervisor", "manager"],
        ).order_by("first_name", "last_name")
        self.fields["responding_colleague"].required = False

        if self.instance and self.instance.pk:
            if self.instance.report_date_jalali:
                self.fields["report_date_jalali"].initial = self.instance.report_date_jalali
            if self.instance.permit_issue_date_jalali:
                self.fields["permit_issue_date_jalali"].initial = self.instance.permit_issue_date_jalali
            if self.instance.permit_expiry_date_jalali:
                self.fields["permit_expiry_date_jalali"].initial = self.instance.permit_expiry_date_jalali

    def clean_report_date_jalali(self):
        val = self.cleaned_data.get("report_date_jalali")
        g = jalali_to_gregorian(val)
        if not g:
            raise forms.ValidationError(_("تاریخ گزارش نامعتبر است. فرمت: YYYY/MM/DD"))
        return val

    def clean_permit_issue_date_jalali(self):
        val = self.cleaned_data.get("permit_issue_date_jalali")
        if not val:
            return ""
        g = jalali_to_gregorian(val)
        if not g:
            raise forms.ValidationError(_("تاریخ صدور مجوز نامعتبر است."))
        return val

    def clean_permit_expiry_date_jalali(self):
        val = self.cleaned_data.get("permit_expiry_date_jalali")
        if not val:
            return ""
        g = jalali_to_gregorian(val)
        if not g:
            raise forms.ValidationError(_("تاریخ پایان مجوز نامعتبر است."))
        return val

    def clean(self):
        cleaned = super().clean()
        issue = cleaned.get("permit_issue_date_jalali")
        expiry = cleaned.get("permit_expiry_date_jalali")
        if issue and expiry:
            g_issue = jalali_to_gregorian(issue)
            g_expiry = jalali_to_gregorian(expiry)
            if g_issue and g_expiry and g_expiry < g_issue:
                self.add_error("permit_expiry_date_jalali", _("تاریخ پایان نمی‌تواند قبل از تاریخ صدور باشد."))
        return cleaned

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance.report_date = jalali_to_gregorian(self.cleaned_data["report_date_jalali"])
        instance.report_date_jalali = self.cleaned_data["report_date_jalali"]

        issue_j = self.cleaned_data.get("permit_issue_date_jalali")
        if issue_j:
            instance.permit_issue_date = jalali_to_gregorian(issue_j)
            instance.permit_issue_date_jalali = issue_j

        expiry_j = self.cleaned_data.get("permit_expiry_date_jalali")
        if expiry_j:
            instance.permit_expiry_date = jalali_to_gregorian(expiry_j)
            instance.permit_expiry_date_jalali = expiry_j

        if commit:
            instance.save()
        return instance


class SnapshotForm(forms.ModelForm):
    """فرم ایجاد/ویرایش اسنپ"""

    report_date_jalali = forms.CharField(
        label=_("تاریخ"),
        max_length=10,
        widget=forms.TextInput(attrs={
            "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 outline-none transition text-center",
            "placeholder": "1405/09/10",
            "autocomplete": "off",
            "data-jdp": "",
        }),
    )

    class Meta:
        model = Snapshot
        fields = [
            "full_name", "requested_route", "amount",
            "request_time", "round_trip", "stop_on_route", "description",
        ]
        widgets = {
            "full_name": forms.TextInput(attrs={
                "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 outline-none transition",
                "placeholder": "نام و نام خانوادگی",
            }),
            "requested_route": forms.TextInput(attrs={
                "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 outline-none transition",
                "placeholder": "مسیر درخواستی",
            }),
            "amount": forms.NumberInput(attrs={
                "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 outline-none transition",
                "placeholder": "مبلغ (ریال)",
            }),
            "request_time": forms.TimeInput(attrs={
                "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 outline-none transition text-center",
                "type": "time",
            }),
            "round_trip": forms.Select(attrs={
                "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 outline-none transition",
            }),
            "stop_on_route": forms.TextInput(attrs={
                "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 outline-none transition",
                "placeholder": "توقف در مسیر (اختیاری)",
            }),
            "description": forms.Textarea(attrs={
                "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 outline-none transition",
                "rows": 3,
                "placeholder": "توضیحات (اختیاری)",
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk and self.instance.report_date_jalali:
            self.fields["report_date_jalali"].initial = self.instance.report_date_jalali

    def clean_report_date_jalali(self):
        val = self.cleaned_data.get("report_date_jalali")
        g = jalali_to_gregorian(val)
        if not g:
            raise forms.ValidationError(_("تاریخ نامعتبر است. فرمت: YYYY/MM/DD"))
        return val

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance.report_date = jalali_to_gregorian(self.cleaned_data["report_date_jalali"])
        instance.report_date_jalali = self.cleaned_data["report_date_jalali"]
        if commit:
            instance.save()
        return instance


class ShiftHandoverForm(forms.ModelForm):
    """فرم ایجاد/ویرایش تردد پرسنل حراست در تحویل شیفت"""

    report_date_jalali = forms.CharField(
        label=_("تاریخ"),
        max_length=10,
        widget=forms.TextInput(attrs={
            "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 outline-none transition text-center",
            "placeholder": "1405/09/10",
            "autocomplete": "off",
            "data-jdp": "",
        }),
    )

    class Meta:
        model = ShiftHandover
        fields = ["shift_assignment", "exit_note", "entry_note"]
        widgets = {
            "shift_assignment": forms.Select(attrs={
                "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 outline-none transition",
            }),
            "exit_note": forms.Textarea(attrs={
                "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 outline-none transition",
                "rows": 2,
                "placeholder": "توضیح کلی خروج (اختیاری)",
            }),
            "entry_note": forms.Textarea(attrs={
                "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 outline-none transition",
                "rows": 2,
                "placeholder": "توضیح کلی ورود (اختیاری)",
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["shift_assignment"].queryset = ShiftAssignment.objects.select_related("group").order_by("-date")
        
        if self.instance and self.instance.pk and self.instance.report_date_jalali:
            self.fields["report_date_jalali"].initial = self.instance.report_date_jalali

    def clean_report_date_jalali(self):
        val = self.cleaned_data.get("report_date_jalali")
        g = jalali_to_gregorian(val)
        if not g:
            raise forms.ValidationError(_("تاریخ نامعتبر است."))
        return val

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance.report_date = jalali_to_gregorian(self.cleaned_data["report_date_jalali"])
        instance.report_date_jalali = self.cleaned_data["report_date_jalali"]
        if commit:
            instance.save()
        return instance


# === Formsets ===

OutgoingPersonnelFormSet = inlineformset_factory(
    ShiftHandover,
    OutgoingPersonnel,
    fields=["personnel", "exit_time", "is_on_leave", "leave_type", "note"],
    extra=3,
    can_delete=True,
    widgets={
        "personnel": forms.Select(attrs={
            "class": "w-full bg-darkbg border border-darkborder rounded-lg px-3 py-2 text-white text-sm focus:border-brand-500 outline-none",
        }),
        "exit_time": forms.TimeInput(attrs={
            "class": "w-full bg-darkbg border border-darkborder rounded-lg px-3 py-2 text-white text-sm focus:border-brand-500 outline-none text-center",
            "type": "time",
        }),
        "is_on_leave": forms.CheckboxInput(attrs={
            "class": "w-4 h-4 rounded border-darkborder text-brand-500 focus:ring-brand-500",
        }),
        "leave_type": forms.Select(attrs={
            "class": "w-full bg-darkbg border border-darkborder rounded-lg px-3 py-2 text-white text-sm focus:border-brand-500 outline-none",
        }),
        "note": forms.TextInput(attrs={
            "class": "w-full bg-darkbg border border-darkborder rounded-lg px-3 py-2 text-white text-sm focus:border-brand-500 outline-none",
            "placeholder": "توضیح",
        }),
    },
)

IncomingPersonnelFormSet = inlineformset_factory(
    ShiftHandover,
    IncomingPersonnel,
    fields=["personnel", "entry_time", "is_on_leave", "leave_type", "note"],
    extra=3,
    can_delete=True,
    widgets={
        "personnel": forms.Select(attrs={
            "class": "w-full bg-darkbg border border-darkborder rounded-lg px-3 py-2 text-white text-sm focus:border-brand-500 outline-none",
        }),
        "entry_time": forms.TimeInput(attrs={
            "class": "w-full bg-darkbg border border-darkborder rounded-lg px-3 py-2 text-white text-sm focus:border-brand-500 outline-none text-center",
            "type": "time",
        }),
        "is_on_leave": forms.CheckboxInput(attrs={
            "class": "w-4 h-4 rounded border-darkborder text-brand-500 focus:ring-brand-500",
        }),
        "leave_type": forms.Select(attrs={
            "class": "w-full bg-darkbg border border-darkborder rounded-lg px-3 py-2 text-white text-sm focus:border-brand-500 outline-none",
        }),
        "note": forms.TextInput(attrs={
            "class": "w-full bg-darkbg border border-darkborder rounded-lg px-3 py-2 text-white text-sm focus:border-brand-500 outline-none",
            "placeholder": "توضیح",
        }),
    },
)