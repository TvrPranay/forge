from pathlib import Path

from config.env import env, env_bool, env_list

BASE_DIR = Path(__file__).resolve().parents[2]

DEBUG = False
SECRET_KEY = env("DJANGO_SECRET_KEY")
ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1")

DOMAIN_APPS = [
    "authentication", "administrators", "participants", "teams", "registrations", "payments",
    "submissions", "evaluation", "judges", "announcements", "notifications", "schedules",
    "sponsors", "enquiries", "gallery", "content", "support", "audit",
]

INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "corsheaders",
    "rest_framework",
    "api",
    *[f"apps.{name}" for name in DOMAIN_APPS],
]

MIDDLEWARE = [
    "middleware.request_id.RequestIdMiddleware",
    "middleware.request_log.RequestLogMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "middleware.session_policy.SessionPolicyMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
INSTALLED_APPS.insert(2, "django.contrib.sessions")

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"
TEMPLATES = []

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": env("POSTGRES_DB", "forge"),
        "USER": env("POSTGRES_USER", "forge"),
        "PASSWORD": env("POSTGRES_PASSWORD"),
        "HOST": env("POSTGRES_HOST", "localhost"),
        "PORT": env("POSTGRES_PORT", "5432"),
        "CONN_MAX_AGE": 60,
        "CONN_HEALTH_CHECKS": True,
        "OPTIONS": {"connect_timeout": 5},
    }
}

# Must be set before the first migration; changing it later means rebuilding the database.
AUTH_USER_MODEL = "authentication.User"
PASSWORD_HASHERS = ["django.contrib.auth.hashers.PBKDF2PasswordHasher"]
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": f"django.contrib.auth.password_validation.{n}"}
    for n in ("UserAttributeSimilarityValidator", "MinimumLengthValidator", "CommonPasswordValidator", "NumericPasswordValidator")
]

LANGUAGE_CODE = "en-in"
TIME_ZONE = "Asia/Kolkata"  # storage is UTC because USE_TZ is on
USE_I18N = False
USE_TZ = True
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

REDIS_URL = env("REDIS_URL", "redis://localhost:6379/0")
CACHES = {"default": {"BACKEND": "django.core.cache.backends.redis.RedisCache", "LOCATION": REDIS_URL}}

CELERY_BROKER_URL = env("CELERY_BROKER_URL", "redis://localhost:6379/1")
CELERY_RESULT_BACKEND = env("CELERY_RESULT_BACKEND", "redis://localhost:6379/2")
CELERY_TASK_SERIALIZER = "json"
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_ACKS_LATE = True
CELERY_TASK_TIME_LIMIT = 300
CELERY_TASK_SOFT_TIME_LIMIT = 270
CELERY_BROKER_CONNECTION_RETRY_ON_STARTUP = True
CELERY_WORKER_PREFETCH_MULTIPLIER = 1  # take one task at a time, so urgent email is not stuck behind a reserved batch
CELERY_BEAT_SCHEDULE = {
    "notifications": {"task": "notifications.dispatch", "schedule": 120.0},
    "email-sweep": {"task": "notifications.sweep", "schedule": 60.0},
    "stale-ai-jobs": {"task": "evaluation.expire_stale", "schedule": 300.0},
}

# Proxies we are behind. Anything further left in X-Forwarded-For was written by the client and is ignored.
TRUSTED_PROXY_COUNT = int(env("TRUSTED_PROXY_COUNT", "0"))

REST_FRAMEWORK = {
    "NUM_PROXIES": TRUSTED_PROXY_COUNT,
    "DEFAULT_RENDERER_CLASSES": ["api.renderers.EnvelopeRenderer"],
    "DEFAULT_PARSER_CLASSES": ["rest_framework.parsers.JSONParser"],
    # Deny by default: each public view must opt out explicitly.
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_AUTHENTICATION_CLASSES": ["rest_framework.authentication.SessionAuthentication"],
    "DEFAULT_VERSIONING_CLASS": "rest_framework.versioning.NamespaceVersioning",
    "ALLOWED_VERSIONS": ["v1"],
    "EXCEPTION_HANDLER": "api.exceptions.exception_handler",
    "DEFAULT_THROTTLE_CLASSES": ["rest_framework.throttling.AnonRateThrottle"],
    # Per address. A whole college or venue can share one, so these are generous; accounts have their own lockout.
    "DEFAULT_THROTTLE_RATES": {"anon": "600/min", "auth": "120/min", "enquiry": "10/hour", "checkout": "20/min", "upload": "60/hour"},
}

CORS_ALLOWED_ORIGINS = env_list("CORS_ALLOWED_ORIGINS", "http://localhost:3000")
CORS_ALLOW_CREDENTIALS = True
CORS_ALLOW_HEADERS = ["accept", "authorization", "content-type", "idempotency-key", "x-csrftoken", "x-request-id"]

SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_AGE = 7 * 24 * 3600
CSRF_COOKIE_SAMESITE = "Lax"
PARTICIPANT_SESSION_LIMITS = (24 * 3600, 7 * 24 * 3600)  # idle, absolute (seconds)
STAFF_SESSION_LIMITS = (30 * 60, 8 * 3600)
STAFF_EMAIL_OTP_TTL = int(env("STAFF_EMAIL_OTP_TTL", "300"))
STAFF_EMAIL_OTP_COOLDOWN = int(env("STAFF_EMAIL_OTP_COOLDOWN", "60"))
STAFF_EMAIL_OTP_ATTEMPTS = 5
STAFF_EMAIL_OTP_MAX_SENDS = 5
PASSWORD_RESET_TIMEOUT = 3600
FRONTEND_URL = env("FRONTEND_URL", "http://localhost:3000").rstrip("/")
CSRF_TRUSTED_ORIGINS = [*CORS_ALLOWED_ORIGINS, *env_list("CSRF_TRUSTED_ORIGINS", "")]

EMAIL_BACKEND = env("EMAIL_BACKEND", "django.core.mail.backends.smtp.EmailBackend")
EMAIL_HOST = env("EMAIL_HOST", "")
EMAIL_PORT = int(env("EMAIL_PORT", "587"))
EMAIL_HOST_USER = env("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = env_bool("EMAIL_USE_TLS", True)
EMAIL_TIMEOUT = 10
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", "no-reply@localhost")

RAZORPAY_KEY_ID = env("RAZORPAY_KEY_ID", "")
RAZORPAY_KEY_SECRET = env("RAZORPAY_KEY_SECRET", "")
RAZORPAY_WEBHOOK_SECRET = env("RAZORPAY_WEBHOOK_SECRET", "")

# Uploaded project files live outside any web root and are served only through permission checks.
PRIVATE_STORAGE_ROOT = env("PRIVATE_STORAGE_ROOT", str(BASE_DIR / "var" / "private"))
PUBLIC_MEDIA_ROOT = env("PUBLIC_MEDIA_ROOT", str(BASE_DIR / "var" / "public"))
BACKEND_INTERNAL_URL = env("BACKEND_INTERNAL_URL", "http://localhost:8000").rstrip("/")

AI_AGENT_URL = env("AI_AGENT_URL", "http://localhost:8100")
AI_AGENT_SERVICE_TOKEN = env("AI_AGENT_SERVICE_TOKEN", "")

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "filters": {"request_id": {"()": "middleware.request_id.RequestIdFilter"}},
    "formatters": {"line": {"format": "%(asctime)s %(levelname)s %(name)s request_id=%(request_id)s %(message)s"}},
    "handlers": {"console": {"class": "logging.StreamHandler", "formatter": "line", "filters": ["request_id"]}},
    "root": {"handlers": ["console"], "level": env("LOG_LEVEL", "INFO")},
}
