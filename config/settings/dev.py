"""
تنظیمات محیط توسعه.
"""

from .base import *  # noqa

DEBUG = True

ALLOWED_HOSTS = ["localhost", "127.0.0.1", "0.0.0.0"]

# برای راحتی توسعه، الزامات امنیتی HTTPS غیرفعال
SECURE_SSL_REDIRECT = False
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False

# ایمیل به کنسول (برای تست)
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

# لاگ ساده در توسعه
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {
        "console": {"class": "logging.StreamHandler"},
    },
    "root": {
        "handlers": ["console"],
        "level": "INFO",
    },
}