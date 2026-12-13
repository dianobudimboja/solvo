"""Configuração do Solvo.

Todos os valores sensíveis vêm do ambiente (ver ``.env.example``).
"""

from datetime import timedelta
from pathlib import Path

import environ

BASE_DIR = Path(__file__).resolve().parent.parent

env = environ.Env(
    DEBUG=(bool, False),
    ALLOWED_HOSTS=(list, ["localhost", "127.0.0.1"]),
    CORS_ALLOWED_ORIGINS=(list, []),
    REDIS_URL=(str, ""),
    SMS_BACKEND=(str, "apps.accounts.sms.ConsoleSMSBackend"),
    PROVIDER_REQUIRE_VERIFICATION=(bool, True),
    CSRF_TRUSTED_ORIGINS=(list, []),
    OTP_FIXED_CODES=(list, []),
    OTP_EMAIL_BACKEND=(str, "apps.accounts.email_otp.ConsoleEmailBackend"),
    BREVO_API_KEY=(str, ""),
    BREVO_SENDER_EMAIL=(str, ""),
    BREVO_SENDER_NAME=(str, "Solvo"),
    KAMBASMS_API_KEY=(str, ""),
    KAMBASMS_SENDER_ID=(str, ""),
    KAMBASMS_BASE_URL=(str, "https://api.kambasms.ao"),
    AWS_STORAGE_BUCKET_NAME=(str, ""),
    AWS_PRIVATE_BUCKET_NAME=(str, ""),
)
# No Docker as variáveis vêm do compose; o .env é só para correr sem Docker.
if (BASE_DIR / ".env").exists():
    environ.Env.read_env(BASE_DIR / ".env")

DEBUG = env("DEBUG")
# Em produção a chave é obrigatória (sem valor por omissão inseguro).
SECRET_KEY = env("SECRET_KEY", default="dev-insecure-change-me" if DEBUG else None)
ALLOWED_HOSTS = env("ALLOWED_HOSTS")

INSTALLED_APPS = [
    "daphne",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.gis",
    "django.contrib.postgres",
    # terceiros
    "rest_framework",
    "rest_framework_simplejwt",
    "django_filters",
    "corsheaders",
    "drf_spectacular",
    "channels",
    # Solvo
    "apps.core",
    "apps.accounts",
    "apps.catalog",
    "apps.providers",
    "apps.marketplace",
    "apps.chat",
    "apps.moderation",
    "apps.notifications",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    # Serve /static/ (admin) em produção sem servidor à parte.
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "apps.core.middleware.ApiJsonErrorsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

DATABASES = {
    "default": env.db("DATABASE_URL", default="postgis://postgres:postgres@localhost:5432/solvo")
}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
AUTH_USER_MODEL = "accounts.User"

LANGUAGE_CODE = "pt-pt"
TIME_ZONE = "Africa/Luanda"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

# --- Ficheiros enviados (fotos, logótipos, portefólio, BI) -------------------
# Desenvolvimento: disco local. Produção: armazenamento S3-compatível
# (Supabase Storage, Cloudflare R2, AWS S3) — o disco do Render gratuito é
# apagado a cada reinício.
#   - "default": bucket PÚBLICO (fotos de perfil, logótipos, portefólio).
#   - "private": bucket PRIVADO (BI e selfie); URLs assinados que expiram.
if env("AWS_STORAGE_BUCKET_NAME"):
    _s3 = {
        "access_key": env("AWS_ACCESS_KEY_ID"),
        "secret_key": env("AWS_SECRET_ACCESS_KEY"),
        "endpoint_url": env("AWS_S3_ENDPOINT_URL"),
        "region_name": env("AWS_S3_REGION_NAME", default="auto"),
        "addressing_style": "path",
        "signature_version": "s3v4",
        "file_overwrite": False,
    }
    STORAGES = {
        "default": {
            "BACKEND": "storages.backends.s3.S3Storage",
            "OPTIONS": {
                **_s3,
                "bucket_name": env("AWS_STORAGE_BUCKET_NAME"),
                "querystring_auth": False,
                # URL público directo (ex.: Supabase .../storage/v1/object/public/<bucket>).
                "custom_domain": env("AWS_S3_PUBLIC_DOMAIN", default=None),
                "url_protocol": "https:",
            },
        },
        "private": {
            "BACKEND": "storages.backends.s3.S3Storage",
            "OPTIONS": {
                **_s3,
                "bucket_name": env("AWS_PRIVATE_BUCKET_NAME") or env("AWS_STORAGE_BUCKET_NAME"),
                "querystring_auth": True,
                "querystring_expire": 600,  # 10 minutos
            },
        },
        "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
    }
else:
    STORAGES = {
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "private": {
            "BACKEND": "django.core.files.storage.FileSystemStorage",
            "OPTIONS": {"location": BASE_DIR / "media" / "private", "base_url": "/media/private/"},
        },
        "staticfiles": {
            "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"
            if not DEBUG
            else "django.contrib.staticfiles.storage.StaticFilesStorage"
        },
    }

# --- Produção atrás do proxy HTTPS do Render ---------------------------------
CSRF_TRUSTED_ORIGINS = env("CSRF_TRUSTED_ORIGINS")
if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 60 * 60 * 24 * 30
    SECURE_CONTENT_TYPE_NOSNIFF = True
    # O health check interno do Render chega por HTTP: não redireccionar aqui;
    # o próprio Render já força HTTPS para o público.

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_FILTER_BACKENDS": ["django_filters.rest_framework.DjangoFilterBackend"],
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 20,
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    # Limites por IP generosos: em Angola muitos clientes partilham o IP da
    # operadora (CGNAT). O limite apertado é por número (ver OTP_MAX_*).
    "DEFAULT_THROTTLE_RATES": {
        "otp_request": "20/min",
        "otp_verify": "30/min",
        "image_upload": "30/hour",
    },
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(hours=1),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=30),
    "ROTATE_REFRESH_TOKENS": True,
}

SPECTACULAR_SETTINGS = {
    "TITLE": "Solvo API",
    "DESCRIPTION": "Diz o que precisas. O Solvo resolve.",
    "VERSION": "0.1.0",
}

CORS_ALLOWED_ORIGINS = env("CORS_ALLOWED_ORIGINS")
CORS_ALLOW_ALL_ORIGINS = DEBUG

# Canais (chat em tempo real): Redis em produção, memória em desenvolvimento.
if env("REDIS_URL"):
    CHANNEL_LAYERS = {
        "default": {
            "BACKEND": "channels_redis.core.RedisChannelLayer",
            "CONFIG": {"hosts": [env("REDIS_URL")]},
        }
    }
else:
    CHANNEL_LAYERS = {"default": {"BACKEND": "channels.layers.InMemoryChannelLayer"}}

# --- Regras do Solvo -------------------------------------------------------
SMS_BACKEND = env("SMS_BACKEND")
KAMBASMS_API_KEY = env("KAMBASMS_API_KEY")
KAMBASMS_SENDER_ID = env("KAMBASMS_SENDER_ID")
KAMBASMS_BASE_URL = env("KAMBASMS_BASE_URL")


def _fixed_codes(entries: list[str]) -> dict[str, str]:
    """ "+244900000001:123456" -> {"+244900000001": "123456"} (contas de revisão)."""
    codes = {}
    for entry in entries:
        phone, _, code = entry.strip().partition(":")
        if phone.startswith("+") and code.isdigit() and len(code) == 6:
            codes[phone] = code
    return codes


OTP_FIXED_CODES = _fixed_codes(env("OTP_FIXED_CODES"))
OTP_EMAIL_BACKEND = env("OTP_EMAIL_BACKEND")
BREVO_API_KEY = env("BREVO_API_KEY")
BREVO_SENDER_EMAIL = env("BREVO_SENDER_EMAIL")
BREVO_SENDER_NAME = env("BREVO_SENDER_NAME")
OTP_LENGTH = 6
OTP_TTL_SECONDS = 300
OTP_MAX_ATTEMPTS = 5
OTP_MAX_PER_WINDOW = 3  # pedidos de código por número...
OTP_WINDOW_SECONDS = 600  # ...nesta janela
# Só prestadores verificados aparecem na pesquisa e podem enviar propostas.
PROVIDER_REQUIRE_VERIFICATION = env("PROVIDER_REQUIRE_VERIFICATION")
SEARCH_DEFAULT_RADIUS_KM = 10
SEARCH_MAX_RADIUS_KM = 50

LOGGING = {
    "version": 1,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "loggers": {
        "apps": {"handlers": ["console"], "level": "INFO"},
        # Mostra "Listening on TCP address ..." no arranque.
        "daphne": {"handlers": ["console"], "level": "INFO"},
        "solvo.api": {"handlers": ["console"], "level": "INFO"},
    },
}
