"""
Django settings for WorkForce 360 — Multi-Sector Office Staff Management SaaS.
"""

from pathlib import Path
import os
from decouple import config, Csv

BASE_DIR = Path(__file__).resolve().parent.parent

# --- Security ---------------------------------------------------------------
SECRET_KEY = config("DJANGO_SECRET_KEY", default="dev-insecure-key-change-in-production-wf360-2026")
DEBUG = config("DJANGO_DEBUG", default=True, cast=bool)
ALLOWED_HOSTS = config("DJANGO_ALLOWED_HOSTS", default="*", cast=Csv())

# --- Applications -----------------------------------------------------------
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.humanize",

    # 3rd party
    "rest_framework",
    "crispy_forms",
    "crispy_bootstrap5",
    "django_htmx",
    "django_celery_beat",

    # WorkForce 360 — infrastructure
    "core",
    "accounts",
    "tenants",
    "workflows",
    "notifications",
    "billing",

    # WorkForce 360 — domain modules
    "organization",
    "employees",
    "recruitment",
    "attendance",
    "leaves",
    "shifts",
    "payroll",
    "tasks",
    "performance",
    "expenses",
    "assets",
    "training",
    "grievances",
    "visitors",
    "documents",
    "compliance",
    "contractors",

    # WorkForce 360 — UI aggregates
    "dashboard",
    "portal",
    # WorkForce 360 — newly added modules
    "communication",
    "ai",
    "reports",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "django_htmx.middleware.HtmxMiddleware",
    # Tenant + audit
    "core.middleware.TenantMiddleware",
    "core.middleware.AuditMiddleware",
]

ROOT_URLCONF = "workforce360.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "core.context_processors.tenant_context",
                "core.context_processors.role_context",
            ],
        },
    },
]

WSGI_APPLICATION = "workforce360.wsgi.application"
ASGI_APPLICATION = "workforce360.asgi.application"

# --- Database ---------------------------------------------------------------
DATABASES = {
    "default": {
        "ENGINE": config("DB_ENGINE", default="django.db.backends.sqlite3"),
        "NAME": config("DB_NAME", default=str(BASE_DIR / "db.sqlite3")),
        "USER": config("DB_USER", default=""),
        "PASSWORD": config("DB_PASSWORD", default=""),
        "HOST": config("DB_HOST", default=""),
        "PORT": config("DB_PORT", default=""),
    }
}

# --- Auth -------------------------------------------------------------------
AUTH_USER_MODEL = "accounts.User"
LOGIN_URL = "/accounts/login/"
LOGIN_REDIRECT_URL = "/dashboard/"
LOGOUT_REDIRECT_URL = "/accounts/login/"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
     "OPTIONS": {"min_length": 8}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# --- Internationalization ---------------------------------------------------
LANGUAGE_CODE = "en-us"
TIME_ZONE = config("TIME_ZONE", default="Asia/Kolkata")
USE_I18N = True
USE_TZ = True

# --- Static / Media ---------------------------------------------------------
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

# --- Defaults ---------------------------------------------------------------
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# --- Crispy -----------------------------------------------------------------
CRISPY_ALLOWED_TEMPLATE_PACKS = "bootstrap5"
CRISPY_TEMPLATE_PACK = "bootstrap5"

# --- REST Framework ---------------------------------------------------------
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 20,
}

# --- Celery -----------------------------------------------------------------
CELERY_BROKER_URL = config("CELERY_BROKER_URL", default="redis://localhost:6379/0")
CELERY_RESULT_BACKEND = config("CELERY_RESULT_BACKEND", default="redis://localhost:6379/0")
CELERY_TIMEZONE = TIME_ZONE
CELERY_BEAT_SCHEDULER = "django_celery_beat.schedulers:DatabaseScheduler"

# --- WorkForce 360 SaaS settings -------------------------------------------
WORKFORCE360 = {
    "SUPPORT_EMAIL": "support@workforce360.example",
    "DEFAULT_CURRENCY": "INR",
    "DEFAULT_COUNTRY": "India",
    "FREE_TRIAL_DAYS": 14,
    "PLANS": {
        "starter":    {"name": "Starter",    "price": 499,  "employee_limit": 10,  "branch_limit": 1},
        "growth":     {"name": "Growth",     "price": 1499, "employee_limit": 30,  "branch_limit": 3},
        "business":   {"name": "Business",   "price": 3499, "employee_limit": 100, "branch_limit": 10},
        "enterprise": {"name": "Enterprise", "price": 0,    "employee_limit": 0,   "branch_limit": 0},
    },
    "INDUSTRIES": [
        ("corporate", "Corporate"),
        ("it", "IT & Software"),
        ("manufacturing", "Manufacturing"),
        ("healthcare", "Healthcare"),
        ("education", "Education"),
        ("retail", "Retail"),
        ("hospitality", "Hospitality"),
        ("construction", "Construction"),
        ("logistics", "Logistics"),
        ("government_contractor", "Government Contractor"),
        ("ca_legal", "CA & Legal Firm"),
        ("ngo", "NGO"),
        ("security", "Security Agency"),
        ("bpo", "BPO & Call Centre"),
        ("multi_branch", "Multi-branch Business"),
    ],
}

# --- Audit / sessions -------------------------------------------------------
SESSION_COOKIE_AGE = 8 * 60 * 60  # 8 hours
SESSION_SAVE_EVERY_REQUEST = True
