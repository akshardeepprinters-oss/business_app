# business_app/business_app/core/settings.py
from pathlib import Path
import os
import environ

# Initialize django-environ
env = environ.Env(
    # set casting, default value
    DEBUG=(bool, False)
)

# Set the project's base directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Take environment variables from .env file during local development
environ.Env.read_env(os.path.join(BASE_DIR, '.env'))

# --- SECURITY ---
# Use environment variable or fallback to a secure default
SECRET_KEY = env('SECRET_KEY')

# DEBUG is True by default for development, set to False in production
DEBUG = env.bool('DEBUG', default=False)

# Security settings - applied for all environments
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True

# Production security settings
if not DEBUG:
    SECURE_HSTS_SECONDS = 31536000  # 1 year
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
else:
    # Development security settings - more lenient for local development
    # These are overridden in production
    SECURE_HSTS_SECONDS = 0  # Disabled in development
    SECURE_SSL_REDIRECT = False  # No SSL redirect in development
    SESSION_COOKIE_SECURE = False
    CSRF_COOKIE_SECURE = False

# --- HOSTS ---
# Get the Render external hostname from the RENDER_EXTERNAL_HOSTNAME env var
# If you are not using Render, you may need to adjust this
RENDER_EXTERNAL_HOSTNAME = env('RENDER_EXTERNAL_HOSTNAME', default='')
if RENDER_EXTERNAL_HOSTNAME:
    ALLOWED_HOSTS = [RENDER_EXTERNAL_HOSTNAME]
else:
    ALLOWED_HOSTS = env.list('ALLOWED_HOSTS', default=['127.0.0.1', 'localhost'])


SITE_ID = 1

# --- APPS ---
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "whitenoise.runserver_nostatic", # Add WhiteNoise
    "django.contrib.staticfiles",
    "django.contrib.sites",
    "accounts",
    "jobs",
    "payments",
    "management",
    "core",
    # "gemini_ai",  # Temporarily disabled
    # "reports" was removed — empty stub with no implementation. Re-enable if a real
    #   reports app is added back.
    "widget_tweaks",
    "django_celery_beat",
    "encrypted_model_fields",
    # health-check endpoints (Redis, DB, cache)
    "health_check",
    "health_check.db",
    "health_check.cache",
    "health_check.contrib.redis",
    "health_check.contrib.celery",
]

# --- MIDDLEWARE ---
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware", # Add WhiteNoise middleware
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]


# --- URL / WSGI ---
ROOT_URLCONF = "core.urls"
WSGI_APPLICATION = "core.wsgi.application"

# --- DATABASE ---
# Use environment variable or fallback to SQLite for development
DATABASES = {
    'default': env.db(default='sqlite:///db.sqlite3'),
}


# --- PASSWORDS ---
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# --- AUTH ---
AUTH_USER_MODEL = "accounts.User"
AUTHENTICATION_BACKENDS = [
    'accounts.backends.EmailBackend',  # Custom email backend
    'django.contrib.auth.backends.ModelBackend',  # Default backend as fallback
]
LOGIN_URL = "/accounts/login/"
LOGIN_REDIRECT_URL = '/accounts/dashboard-home/'
LOGOUT_REDIRECT_URL = "/accounts/login/"

CSRF_FAILURE_VIEW = 'accounts.views.csrf_failure'

# --- SESSION ---
# Session settings
SESSION_COOKIE_AGE = 1209600  # 2 weeks in seconds (default)
SESSION_EXPIRE_AT_BROWSER_CLOSE = True  # Session expires when browser closes
SESSION_SAVE_EVERY_REQUEST = True  # Save session on every request

# --- I18N ---
LANGUAGE_CODE = "en"
TIME_ZONE = "Asia/Kolkata"
USE_I18N = True
USE_TZ = True

LANGUAGES = [
    ("en", "English"),
    ("mr", "Marathi"),
]

LOCALE_PATHS = [
    BASE_DIR / "locale",
]

# --- STATIC / MEDIA ---
STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

# Enable WhiteNoise to serve static files in production
STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

# --- TEMPLATES ---
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [
            BASE_DIR / "templates",
        ],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

# --- EMAIL ---
# Use environment variables for email configuration
EMAIL_BACKEND = env('EMAIL_BACKEND', default='django.core.mail.backends.console.EmailBackend')
EMAIL_HOST = env('EMAIL_HOST', default='')
EMAIL_PORT = env('EMAIL_PORT', default=587)
EMAIL_USE_TLS = env.bool('EMAIL_USE_TLS', default=True)
EMAIL_HOST_USER = env('EMAIL_HOST_USER', default='')
EMAIL_HOST_PASSWORD = env('EMAIL_HOST_PASSWORD', default='')

# --- DEFAULT PK ---
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# --- LOGGING ---
# Set LOG_LEVEL=DEBUG in .env for local development; defaults to WARNING in
# production so debug.log doesn't fill up with noise.
LOG_LEVEL = env('LOG_LEVEL', default='WARNING')

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'file': {
            'level': LOG_LEVEL,
            'class': 'logging.FileHandler',
            'filename': BASE_DIR / 'debug.log',
        },
        'console': {
            'level': LOG_LEVEL,
            'class': 'logging.StreamHandler',
        },
    },
    'root': {
        'handlers': ['file', 'console'],
        'level': LOG_LEVEL,
    },
    'loggers': {
        'django': {
            'handlers': ['file', 'console'],
            'level': LOG_LEVEL,
            'propagate': False,
        },
    },
}

# --- BACKUPS ---
# On-disk location for dump files. Override via the BACKUP_DIR env var when
# deploying to a host whose backup directory is fixed (e.g. PythonAnywhere).
BACKUP_DIR = env('BACKUP_DIR', default=str(BASE_DIR / 'backups'))

# Files older than this are pruned by the retention sweep (Celery task,
# `manage.py cleanup_old_backups`, or the admin UI). Set to 0 to disable.
BACKUP_RETENTION_DAYS = env.int('BACKUP_RETENTION_DAYS', default=30)

# Email-the-backup feature. When enabled, every successful backup is mailed
# to BACKUP_EMAIL_RECIPIENTS as a gzipped attachment. Defaults off so the
# scheduled task doesn't spam an unconfigured SMTP server.
BACKUP_EMAIL_ENABLED = env.bool('BACKUP_EMAIL_ENABLED', default=False)
BACKUP_EMAIL_RECIPIENTS = env('BACKUP_EMAIL_RECIPIENTS', default='')

# Celery-beat hour/minute for the nightly backup. Default 03:15 local time
# (TIME_ZONE=Asia/Kolkata above).
BACKUP_SCHEDULE_HOUR = env.int('BACKUP_SCHEDULE_HOUR', default=3)
BACKUP_SCHEDULE_MINUTE = env.int('BACKUP_SCHEDULE_MINUTE', default=15)

# --- CELERY ---
# Celery Configuration Options
# Default to a localhost Redis with a short connection timeout so failures
# surface fast instead of silently hanging tasks.
CELERY_BROKER_URL = env('REDIS_URL', default='redis://localhost:6379/0')
CELERY_RESULT_BACKEND = env('REDIS_URL', default='redis://localhost:6379/0')
CELERY_BROKER_CONNECTION_TIMEOUT = env.int('CELERY_BROKER_CONNECTION_TIMEOUT', default=5)
CELERY_BROKER_CONNECTION_RETRY_ON_STARTUP = True
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TIMEZONE = 'Asia/Kolkata'

# Celery Beat Scheduler
CELERY_BEAT_SCHEDULER = 'django_celery_beat.schedulers:DatabaseScheduler'

# Nightly backup. The DatabaseScheduler picks up changes to PeriodicTask
# rows in the admin, but registering the schedule here means a fresh
# install gets a working backup out of the box.
from celery.schedules import crontab  # noqa: E402

CELERY_BEAT_SCHEDULE = {
    'core.run_scheduled_backup': {
        'task': 'core.run_scheduled_backup',
        'schedule': crontab(
            hour=BACKUP_SCHEDULE_HOUR,
            minute=BACKUP_SCHEDULE_MINUTE,
        ),
    },
}

# --- HEALTH CHECK ---
# Used by django-health-check's redis backend; falls back to CELERY_BROKER_URL.
REDIS_URL = env('REDIS_URL', default='redis://localhost:6379/0')

# --- ENCRYPTION ---
FIELD_ENCRYPTION_KEY = env('FIELD_ENCRYPTION_KEY', default='')