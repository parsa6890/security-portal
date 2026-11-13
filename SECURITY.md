\# Security Policy — Security Portal



سامانه‌ی مدیریت وظایف، شیفت‌بندی و درخواست‌های پرسنل واحد حراست.



این سند، رویکرد امنیتی پروژه، کنترل‌های پیاده‌شده و توصیه‌های عملیاتی را شرح می‌دهد.



\---



\## ۱. اصول کلی



\- \*\*Least Privilege:\*\* هر کاربر فقط به داده‌های مرتبط با نقش خود دسترسی دارد.

\- \*\*Defense in Depth:\*\* لایه‌های متعدد امنیتی (احراز هویت، مجوزدهی، CSRF، XSS، ...).

\- \*\*Secure by Default:\*\* تنظیمات پیش‌فرض امن (DEBUG=False در پروداکشن، HTTPS اجباری).

\- \*\*Auditability:\*\* ثبت فعالیت‌های مهم در `ActivityLog`.

\- \*\*No Secrets in Code:\*\* همه‌ی secretها از `.env` خونده می‌شن.



\---



\## ۲. احراز هویت (Authentication)



| کنترل | پیاده‌سازی |

|---|---|

| مدل کاربر سفارشی | `apps.accounts.User` با فیلد `role` |

| رمز عبور قوی | `AUTH\_PASSWORD\_VALIDATORS` — حداقل ۱۲ کاراکتر، ترکیب حروف/عدد/نماد |

| هش رمز | `PBKDF2` (پیش‌فرض Django، ۶۰۰هزار iteration) |

| قفل حساب | `django-axes` — ۵ تلاش ناموفق → ۱ ساعت قفل |

| نشست امن | `SESSION\_COOKIE\_SECURE`, `HTTPONLY`, `SAMESITE=Strict` |

| انقضای نشست | `SESSION\_EXPIRE\_AT\_BROWSER\_CLOSE=True` |



\---



\## ۳. مجوزدهی (Authorization)



| نقش | دسترسی |

|---|---|

| \*\*مدیر حراست\*\* (`manager`) | همه‌چیز |

| \*\*سرپرست\*\* (`supervisor`) | مدیریت وظایف، شیفت‌ها، درخواست‌ها؛ نه وظایف مدیر |

| \*\*پرسنل حراست\*\* (`guard`) | فقط داده‌های خودش (وظایف، درخواست‌ها، شیفت) |



\*\*پیاده‌سازی:\*\*

\- دکوراتور `@role\_required(\*roles)` برای ویوهای تابعی

\- میکسین `RoleRequiredMixin` برای CBV

\- فیلتر `filter(user=request.user)` توی querysetها

\- چک دسترسی توی `get\_object\_or\_404` یا `PermissionDenied`



\---



\## ۴. محافظت در برابر حملات رایج (OWASP Top 10)



\### A01: Broken Access Control

\- ✅ کنترل دسترسی در سطح ویو + queryset

\- ✅ `403 Forbidden` برای دسترسی غیرمجاز

\- ✅ جداسازی `/tasks/` (مدیر) از `/tasks/my/` (پرسنل)



\### A02: Cryptographic Failures

\- ✅ HTTPS اجباری در پروداکشن (`SECURE\_SSL\_REDIRECT`)

\- ✅ HSTS (`SECURE\_HSTS\_SECONDS=31536000`)

\- ✅ `SECRET\_KEY` از `.env` (نه در کد)

\- ✅ رمزها با PBKDF2 هش می‌شن



\### A03: Injection

\- ✅ Django ORM (بدون raw SQL)

\- ✅ قالب‌های Django (escape خودکار HTML)

\- ✅ `{% csrf\_token %}` در همه‌ی فرم‌ها



\### A04: Insecure Design

\- ✅ جداسازی نقش‌ها از ابتدا

\- ✅ Soft delete برای حسابرسی

\- ✅ ActivityLog برای ردیابی



\### A05: Security Misconfiguration

\- ✅ `DEBUG=False` در پروداکشن

\- ✅ `ALLOWED\_HOSTS` از `.env`

\- ✅ `SECURE\_CONTENT\_TYPE\_NOSNIFF=True`

\- ✅ `X\_FRAME\_OPTIONS=DENY`



\### A06: Vulnerable Components

\- ✅ `pip-audit` دوره‌ای

\- ✅ `Django>=5.2.8` (پشتیبانی از Python 3.14)

\- ✅ همه‌ی پکیج‌ها با version pinning



\### A07: Identification \& Authentication Failures

\- ✅ `django-axes` (قفل حساب)

\- ✅ رمز قوی (۱۲ کاراکتر)

\- ✅ نشست امن



\### A08: Software \& Data Integrity

\- ✅ Git برای version control

\- ✅ commit‌های signed (اختیاری)

\- ✅ `.env` در `.gitignore`



\### A09: Security Logging \& Monitoring

\- ✅ `ActivityLog` برای رویدادهای مهم

\- ✅ `LOGGING` به فایل در پروداکشن

\- ✅ لاگ ورود/خروج/خطا



\### A10: Server-Side Request Forgery (SSRF)

\- ✅ هیچ URL خارجی از ورودی کاربر fetch نمی‌شه

\- ✅ آپلود فایل با extension validator



\---



\## ۵. امنیت فایل‌ها



| کنترل | پیاده‌سازی |

|---|---|

| اعتبارسنجی فرمت | `FileExtensionValidator` (PDF, DOC, DOCX, JPG, PNG) |

| محدودیت حجم | صورت‌جلسه: ۱۰MB / درخواست: ۵MB |

| ذخیره‌سازی | `MEDIA\_ROOT` (خارج از `STATIC\_ROOT`) |

| دانلود امن | ویو `FileResponse` با چک دسترسی |



\---



\## ۶. تنظیمات امنیتی پروداکشن (`prod.py`)



```python

SECURE\_SSL\_REDIRECT = True

SECURE\_HSTS\_SECONDS = 31536000

SECURE\_HSTS\_INCLUDE\_SUBDOMAINS = True

SECURE\_HSTS\_PRELOAD = True

SECURE\_CONTENT\_TYPE\_NOSNIFF = True

SECURE\_REFERRER\_POLICY = "same-origin"

X\_FRAME\_OPTIONS = "DENY"

SESSION\_COOKIE\_SECURE = True

SESSION\_COOKIE\_HTTPONLY = True

SESSION\_COOKIE\_SAMESITE = "Strict"

CSRF\_COOKIE\_SECURE = True

CSRF\_COOKIE\_HTTPONLY = True

CSRF\_COOKIE\_SAMESITE = "Strict"

SECURE\_PROXY\_SSL\_HEADER = ("HTTP\_X\_FORWARDED\_PROTO", "https")

