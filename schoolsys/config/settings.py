import os
from urllib.parse import unquote, urlparse
from pathlib import Path
from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent
DEBUG = os.getenv("DEBUG", "0") == "1"
ADMIN_PATH = os.getenv("ADMIN_PATH", "").strip().strip("/")
if not ADMIN_PATH:
    if DEBUG:
        ADMIN_PATH = "admin"
    else:
        raise ImproperlyConfigured("ADMIN_PATH must be set when DEBUG is False.")
ADMIN_PATH += "/"
SECRET_KEY = os.getenv("SECRET_KEY") or ("dev-only-key" if DEBUG else None)
ALLOWED_HOSTS = [host.strip() for host in os.getenv("ALLOWED_HOSTS", "").split(",") if host.strip()]
# Vercel service bindings route server-side API calls through a per-deployment
# hostname under this suffix. Django accepts leading-dot suffix entries.
if not DEBUG:
    ALLOWED_HOSTS.append(".services.vercel-infra.com")

CSRF_TRUSTED_ORIGINS = [
    origin.strip()
    for origin in os.getenv("CSRF_TRUSTED_ORIGINS", "").split(",")
    if origin.strip()
]
if DEBUG:
    CSRF_TRUSTED_ORIGINS.extend(["http://localhost:3000", "http://127.0.0.1:3000"])
CSRF_COOKIE_HTTPONLY = True
CSRF_COOKIE_SECURE = True
CSRF_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SECURE = True
SESSION_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_AGE = 8 * 60 * 60
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
INSTALLED_APPS = [
    "django.contrib.auth", "django.contrib.contenttypes", "django.contrib.sessions",
    "django.contrib.messages", "django.contrib.admin", "django.contrib.staticfiles",
    "rest_framework", "rest_framework.authtoken", "school.apps.SchoolConfig",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "school.login_protection.FailedLoginThrottleMiddleware",
]
ROOT_URLCONF = "config.urls"
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates", "APP_DIRS": True,
    "OPTIONS": {"context_processors": [
        "django.template.context_processors.request",
        "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
    ]},
}]
if "DATABASE_URL" not in os.environ:
    raise ImproperlyConfigured("DATABASE_URL is not set.")

DATABASE_URL = os.environ["DATABASE_URL"].strip().strip("\"'").strip()
if not DATABASE_URL:
    raise ImproperlyConfigured("DATABASE_URL is set but empty or contains only spaces.")

if not DATABASE_URL.startswith(("postgresql://", "postgres://")):
    raise ImproperlyConfigured(
        "DATABASE_URL must start with 'postgresql://' or 'postgres://'; "
        f"its first 10 characters are {DATABASE_URL[:10]!r}."
    )

parsed_database_url = urlparse(DATABASE_URL)
database_host = parsed_database_url.hostname or ""
if not database_host:
    raise ImproperlyConfigured("DATABASE_URL has no host name after the '@'.")

database_name = unquote(parsed_database_url.path.lstrip("/"))
if not database_name:
    raise ImproperlyConfigured("DATABASE_URL has no database name after the host.")

database_options = {}
if database_host not in {"localhost", "127.0.0.1"}:
    database_options["sslmode"] = "require"
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": database_name,
        "USER": unquote(parsed_database_url.username or ""),
        "PASSWORD": unquote(parsed_database_url.password or ""),
        "HOST": database_host,
        "PORT": parsed_database_url.port or 5432,
        "CONN_MAX_AGE": 60,
        "OPTIONS": database_options,
    }
}
AUTH_USER_MODEL = "school.User"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
STATIC_URL = "static/"
USE_TZ = True
TIME_ZONE = "Africa/Nairobi"
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.TokenAuthentication",
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": ["school.permissions.IsSchoolAccount"],
    "DEFAULT_THROTTLE_RATES": {"login": "10/min"},
}

MPESA_BASE_URL = os.getenv("MPESA_BASE_URL", "https://sandbox.safaricom.co.ke")
MPESA_CONSUMER_KEY = os.getenv("MPESA_CONSUMER_KEY", "")
MPESA_CONSUMER_SECRET = os.getenv("MPESA_CONSUMER_SECRET", "")
MPESA_SHORTCODE = os.getenv("MPESA_SHORTCODE", "")
MPESA_PASSKEY = os.getenv("MPESA_PASSKEY", "")
MPESA_CALLBACK_URL = os.getenv("MPESA_CALLBACK_URL", "")  # https://host/api/mpesa/callback/<secret>/
MPESA_CALLBACK_SECRET = os.getenv("MPESA_CALLBACK_SECRET", "")

WSGI_APPLICATION = 'config.wsgi.application'

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "stream": "ext://sys.stdout",
        },
    },
    "root": {"handlers": ["console"], "level": "INFO"},
    "loggers": {
        "django.request": {"handlers": ["console"], "level": "WARNING", "propagate": False},
    },
}
