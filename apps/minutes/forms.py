"""
فرم‌های صورت‌جلسه.
"""

from django import forms
from django.utils.translation import gettext_lazy as _

from .models import MeetingMinutes


class MeetingMinutesForm(forms.ModelForm):
    """فرم ایجاد/ویرایش صورت‌جلسه"""

    class Meta:
        model = MeetingMinutes
        fields = ["title", "meeting_date", "attendees", "content", "file"]
        widgets = {
            "title": forms.TextInput(attrs={
                "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 focus:ring-1 focus:ring-brand-500 outline-none transition",
                "placeholder": "عنوان جلسه",
            }),
            "meeting_date": forms.DateInput(attrs={
                "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 focus:ring-1 focus:ring-brand-500 outline-none transition",
                "type": "date",
            }),
            "attendees": forms.Textarea(attrs={
                "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 focus:ring-1 focus:ring-brand-500 outline-none transition",
                "rows": 3,
                "placeholder": "اسامی حاضران را با کاما یا خط جدید جدا کنید",
            }),
            "content": forms.Textarea(attrs={
                "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 focus:ring-1 focus:ring-brand-500 outline-none transition",
                "rows": 8,
                "placeholder": "متن صورت‌جلسه (اختیاری)",
            }),
            "file": forms.FileInput(attrs={
                "class": "w-full bg-darkbg border border-darkborder rounded-lg px-4 py-2 text-white focus:border-brand-500 focus:ring-1 focus:ring-brand-500 outline-none transition file:mr-4 file:py-1 file:px-3 file:rounded file:border-0 file:bg-brand-600 file:text-white file:cursor-pointer",
                "accept": ".pdf,.doc,.docx,.jpg,.jpeg,.png",
            }),
        }

    def clean_file(self):
        """اعتبارسنجی حجم فایل (حداکثر ۱۰ مگابایت)"""
        file = self.cleaned_data.get("file")
        if file and file.size > 10 * 1024 * 1024:
            raise forms.ValidationError(_("حجم فایل نباید بیشتر از ۱۰ مگابایت باشد."))
        return file