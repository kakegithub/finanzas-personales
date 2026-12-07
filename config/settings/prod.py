"""Configuración recomendada para producción."""

from django.core.exceptions import ImproperlyConfigured

from .base import *  # noqa: F403
from .base import env

DEBUG = False

if SECRET_KEY.startswith("django-insecure"):  # noqa: F405
    raise ImproperlyConfigured(
        "Define DJANGO_SECRET_KEY con una clave segura antes de usar producción."
    )

if not ALLOWED_HOSTS:  # noqa: F405
    raise ImproperlyConfigured("Define DJANGO_ALLOWED_HOSTS con tu dominio real.")

# WhiteNoise sirve los estáticos comprimidos y con hash sin depender de nginx.
MIDDLEWARE.insert(  # noqa: F405
    MIDDLEWARE.index("django.middleware.security.SecurityMiddleware") + 1,  # noqa: F405
    "whitenoise.middleware.WhiteNoiseMiddleware",
)

STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}

# ---------------------------------------------------------------------------
# Seguridad
# ---------------------------------------------------------------------------
SECURE_SSL_REDIRECT = env.bool("DJANGO_SECURE_SSL_REDIRECT", default=True)
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = env.int("DJANGO_SECURE_HSTS_SECONDS", default=31_536_000)
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_REFERRER_POLICY = "same-origin"

# Actívalo solo si la aplicación está detrás de un proxy que envía este header.
if env.bool("DJANGO_BEHIND_PROXY", default=False):
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# ---------------------------------------------------------------------------
# Email real
# ---------------------------------------------------------------------------
# Ejemplo de EMAIL_URL: smtp://usuario:clave@smtp.example.com:587/?use_tls=true
EMAIL_URL = env("EMAIL_URL", default="")
if EMAIL_URL:
    _url = env.url("EMAIL_URL")
    _config = env.email_url_config(_url)
    _backend = _config.pop("EMAIL_BACKEND", "django.core.mail.backends.smtp.EmailBackend")
    _config.pop("EMAIL_FILE_PATH", None)
    _options = {
        "host": _config.pop("EMAIL_HOST", "localhost"),
        "port": _config.pop("EMAIL_PORT", 25),
        "username": _config.pop("EMAIL_HOST_USER", ""),
        "password": _config.pop("EMAIL_HOST_PASSWORD", ""),
    }
    if _url.scheme == "smtps":
        _options["use_ssl"] = True
    elif _config.pop("EMAIL_USE_TLS", False):
        _options["use_tls"] = True
    if _config.get("EMAIL_TIMEOUT"):
        _options["timeout"] = _config["EMAIL_TIMEOUT"]

    MAILERS = {"default": {"BACKEND": _backend, "OPTIONS": _options}}
else:
    # Sin EMAIL_URL se usa el servidor SMTP local, habitual detrás de un MTA.
    MAILERS = {
        "default": {
            "BACKEND": "django.core.mail.backends.smtp.EmailBackend",
            "OPTIONS": {"host": "localhost", "port": 25},
        }
    }
