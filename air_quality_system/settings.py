"""
Django settings for air_quality_system project.
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.environ.get(
    'DJANGO_SECRET_KEY',
    'django-insecure-air-quality-2024-secret-key-change-in-production'
)

DEBUG = os.environ.get('DJANGO_DEBUG', 'True').lower() in ('true', '1', 'yes')

ALLOWED_HOSTS = os.environ.get('DJANGO_ALLOWED_HOSTS', '*').split(',')

INSTALLED_APPS = [
    'simpleui',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    # 自定义应用
    'apps.users',
    'apps.aqi',
    'apps.ai_app',
    'apps.hefeng_api',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'air_quality_system.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'air_quality_system.wsgi.application'

# ==================== 数据库配置 ====================
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': os.environ.get('DB_NAME', 'air_quality_db'),
        'USER': os.environ.get('DB_USER', 'root'),
        'PASSWORD': os.environ.get('DB_PASSWORD', '12345678'),
        'HOST': os.environ.get('DB_HOST', '127.0.0.1'),
        'PORT': os.environ.get('DB_PORT', '3306'),
        'OPTIONS': {
            'charset': 'utf8mb4',
            'init_command': "SET sql_mode='STRICT_TRANS_TABLES'",
        },
    }
}

# ==================== 密码验证 ====================
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
]

LANGUAGE_CODE = 'zh-hans'
TIME_ZONE = 'Asia/Shanghai'
USE_I18N = True
USE_TZ = True

# ==================== 静态文件 ====================
STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'

# ==================== 媒体文件 ====================
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# ==================== 登录配置 ====================
LOGIN_URL = '/users/login/'
LOGIN_REDIRECT_URL = '/'
LOGOUT_REDIRECT_URL = '/users/login/'

# ==================== 缓存配置 ====================
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
        'LOCATION': 'air_quality_cache',
        'TIMEOUT': 3600,  # 1 小时
    }
}

# ==================== 日志配置 ====================
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '[{asctime}] {levelname} {module} {message}',
            'style': '{',
        },
        'simple': {
            'format': '[{levelname}] {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'level': 'INFO',
            'formatter': 'simple',
        },
        'file': {
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': BASE_DIR / 'logs' / 'django.log',
            'maxBytes': 10 * 1024 * 1024,  # 10MB
            'backupCount': 5,
            'level': 'WARNING',
            'formatter': 'verbose',
        },
    },
    'loggers': {
        'django': {
            'handlers': ['console', 'file'],
            'level': 'INFO',
            'propagate': False,
        },
        'apps': {
            'handlers': ['console', 'file'],
            'level': 'INFO',
            'propagate': False,
        },
    },
}

# ==================== 和风天气 API 配置 ====================
HEFENG_API_ID = os.environ.get('HEFENG_API_ID', '')
HEFENG_API_KEY = os.environ.get('HEFENG_API_KEY', '')
HEFENG_GEO_URL = os.environ.get('HEFENG_GEO_URL', 'https://geoapi.qweather.com/v2')
HEFENG_AIR_URL = os.environ.get('HEFENG_AIR_URL', 'https://devapi.qweather.com/v7')
HEFENG_API_HOST = os.environ.get('HEFENG_API_HOST', 'https://ny6apyg2qy.re.qweatherapi.com')

# ==================== DeepSeek AI 配置 ====================
DEEPSEEK_API_KEY = os.environ.get('DEEPSEEK_API_KEY', '')
DEEPSEEK_BASE_URL = os.environ.get('DEEPSEEK_BASE_URL', 'https://api.deepseek.com')
DEEPSEEK_MODEL = os.environ.get('DEEPSEEK_MODEL', 'deepseek-chat')

# ==================== WAQI 备用数据源 ====================
WAQI_TOKEN = os.environ.get('WAQI_TOKEN', '')
WAQI_BASE_URL = os.environ.get('WAQI_BASE_URL', 'https://api.waqi.info')

# ==================== 爬虫配置 ====================
SPIDER_INTERVAL = int(os.environ.get('SPIDER_INTERVAL', '10'))
SPIDER_BASE_URL = os.environ.get('SPIDER_BASE_URL', 'http://www.tianqihoubao.com/aqi/')
SPIDER_YEAR_START = int(os.environ.get('SPIDER_YEAR_START', '2022'))
SPIDER_YEAR_END = int(os.environ.get('SPIDER_YEAR_END', '2025'))

# ==================== Celery 异步任务配置 ====================
CELERY_BROKER_URL = os.environ.get('CELERY_BROKER_URL', 'redis://localhost:6379/0')
CELERY_RESULT_BACKEND = os.environ.get('CELERY_RESULT_BACKEND', 'redis://localhost:6379/1')
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TIMEZONE = 'Asia/Shanghai'
CELERY_TASK_TRACK_STARTED = True
CELERY_TASK_TIME_LIMIT = 30 * 60  # 30 分钟超时
CELERY_BEAT_SCHEDULE = {
    'check-aqi-alert-every-hour': {
        'task': 'apps.aqi.tasks.check_aqi_alert',
        'schedule': 3600.0,  # 每小时检查一次
    },
}

# ==================== AQI 告警阈值配置 ====================
AQI_ALERT_THRESHOLD = int(os.environ.get('AQI_ALERT_THRESHOLD', '150'))  # 默认150（中度污染）

# ==================== SimpleUI 配置 ====================
SIMPLEUI_HOME_TITLE = '空气质量数据分析与预测系统'
SIMPLEUI_HOME_ICON = 'fa fa-cloud'
SIMPLEUI_DEFAULT_THEME = 'admin.lte.css'
