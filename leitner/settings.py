import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def _load_env_file(path):
    if not path.exists():
        return
    for raw in path.read_text(encoding='utf-8').splitlines():
        line = raw.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        key, value = line.split('=', 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key:
            os.environ.setdefault(key, value)


def _env_list(name, default):
    return [item.strip() for item in os.environ.get(name, default).split(',')
            if item.strip()]


def _env_bool(name, default=False):
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in ('1', 'true', 'yes', 'on')


def _env_int(name, default, minimum=None, maximum=None):
    try:
        value = int(os.environ.get(name, str(default)))
    except (TypeError, ValueError):
        value = default
    if minimum is not None:
        value = max(minimum, value)
    if maximum is not None:
        value = min(maximum, value)
    return value


_load_env_file(BASE_DIR / '.env')

_secret_file = BASE_DIR / '.secret_key'
SECRET_KEY = (os.environ.get('DJANGO_SECRET_KEY')
              or (_secret_file.read_text().strip() if _secret_file.exists()
                  else 'django-insecure-temp-CHANGE-ME'))

DEBUG = os.environ.get('DJANGO_DEBUG', '0').lower() in ('1', 'true', 'yes', 'on')
ALLOWED_HOSTS = _env_list('DJANGO_ALLOWED_HOSTS', 'localhost,127.0.0.1,*')
CSRF_TRUSTED_ORIGINS = _env_list(
    'DJANGO_CSRF_TRUSTED_ORIGINS',
    'http://localhost:8003,http://127.0.0.1:8003')

INSTALLED_APPS = [
    'leitner.apps.SuperuserAdminConfig',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'cards',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'cards.middleware.LanguageCookieMiddleware',
    # Must run before LocaleMiddleware: it writes the detected language into
    # the language cookies, which LocaleMiddleware then activates.
    'cards.middleware.IPLanguageMiddleware',
    'django.middleware.locale.LocaleMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'leitner.urls'

TEMPLATES = [{
    'BACKEND': 'django.template.backends.django.DjangoTemplates',
    'DIRS': [BASE_DIR / 'templates'],
    'APP_DIRS': True,
    'OPTIONS': {
        'context_processors': [
            'django.template.context_processors.request',
            'django.template.context_processors.i18n',
            'django.contrib.auth.context_processors.auth',
            'django.contrib.messages.context_processors.messages',
            'cards.context_processors.lang_context',
        ],
    },
}]

WSGI_APPLICATION = 'leitner.wsgi.application'

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
]

LANGUAGE_CODE = 'fa-ir'
LANGUAGES = [('fa', 'Persian'), ('en', 'English')]
LOCALE_PATHS = [BASE_DIR / 'locale']
TIME_ZONE = 'Asia/Tehran'
USE_I18N = True
USE_TZ = True

# --- Automatic language by visitor IP -------------------------------------
# Iranian visitors get Persian; visitors from every other country get English.
# A manual language switch stores `lang_manual` and disables this detection.
AUTO_LANGUAGE_BY_IP = _env_bool('AUTO_LANGUAGE_BY_IP', True)
GEOIP_COUNTRY_URL = os.environ.get(
    'GEOIP_COUNTRY_URL', 'https://ipwho.is/{ip}')
try:
    GEOIP_TIMEOUT = float(os.environ.get('GEOIP_TIMEOUT', '2'))
except (TypeError, ValueError):
    GEOIP_TIMEOUT = 2.0
GEOIP_TIMEOUT = max(0.5, min(10.0, GEOIP_TIMEOUT))
GEOIP_CACHE_SECONDS = _env_int(
    'GEOIP_CACHE_SECONDS', 7 * 24 * 3600, minimum=60)
GEOIP_FAILURE_CACHE_SECONDS = _env_int(
    'GEOIP_FAILURE_CACHE_SECONDS', 3600, minimum=60)
GEOIP_TRUST_PROXY_HEADERS = _env_bool('GEOIP_TRUST_PROXY_HEADERS', True)

STATIC_URL = 'static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'

# Pronunciation audio and user uploads are served by Django (see
# cards.views.pronunciation_audio), so the app works on an offline LAN.
MEDIA_URL = 'media/'
MEDIA_ROOT = BASE_DIR / 'media'
STORAGES = {
    # User uploads (custom pronunciation audio) use the local filesystem.
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"},
}

# Pronunciation is online-first but always falls back to the offline espeak-ng
# engine.  Set PRONUNCIATION_ONLINE=0 in .env for a strictly offline install.
PRONUNCIATION_ONLINE = os.environ.get(
    'PRONUNCIATION_ONLINE', '1').lower() in ('1', 'true', 'yes', 'on')
PRONUNCIATION_ONLINE_URL = os.environ.get(
    'PRONUNCIATION_ONLINE_URL',
    'https://api.dictionaryapi.dev/api/v2/entries')
try:
    PRONUNCIATION_ONLINE_TIMEOUT = max(
        1, int(os.environ.get('PRONUNCIATION_ONLINE_TIMEOUT', '4')))
except ValueError:
    PRONUNCIATION_ONLINE_TIMEOUT = 4
try:
    PRONUNCIATION_FETCH_BATCH = max(
        1, int(os.environ.get('PRONUNCIATION_FETCH_BATCH', '8')))
except ValueError:
    PRONUNCIATION_FETCH_BATCH = 8
try:
    # Wall-clock budget for one click, so a slow connection cannot exceed the
    # Gunicorn timeout even when the batch size is large.
    PRONUNCIATION_FETCH_SECONDS = max(
        5, int(os.environ.get('PRONUNCIATION_FETCH_SECONDS', '20')))
except ValueError:
    PRONUNCIATION_FETCH_SECONDS = 20

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

SESSION_COOKIE_AGE = 1800
SESSION_SAVE_EVERY_REQUEST = True

LOGIN_URL = '/login/'
LOGIN_REDIRECT_URL = '/'
LOGOUT_REDIRECT_URL = '/login/'
