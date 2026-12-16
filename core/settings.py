import os
import sys
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(os.path.join(BASE_DIR, '.env'))


def _split_csv_env(name: str, default: str) -> list[str]:
    return [item.strip() for item in os.environ.get(name, default).split(',') if item.strip()]


def _db_from_url(url: str) -> dict:
    """DATABASE_URL / POSTGRES_URL satrini Django DATABASES lug'atiga aylantiradi.

    Supabase connection pooler (ayniqsa port 6543, transaction mode) bilan
    ishlaganda SSL va DISABLE_SERVER_SIDE_CURSORS avtomatik yoqiladi.
    """
    parsed = urlparse(url)
    query = parse_qs(parsed.query)
    host = parsed.hostname or ''
    port = parsed.port or 5432

    options: dict = {}
    if 'sslmode' in query and query['sslmode']:
        options['sslmode'] = query['sslmode'][0]
    elif host not in ('localhost', '127.0.0.1', ''):
        options['sslmode'] = 'require'

    config: dict = {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': unquote(parsed.path.lstrip('/')),
        'USER': unquote(parsed.username or ''),
        'PASSWORD': unquote(parsed.password or ''),
        'HOST': host,
        'PORT': str(port),
        'CONN_MAX_AGE': int(os.environ.get('DB_CONN_MAX_AGE', '0')),
    }
    if options:
        config['OPTIONS'] = options

    # Supabase Transaction Pooler (6543) PgBouncer orqali ishlaydi va
    # Django'ning nomlangan server-side cursor'larini qo'llab-quvvatlamaydi.
    is_pgbouncer = port == 6543 or query.get('pgbouncer', [''])[0].lower() == 'true'
    if is_pgbouncer:
        config['DISABLE_SERVER_SIDE_CURSORS'] = True

    return config


SECRET_KEY = os.environ.get('SECRET_KEY', 'django-insecure-9^@7)5)lu)^ni9-w+*4#r5*49%+5yq9+xhh8-y#ze=h@kh(ft%')

DEBUG = os.environ.get('DEBUG', 'True') == 'True'

ALLOWED_HOSTS = _split_csv_env('ALLOWED_HOSTS', '*')

CSRF_TRUSTED_ORIGINS = _split_csv_env(
    'CSRF_TRUSTED_ORIGINS',
    'https://fikrimuz.uz,https://www.fikrimuz.uz,https://*.vercel.app,https://*.rlwy.net',
)

# Application definition

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    # Kirish va ro'yxatdan o'tish: email + parol (tasdiqlash kodi bilan) va Google
    'allauth',
    'allauth.account',
    'allauth.socialaccount',
    'allauth.socialaccount.providers.google',
    'organizations',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    # Django production'da statik fayllarni o'zi tarqatmaydi. WhiteNoise
    # ularni gunicorn oldida tarqatadi, shuning uchun logotip va boshqa
    # fayllar saytda ham ochiladi. SecurityMiddleware dan keyin turishi shart.
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'allauth.account.middleware.AccountMiddleware',
]

ROOT_URLCONF = 'core.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'organizations.context_processors.founder',
            ],
        },
    },
]

WSGI_APPLICATION = 'core.wsgi.application'


# Database
# https://docs.djangoproject.com/en/6.1/ref/settings/#databases
_DATABASE_URL = os.environ.get('DATABASE_URL') or os.environ.get('POSTGRES_URL', '')

if 'test' in sys.argv and os.environ.get('USE_POSTGRES_FOR_TESTS') != '1':
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': ':memory:',
        }
    }
elif _DATABASE_URL:
    DATABASES = {
        'default': _db_from_url(_DATABASE_URL),
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': os.environ.get('DB_NAME', 'railway'),
            'USER': os.environ.get('DB_USER', 'postgres'),
            'PASSWORD': os.environ.get('DB_PASSWORD', ''),
            'HOST': os.environ.get('DB_HOST', 'localhost'),
            'PORT': os.environ.get('DB_PORT', '5432'),
        }
    }


# Password validation
# https://docs.djangoproject.com/en/6.1/ref/settings/#auth-password-validators

# Xabarlari o'zbekcha (organizations/password_validation.py)
AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'organizations.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'organizations.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'organizations.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'organizations.password_validation.NumericPasswordValidator',
    },
]


# Birlamchi kalit maydonining turi.
# Ochiq yozilmagan bo'lsa, javob Django versiyasiga qarab o'zgaradi:
# 6.0 gacha AutoField, undan keyin BigAutoField. Shu sababli lokal va
# production har xil versiyada bo'lganda makemigrations har safar
# maydonni u yoqdan bu yoqqa o'zgartirmoqchi bo'lardi. Qiymat ochiq
# ko'rsatilgani uchun endi ikkala muhitda ham bir xil natija chiqadi.
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'


# Internationalization
# https://docs.djangoproject.com/en/6.1/topics/i18n/

# Interfeys o'zbekcha: Django'ning tayyor matnlari (login formasi,
# xato xabarlari) ham o'zbek tilida chiqadi. Vaqtlar Toshkent bo'yicha
# ko'rsatiladi, bazada esa avvalgidek UTC saqlanadi (USE_TZ).
LANGUAGE_CODE = 'uz'

TIME_ZONE = 'Asia/Tashkent'

USE_I18N = True

USE_TZ = True


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/6.1/howto/static-files/

STATIC_URL = 'static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'

MEDIA_URL = 'media/'
MEDIA_ROOT = BASE_DIR / 'media'

LOGIN_URL = 'account_login'
LOGIN_REDIRECT_URL = '/'
LOGOUT_REDIRECT_URL = '/'

# ── Kirish va ro'yxatdan o'tish (django-allauth) ─────────────────────────
# Parol ham, username ham yo'q. Ikki yo'l bor:
#   1) Google — tugmani bosadi, Google emailni o'zi tasdiqlaydi;
#   2) Email — ro'yxatdan o'tganda ham, har safar kirganda ham emailga
#      bir martalik kod yuboriladi (parolsiz kirish).
AUTHENTICATION_BACKENDS = [
    'django.contrib.auth.backends.ModelBackend',
    'allauth.account.auth_backends.AuthenticationBackend',
]
ACCOUNT_LOGIN_METHODS = {'email'}
ACCOUNT_SIGNUP_FIELDS = ['email*']
ACCOUNT_UNIQUE_EMAIL = True
ACCOUNT_EMAIL_VERIFICATION = 'mandatory'
ACCOUNT_EMAIL_VERIFICATION_BY_CODE_ENABLED = True
# Kirish kodi: emailga keladi, 10 daqiqa amal qiladi, 5 ta urinish,
# kelmasa yana 2 marta qayta so'rash mumkin.
ACCOUNT_LOGIN_BY_CODE_ENABLED = True
ACCOUNT_LOGIN_BY_CODE_TIMEOUT = 10 * 60
ACCOUNT_LOGIN_BY_CODE_MAX_ATTEMPTS = 5
ACCOUNT_LOGIN_BY_CODE_SUPPORTS_RESEND = True
ACCOUNT_EMAIL_VERIFICATION_BY_CODE_TIMEOUT = 10 * 60
ACCOUNT_LOGIN_ON_EMAIL_CONFIRMATION = True
ACCOUNT_LOGOUT_ON_GET = False
ACCOUNT_SESSION_REMEMBER = True
ACCOUNT_EMAIL_SUBJECT_PREFIX = 'Fikrim: '
ACCOUNT_DEFAULT_HTTP_PROTOCOL = 'http' if DEBUG else 'https'

# Google: Client ID va Secret Google Cloud Console'dan olinadi (Vercel env).
# Google emailni o'zi tasdiqlaydi, shuning uchun shu email bilan ochilgan
# hisob bo'lsa, Google orqali kirish o'sha hisobga ulanadi.
GOOGLE_CLIENT_ID = os.environ.get('GOOGLE_CLIENT_ID', '')
GOOGLE_CLIENT_SECRET = os.environ.get('GOOGLE_CLIENT_SECRET', '')
SOCIALACCOUNT_PROVIDERS = {
    'google': {
        'APPS': [
            {'client_id': GOOGLE_CLIENT_ID, 'secret': GOOGLE_CLIENT_SECRET, 'key': ''},
        ] if GOOGLE_CLIENT_ID else [],
        'SCOPE': ['profile', 'email'],
        'AUTH_PARAMS': {'access_type': 'online', 'prompt': 'select_account'},
        'EMAIL_AUTHENTICATION': True,
    },
}
SOCIALACCOUNT_EMAIL_AUTHENTICATION = True
SOCIALACCOUNT_EMAIL_AUTHENTICATION_AUTO_CONNECT = True
SOCIALACCOUNT_EMAIL_VERIFICATION = 'none'
SOCIALACCOUNT_AUTO_SIGNUP = True
SOCIALACCOUNT_LOGIN_ON_GET = False

# Founder paneli (/founder/) shu emaillarga ochiladi, faqat email
# TASDIQLANGAN bo'lsa (kod yoki Google orqali). Vergul bilan bir nechta.
FOUNDER_EMAILS = [e.lower() for e in _split_csv_env('FOUNDER_EMAILS', '')]

# Vercel so'rovni HTTPS'da qabul qilib, ichkariga HTTP bilan uzatadi.
# Google qaytish manzili (redirect URI) https bo'lishi uchun kerak.
if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

# Email
# https://docs.djangoproject.com/en/6.1/topics/email/#topic-email-configuration
#
# Gmail: EMAIL_HOST_USER — Gmail manzilingiz, EMAIL_HOST_PASSWORD — Google
# hisobida yaratilgan 16 belgili "App password" (oddiy parol emas).
# Ikkalasi berilmasa, xatlar faqat konsolga (Vercel loglariga) yoziladi.
_SMTP_USER = os.environ.get('EMAIL_HOST_USER', '')
_SMTP_PASSWORD = os.environ.get('EMAIL_HOST_PASSWORD', '').replace(' ', '')
DEFAULT_FROM_EMAIL = os.environ.get(
    'DEFAULT_FROM_EMAIL', f"Fikrim <{_SMTP_USER}>" if _SMTP_USER else 'Fikrim <noreply@fikrim.uz>'
)
if _SMTP_USER and _SMTP_PASSWORD:
    MAILERS = {
        'default': {
            'BACKEND': 'django.core.mail.backends.smtp.EmailBackend',
            'OPTIONS': {
                'host': os.environ.get('EMAIL_HOST', 'smtp.gmail.com'),
                'port': int(os.environ.get('EMAIL_PORT', '587')),
                'username': _SMTP_USER,
                'password': _SMTP_PASSWORD,
                'use_tls': True,
                'timeout': 15,
            },
        },
    }
else:
    MAILERS = {
        'default': {
            'BACKEND': 'django.core.mail.backends.console.EmailBackend',
        },
    }

_vercel_host = os.environ.get('VERCEL_PROJECT_PRODUCTION_URL') or os.environ.get('VERCEL_URL')
SITE_URL = os.environ.get('SITE_URL') or (
    f"https://{_vercel_host}" if _vercel_host else 'http://127.0.0.1:8000'
)

# Gemini API — fikr-mulohazalarni avtomatik toifalash uchun
GEMINI_API_KEY = os.environ.get('GEMINI_API_KEY', '')


# ── Log yozuvlari ───────────────────────────────────────────────────────
# Django standart sozlamasi faqat "django" logger'ini boshqaradi, bizning
# modullarimiz esa root logger'ga tushadi. U yerda handler bo'lmagani uchun
# xabarlar Railway konsolida ko'rinmay qolishi mumkin. Toifalash nosozligi
# jimgina "boshqa" ga aylanadi, shuning uchun sababni ko'rish shart.
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'oddiy': {
            'format': '[{levelname}] {name}: {message}',
            'style': '{',
        },
    },
    'handlers': {
        'konsol': {
            'class': 'logging.StreamHandler',
            'formatter': 'oddiy',
        },
    },
    'loggers': {
        'organizations': {
            'handlers': ['konsol'],
            'level': 'INFO',
            'propagate': False,
        },
        'django.request': {
            'handlers': ['konsol'],
            'level': 'ERROR',
            'propagate': False,
        },
    },
}


# ── Rasmlarni saqlash: Cloudflare R2 ────────────────────────────────────
# Railway fayl tizimi har deployda tozalanadi, shuning uchun bemor yuborgan
# rasmlar u yerda saqlanmaydi — QR kodlardan farqli, rasmni qayta
# generatsiya qilib bo'lmaydi. R2 S3 bilan mos, shuning uchun django-storages
# ning S3 backend'i ishlatiladi.
R2_ACCESS_KEY_ID = os.environ.get('R2_ACCESS_KEY_ID', '').strip()
R2_SECRET_ACCESS_KEY = os.environ.get('R2_SECRET_ACCESS_KEY', '').strip()
R2_BUCKET_NAME = os.environ.get('R2_BUCKET_NAME', '').strip()
_raw_endpoint = os.environ.get('R2_ENDPOINT_URL', '').strip()
if _raw_endpoint and not _raw_endpoint.startswith(('http://', 'https://')):
    _raw_endpoint = f"https://{_raw_endpoint}"
if _raw_endpoint:
    _ep = urlparse(_raw_endpoint)
    R2_ENDPOINT_URL = f"{_ep.scheme}://{_ep.netloc}" if _ep.netloc else _raw_endpoint.rstrip('/')
else:
    R2_ENDPOINT_URL = ''

# Bucket'ning ommaviy manzili. django-storages faqat host nomini kutadi,
# Cloudflare panelidan nusxa olinganda esa manzil "https://" bilan keladi.
# Ikkala shakl ham ishlashi uchun sxema va oxirgi chiziq olib tashlanadi —
# aks holda havola "https://https://..." bo'lib, rasmlar ochilmaydi.
R2_PUBLIC_DOMAIN = os.environ.get('R2_PUBLIC_DOMAIN', '').strip()
R2_PUBLIC_DOMAIN = (
    R2_PUBLIC_DOMAIN
    .removeprefix('https://')
    .removeprefix('http://')
    .rstrip('/')
)

_R2_SOZLANGAN = all([
    R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY, R2_BUCKET_NAME, R2_ENDPOINT_URL,
])

if _R2_SOZLANGAN:
    from botocore.config import Config as BotoConfig

    STORAGES = {
        'default': {
            'BACKEND': 'storages.backends.s3.S3Storage',
            'OPTIONS': {
                'access_key': R2_ACCESS_KEY_ID,
                'secret_key': R2_SECRET_ACCESS_KEY,
                'bucket_name': R2_BUCKET_NAME,
                'endpoint_url': R2_ENDPOINT_URL,
                'region_name': 'auto',
                'signature_version': 's3v4',
                'addressing_style': 'path',
                # boto3 1.36+ sukut bo'yicha PutObject ga yangi AWS checksum
                # sarlavhalarini qo'shadi; Cloudflare R2 esa ularni rad etib
                # ClientError (500) berishi mumkin. Shu sabab 'when_required'
                # rejimini majburiy qilamiz.
                'client_config': BotoConfig(
                    signature_version='s3v4',
                    s3={'addressing_style': 'path'},
                    request_checksum_calculation='when_required',
                    response_checksum_validation='when_required',
                ),
                # R2 ACL'ni qo'llab-quvvatlamaydi, ommaviy kirish bucket
                # sozlamasidan beriladi.
                'default_acl': None,
                # Imzosiz, muddatsiz URL — rasm <img> tegida ochilishi kerak.
                'querystring_auth': False,
                # Har bir rasm nomi images.py da tasodifiy uuid4().hex bilan
                # yaratiladi. file_overwrite=False bo'lsa django-storages avval
                # HeadObject bilan fayl bor-yo'qligini tekshiradi; bucketga
                # cheklangan R2 tokenlari esa mavjud bo'lmagan kalitga
                # HeadObject da 403 Forbidden qaytarishi mumkin.
                'file_overwrite': True,
                'custom_domain': R2_PUBLIC_DOMAIN or None,
            },
        },
        'staticfiles': {
            # Manifest variantini ishlatmaymiz: u shablon ichida
            # ko'rsatilgan bironta fayl topilmasa collectstatic'ni
            # to'xtatadi va deploy butunlay yiqiladi.
            'BACKEND': 'whitenoise.storage.CompressedStaticFilesStorage',
        },
    }
else:
    # R2 sozlanmagan — lokal diskka tushamiz. Lokal ishlash uchun bu yetarli,
    # lekin production'da bu rasmlar deployda yo'qolishini anglatadi.
    STORAGES = {
        'default': {
            'BACKEND': 'django.core.files.storage.FileSystemStorage',
        },
        'staticfiles': {
            # Manifest variantini ishlatmaymiz: u shablon ichida
            # ko'rsatilgan bironta fayl topilmasa collectstatic'ni
            # to'xtatadi va deploy butunlay yiqiladi.
            'BACKEND': 'whitenoise.storage.CompressedStaticFilesStorage',
        },
    }
