"""
فرم‌های شیفت‌بندی.
"""

from django import forms
from django.utils.translation import gettext_lazy as _

from apps.accounts.models import User
from .models import ShiftPeriod, Leave, Substitute
from .utils import jalali_to_gregorian, to_jalali_str


class ShiftPeriodForm(forms.ModelForm):
    """فرم ایجاد دوره‌ی جدید"""

    start_date_jalali = forms.CharField(
        label=_("تاریخ شروع (شمسی)"),
        max_length=10,
        widget=forms.TextInput(attrs={
            "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 focus:ring-1 focus:ring-brand-500 outline-none transition text-center",
            "placeholder": "1405/08/21",
            "dir": "ltr",
            "autocomplete": "off",
            "data-jdp": "",
        }),
    )
    end_date_jalali = forms.CharField(
        label=_("تاریخ پایان (شمسی)"),
        max_length=10,
        widget=forms.TextInput(attrs={
            "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 focus:ring-1 focus:ring-brand-500 outline-none transition text-center",
            "placeholder": "1405/09/20",
            "dir": "ltr",
            "autocomplete": "off",
            "data-jdp": "",
        }),
    )

    class Meta:
        model = ShiftPeriod
        fields = ["start_date_jalali", "end_date_jalali"]

    def clean_start_date_jalali(self):
        val = self.cleaned_data.get("start_date_jalali")
        g = jalali_to_gregorian(val)
        if not g:
            raise forms.ValidationError(_("تاریخ شروع نامعتبر است. فرمت: YYYY/MM/DD"))
        return val

    def clean_end_date_jalali(self):
        val = self.cleaned_data.get("end_date_jalali")
        g = jalali_to_gregorian(val)
        if not g:
            raise forms.ValidationError(_("تاریخ پایان نامعتبر است. فرمت: YYYY/MM/DD"))
        return val

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance.start_date = jalali_to_gregorian(self.cleaned_data["start_date_jalali"])
        instance.end_date = jalali_to_gregorian(self.cleaned_data["end_date_jalali"])
        instance.start_date_jalali = self.cleaned_data["start_date_jalali"]
        instance.end_date_jalali = self.cleaned_data["end_date_jalali"]
        if commit:
            instance.save()
        return instance


class LeaveForm(forms.ModelForm):
    """فرم ثبت مرخصی"""

    date_jalali = forms.CharField(
        label=_("تاریخ مرخصی (شمسی)"),
        max_length=10,
        widget=forms.TextInput(attrs={
            "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 outline-none transition text-center",
            "placeholder": "1405/08/20",
            "dir": "ltr",
            "autocomplete": "off",
            "data-jdp": "",
        }),
    )

    class Meta:
        model = Leave
        fields = ["personnel", "leave_type", "reason"]
        widgets = {
            "personnel": forms.Select(attrs={
                "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 outline-none transition",
            }),
            "leave_type": forms.Select(attrs={
                "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 outline-none transition",
            }),
            "reason": forms.Textarea(attrs={
                "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 outline-none transition",
                "rows": 3,
                "placeholder": "دلیل مرخصی (اختیاری)",
            }),
        }

    def __init__(self, *args, **kwargs):
        self.period = kwargs.pop("period", None)
        super().__init__(*args, **kwargs)
        
        # فقط پرسنل فعال
        self.fields["personnel"].queryset = User.objects.filter(
            is_active=True,
            role__in=["guard", "supervisor"],
        ).order_by("first_name", "last_name")

    def clean_date_jalali(self):
        val = self.cleaned_data.get("date_jalali")
        g = jalali_to_gregorian(val)
        if not g:
            raise forms.ValidationError(_("تاریخ نامعتبر است."))
        if self.period and not (self.period.start_date <= g <= self.period.end_date):
            raise forms.ValidationError(_("تاریخ باید داخل بازه‌ی دوره باشد."))
        return val

    def clean(self):
        cleaned = super().clean()
        personnel = cleaned.get("personnel")
        date_j = cleaned.get("date_jalali")

        if personnel and date_j:
            g = jalali_to_gregorian(date_j)
            if g and self.period:
                # چک تکراری بودن
                exists = Leave.objects.filter(
                    period=self.period,
                    personnel=personnel,
                    date=g,
                ).exists()
                if exists:
                    raise forms.ValidationError(
                        _("برای این نفر در این تاریخ قبلاً مرخصی ثبت شده است.")
                    )

        return cleaned

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance.date = jalali_to_gregorian(self.cleaned_data["date_jalali"])
        instance.date_jalali = self.cleaned_data["date_jalali"]
        if self.period:
            instance.period = self.period
        if commit:
            instance.save()
        return instance


class SubstituteForm(forms.ModelForm):
    """فرم ثبت جایگزین (اختیاری)"""

    class Meta:
        model = Substitute
        fields = ["substitute_person", "shift_part"]
        widgets = {
            "substitute_person": forms.Select(attrs={
                "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 outline-none transition",
            }),
            "shift_part": forms.Select(attrs={
                "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 outline-none transition",
            }),
        }

    def __init__(self, *args, **kwargs):
        self.leave = kwargs.pop("leave", None)
        super().__init__(*args, **kwargs)

        # جایگزین اختیاریه
        self.fields["substitute_person"].required = False
        self.fields["shift_part"].required = False

        if self.leave:
            exclude_group = self.leave.period.groups.filter(
                members=self.leave.personnel
            ).first()
            excluded_ids = []
            if exclude_group:
                excluded_ids = list(exclude_group.members.values_list("id", flat=True))

            self.fields["substitute_person"].queryset = User.objects.filter(
                is_active=True,
                role__in=["guard", "supervisor"],
            ).exclude(id__in=excluded_ids).order_by("first_name", "last_name")

    def clean(self):
        cleaned = super().clean()
        person = cleaned.get("substitute_person")
        part = cleaned.get("shift_part")

        # اگه یکی انتخاب شد، هر دو باید انتخاب بشن
        if person and not part:
            self.add_error("shift_part", "لطفاً بخش شیفت را انتخاب کنید.")
        if part and not person:
            self.add_error("substitute_person", "لطفاً نفر جایگزین را انتخاب کنید.")

        return cleaned