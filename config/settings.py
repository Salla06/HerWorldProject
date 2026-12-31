"""
HERworld settings.

Values that differ between your laptop and the live site are read from
environment variables (see .env.example). Locally, nothing needs setting:
the site runs in DEBUG mode with a SQLite database.
"""
import os
import sys
from pathlib import Path
from urllib.parse import urlsplit

import dj_database_url
from django.urls import reverse_lazy
from django.utils.translation import gettext_lazy as _

BASE_DIR = Path(__file__).resolve().parent.parent


def env_bool(name, default=False):
    return os.environ.get(name, str(default)).lower() in ("1", "true", "yes", "on")


DEBUG = env_bool("DJANGO_DEBUG", True)
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "dev-only-insecure-key-change-me")
if not DEBUG and SECRET_KEY.startswith("dev-only"):
    raise RuntimeError("Set DJANGO_SECRET_KEY in production.")

# Render tells every web service its own free address (herworld-xxxx.onrender.com), so the site works
# there with nothing to type. With a bought web address, only SITE_URL is needed (https://example.org):
# it is accepted here, and the free address keeps working.
RENDER_HOST = os.environ.get("RENDER_EXTERNAL_HOSTNAME", "")
ALLOWED_HOSTS = [h.strip() for h in os.environ.get(
    "DJANGO_ALLOWED_HOSTS", "" if RENDER_HOST else "localhost,127.0.0.1,testserver").split(",") if h.strip()]
CSRF_TRUSTED_ORIGINS = [o.strip() for o in os.environ.get("DJANGO_CSRF_TRUSTED_ORIGINS", "").split(",") if o.strip()]
if RENDER_HOST:
    ALLOWED_HOSTS.append(RENDER_HOST)
    CSRF_TRUSTED_ORIGINS.append(f"https://{RENDER_HOST}")
SITE_URL = (os.environ.get("SITE_URL", "").strip()
            or (f"https://{RENDER_HOST}" if RENDER_HOST else "http://localhost:8000"))
# Typed by hand in Render, so "example.org" and "https://example.org/en/" are understood too.
_parts = urlsplit(SITE_URL if "://" in SITE_URL else f"https://{SITE_URL}")
SITE_URL, SITE_HOST = f"{_parts.scheme}://{_parts.netloc}", _parts.hostname
if SITE_HOST and SITE_HOST not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append(SITE_HOST)
if SITE_URL.startswith("https://") and SITE_URL not in CSRF_TRUSTED_ORIGINS:
    CSRF_TRUSTED_ORIGINS.append(SITE_URL)

INSTALLED_APPS = [
    # Admin theme must come before django.contrib.admin
    "unfold",
    "unfold.contrib.filters",
    "modeltranslation",  # must come before django.contrib.admin
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.sitemaps",
    "axes",
    # HERworld apps
    "core",
    "accounts",
    "learning",
    "guides",
    "mentoring",
    "surveys",
    "certificates",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "core.middleware.AssetVersionMiddleware",  # before anything reads or changes the session
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "core.middleware.TeamAreaLanguageMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "surveys.registration.RegistrationQuestionnaireMiddleware",  # needs the user and the language
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "axes.middleware.AxesMiddleware",  # keep last
]

ROOT_URLCONF = "config.urls"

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
                "django.template.context_processors.i18n",
                "core.context_processors.site",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {
    "default": dj_database_url.config(
        default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}",
        conn_max_age=600,
    )
}

# --- Accounts -------------------------------------------------------------
AUTH_USER_MODEL = "accounts.User"
AUTHENTICATION_BACKENDS = [
    "axes.backends.AxesStandaloneBackend",  # blocks repeated wrong passwords
    "accounts.backends.EmailOrPhoneBackend",
]
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 8}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]
LOGIN_URL = reverse_lazy("accounts:login")
LOGIN_REDIRECT_URL = reverse_lazy("learning:path")
LOGOUT_REDIRECT_URL = reverse_lazy("core:home")

AXES_FAILURE_LIMIT = 6
AXES_COOLOFF_TIME = 1  # hours
AXES_USERNAME_FORM_FIELD = "identifier"
# Lock one account *from one address* after too many wrong passwords. Locking by IP alone would
# lock out everyone sharing a Wi-Fi (a partner centre) or, behind Render's proxy, the whole site.
AXES_LOCKOUT_PARAMETERS = [["username", "ip_address"]]
AXES_USERNAME_CALLABLE = "accounts.security.login_identifier"
AXES_CLIENT_IP_CALLABLE = "accounts.security.client_ip"
# Number of proxies in front of the app that append to X-Forwarded-For (Render = 1; add 1 if
# Cloudflare proxying is switched on). 0 locally: REMOTE_ADDR is the visitor.
TRUSTED_PROXY_COUNT = int(os.environ.get("TRUSTED_PROXY_COUNT", "0" if DEBUG else "1"))
AXES_RESET_ON_SUCCESS = True
AXES_LOCKOUT_TEMPLATE = "accounts/locked.html"

# --- Languages ------------------------------------------------------------
LANGUAGE_CODE = "hy"
LANGUAGES = [
    ("hy", "Հայերեն"),
    ("ru", "Русский"),
    ("en", "English"),
]
MODELTRANSLATION_DEFAULT_LANGUAGE = "hy"
MODELTRANSLATION_FALLBACK_LANGUAGES = ("en", "hy", "ru")
LOCALE_PATHS = [BASE_DIR / "locale"]
USE_I18N = True
TIME_ZONE = "Asia/Yerevan"
USE_TZ = True

# --- Static files ---------------------------------------------------------
STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL = "media/"
MEDIA_ROOT = Path(os.environ.get("MEDIA_ROOT", BASE_DIR / "media"))
STORAGES = {
    # Tests load the starter content, logos included: keep those files in memory, not in media/.
    "default": {"BACKEND": "django.core.files.storage.InMemoryStorage" if "test" in sys.argv[1:2]
                else "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"
        if not DEBUG
        else "django.contrib.staticfiles.storage.StaticFilesStorage"
    },
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# --- Email ----------------------------------------------------------------
# Locally, emails are printed in the terminal. In production set EMAIL_HOST etc.
if os.environ.get("EMAIL_HOST"):
    EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    EMAIL_HOST = os.environ["EMAIL_HOST"]
    EMAIL_PORT = int(os.environ.get("EMAIL_PORT", 587))
    EMAIL_HOST_USER = os.environ.get("EMAIL_HOST_USER", "")
    EMAIL_HOST_PASSWORD = os.environ.get("EMAIL_HOST_PASSWORD", "")
    EMAIL_USE_TLS = True
else:
    EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
# Online without an email service, nobody could receive her code: registration and password reset show
# "opens soon" instead (accounts/decorators.py), and nothing is written in the server's log.
EMAIL_READY = DEBUG or bool(os.environ.get("EMAIL_HOST"))
DEFAULT_FROM_EMAIL = os.environ.get("DEFAULT_FROM_EMAIL", "HERworld <hello@herworld.example>")
# Emails are sent while the page loads: a mail server that does not answer must not hold the page.
EMAIL_TIMEOUT = 10  # seconds
# The team's inbox. When someone answers the automatic reply of the contact form, it arrives there.
CONTACT_EMAIL = os.environ.get("CONTACT_EMAIL", "contact.herworldarm@gmail.com").strip()

# --- Security in production ----------------------------------------------
if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 60 * 60 * 24 * 30
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
SESSION_COOKIE_AGE = 60 * 60 * 24 * 30  # stay logged in 30 days on a personal phone

# Cookieless analytics (Plausible or Umami): set the script URL and domain to enable.
ANALYTICS_SCRIPT_URL = os.environ.get("ANALYTICS_SCRIPT_URL", "")
ANALYTICS_DOMAIN = os.environ.get("ANALYTICS_DOMAIN", "")
INSTAGRAM_URL = "https://www.instagram.com/herworldproject/"

# --- Admin (Unfold) -------------------------------------------------------
UNFOLD = {
    "SITE_TITLE": "HERworld team",
    "SITE_HEADER": "HERworld",
    "SITE_SYMBOL": "public",
    "SHOW_LANGUAGES": False,  # team area is English-only, see core/middleware.py
    "COLORS": {
        "primary": {
            "50": "#fbf2f6", "100": "#f6e3ec", "200": "#edc6d8", "300": "#df9dbb",
            "400": "#c96e98", "500": "#b0527f", "600": "#a04475", "700": "#83365f",
            "800": "#6c2e50", "900": "#5a2944", "950": "#361425",
        },
    },
    "SIDEBAR": {
        "show_search": True,
        "show_all_applications": True,
        "navigation": [
            {
                "title": _("Pilot"),
                "items": [
                    {"title": _("Pilot dashboard"), "icon": "monitoring", "link": reverse_lazy("team:dashboard")},
                    {"title": _("Pilot applications"), "icon": "how_to_reg", "link": reverse_lazy("admin:accounts_pilotapplication_changelist")},
                    {"title": _("Participants"), "icon": "group", "link": reverse_lazy("admin:accounts_user_changelist")},
                    {"title": _("Invite codes"), "icon": "key", "link": reverse_lazy("admin:accounts_invitecode_changelist")},
                    {"title": _("Referrals"), "icon": "handshake", "link": reverse_lazy("admin:mentoring_referral_changelist")},
                    {"title": _("Mentor requests"), "icon": "support_agent", "link": reverse_lazy("admin:mentoring_mentorrequest_changelist")},
                    {"title": _("Learning progress"), "icon": "school", "link": reverse_lazy("admin:learning_attempt_changelist")},
                    {"title": _("Survey answers"), "icon": "forum", "link": reverse_lazy("admin:surveys_surveyresponse_changelist")},
                ],
            },
            {
                "title": _("Content"),
                "items": [
                    {"title": _("Tracks"), "icon": "route", "link": reverse_lazy("admin:learning_track_changelist")},
                    {"title": _("Levels"), "icon": "stairs", "link": reverse_lazy("admin:learning_level_changelist")},
                    {"title": _("Activities"), "icon": "quiz", "link": reverse_lazy("admin:learning_activity_changelist")},
                    {"title": _("Minecraft sessions"), "icon": "sports_esports", "link": reverse_lazy("admin:learning_minecraftsession_changelist")},
                    {"title": _("Paperwork guides"), "icon": "description", "link": reverse_lazy("admin:guides_guide_changelist")},
                    {"title": _("Help organisations"), "icon": "volunteer_activism", "link": reverse_lazy("admin:core_resource_changelist")},
                    {"title": _("Surveys"), "icon": "ballot", "link": reverse_lazy("admin:surveys_survey_changelist")},
                ],
            },
        ],
    },
}

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": "WARNING"},
}
