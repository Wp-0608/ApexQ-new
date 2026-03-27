"""
WeMirr Platform Django - 基础配置
所有环境共享的配置项
"""
import os
from pathlib import Path
from datetime import timedelta
from dotenv import load_dotenv

# ============================================
# 加载环境变量
# ============================================
BASE_DIR = Path(__file__).resolve().parent.parent.parent

# 加载 .env 文件
env_file = BASE_DIR / '.env'
if env_file.exists():
    load_dotenv(env_file)

# ============================================
# 核心配置
# ============================================
SECRET_KEY = os.getenv('SECRET_KEY', 'django-insecure-dev-key-change-in-production-12345')

DEBUG = os.getenv('DEBUG', 'True').lower() in ('true', '1', 'yes')

ALLOWED_HOSTS = os.getenv('ALLOWED_HOSTS', 'localhost,127.0.0.1').split(',')

# URL 配置
ROOT_URLCONF = 'config.urls'

# ============================================
# 核心应用配置
# ============================================
DJANGO_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
]

THIRD_PARTY_APPS = [
    # REST Framework
    'rest_framework',
    'rest_framework_simplejwt',
    'drf_spectacular',

    # CORS
    'corsheaders',

    # Celery
    'django_celery_beat',
    'django_celery_results',

    # 过滤器
    'django_filters',
]

LOCAL_APPS = [
    # 核心模块
    'apps.core',

    # 多租户 (字段级隔离，不使用 django-tenants)
    'apps.tenants',

    # 用户认证
    'apps.users',

    # 权限管理 (RBAC)
    'apps.rbac',

    # 系统管理
    'apps.system',

    # AI 模块
    'apps.ai',

    # 业务模块
    'apps.customer_management',  # 客户管理
    'apps.product_management',   # 产品管理
    'apps.sales_management',     # 销售订单管理
    'apps.production_management',  # 生产订单管理
]

INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

# ============================================
# 中间件配置
# ============================================
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',

    # 自定义中间件
    'apps.core.middleware.ResponseFormattingMiddleware',
    'apps.core.middleware.TenantContextMiddleware',
]

# ============================================
# 数据库配置 (由子配置覆盖)
# ============================================
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': os.getenv('DB_NAME', 'wemirr_platform'),
        'USER': os.getenv('DB_USER', 'root'),
        'PASSWORD': os.getenv('DB_PASSWORD', ''),
        'HOST': os.getenv('DB_HOST', 'localhost'),
        'PORT': os.getenv('DB_PORT', '3306'),
        'OPTIONS': {
            'charset': 'utf8mb4',
            'init_command': "SET sql_mode='STRICT_TRANS_TABLES'",
        },
    }
}

# ============================================
# 多租户配置 (字段级隔离)
# ============================================
# 租户字段名
TENANT_FIELD = 'tenant_id'

# 是否启用租户隔离
TENANT_ISOLATION_ENABLED = True

# ============================================
# Redis 缓存配置
# ============================================
REDIS_HOST = os.getenv('REDIS_HOST', 'localhost')
REDIS_PORT = os.getenv('REDIS_PORT', '6379')
REDIS_DB = os.getenv('REDIS_DB', '0')
REDIS_PASSWORD = os.getenv('REDIS_PASSWORD', '')

CACHES = {
    'default': {
        'BACKEND': 'django_redis.cache.RedisCache',
        'LOCATION': f'redis://:{REDIS_PASSWORD}@{REDIS_HOST}:{REDIS_PORT}/{REDIS_DB}',
        'OPTIONS': {
            'CLIENT_CLASS': 'django_redis.client.DefaultClient',
        },
        'KEY_PREFIX': 'wemirr',
    }
}

# ============================================
# Session 配置
# ============================================
SESSION_ENGINE = 'django.contrib.sessions.backends.cache'
SESSION_CACHE_ALIAS = 'default'
SESSION_COOKIE_AGE = 60 * 60 * 24 * 7  # 7天

# ============================================
# REST Framework 配置
# ============================================
REST_FRAMEWORK = {
    # 认证配置
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework_simplejwt.authentication.JWTAuthentication',
        'rest_framework.authentication.SessionAuthentication',
    ],

    # 权限配置
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],

    # 过滤器
    'DEFAULT_FILTER_BACKENDS': [
        'django_filters.rest_framework.DjangoFilterBackend',
        'rest_framework.filters.SearchFilter',
        'rest_framework.filters.OrderingFilter',
    ],

    # 分页配置
    'PAGE_SIZE': 10,
    'DEFAULT_PAGINATION_CLASS': 'apps.core.pagination.StandardPagination',

    # 异常处理
    'EXCEPTION_HANDLER': 'apps.core.exceptions.custom_exception_handler',

    # 响应格式
    'DEFAULT_RENDERER_CLASSES': [
        'rest_framework.renderers.JSONRenderer',
    ],

    # OpenAPI 文档
    'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema',
}

# ============================================
# JWT 配置
# ============================================
# Helper function to strip comments from env values
def get_env_int(key, default):
    value = os.getenv(key, str(default))
    # Strip comments and whitespace
    value = value.split('#')[0].strip()
    try:
        return int(value)
    except ValueError:
        return default

SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(
        minutes=get_env_int('JWT_ACCESS_TOKEN_LIFETIME', 60)
    ),
    'REFRESH_TOKEN_LIFETIME': timedelta(
        minutes=get_env_int('JWT_REFRESH_TOKEN_LIFETIME', 1440)
    ),
    'ROTATE_REFRESH_TOKENS': True,
    'BLACKLIST_AFTER_ROTATION': True,
    'UPDATE_LAST_LOGIN': True,

    'ALGORITHM': 'HS256',
    'SIGNING_KEY': os.getenv('SECRET_KEY', 'django-insecure-dev-key-change-in-production-12345'),
    'VERIFYING_KEY': None,
    'AUDIENCE': None,
    'ISSUER': 'wemirr-platform',

    'AUTH_HEADER_TYPES': ('Bearer',),
    'AUTH_HEADER_NAME': 'HTTP_AUTHORIZATION',
    'USER_ID_FIELD': 'id',
    'USER_ID_CLAIM': 'user_id',

    'AUTH_TOKEN_CLASSES': ('rest_framework_simplejwt.tokens.AccessToken',),
    'TOKEN_TYPE_CLAIM': 'token_type',
}

# ============================================
# CORS 配置
# ============================================
CORS_ALLOW_ALL_ORIGINS = False
CORS_ALLOW_CREDENTIALS = True

CORS_ALLOWED_ORIGINS = [
    'http://localhost:8866',
    'http://localhost:8080',
    'http://127.0.0.1:8866',
    'http://127.0.0.1:8080',
]

# ============================================
# 国际化配置
# ============================================
LANGUAGE_CODE = 'zh-hans'
TIME_ZONE = 'Asia/Shanghai'
USE_I18N = True
USE_TZ = True

LANGUAGES = [
    ('zh-hans', '简体中文'),
    ('en', 'English'),
]

LOCALE_PATHS = [BASE_DIR / 'locale']

# ============================================
# 静态文件配置
# ============================================
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_DIRS = [
    BASE_DIR / 'static',
]

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# ============================================
# 模板配置
# ============================================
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

# ============================================
# 密码验证
# ============================================
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator', 'OPTIONS': {'min_length': 8}},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

# ============================================
# 自定义用户模型
# ============================================
AUTH_USER_MODEL = 'users.User'

# ============================================
# OpenAPI 文档配置
# ============================================
SPECTACULAR_SETTINGS = {
    'TITLE': 'WeMirr Platform API',
    'DESCRIPTION': 'Multi-tenant SaaS Platform API',
    'VERSION': '1.0.0',
    'SERVE_INCLUDE_SCHEMA': False,
    'COMPONENT_SPLIT_REQUEST': True,
    'SCHEMA_PATH_PREFIX': r'/api',
}

# ============================================
# Celery 配置
# ============================================
CELERY_BROKER_URL = os.getenv('CELERY_BROKER_URL', 'redis://localhost:6379/1')
CELERY_RESULT_BACKEND = os.getenv('CELERY_RESULT_BACKEND', 'redis://localhost:6379/2')
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TIMEZONE = TIME_ZONE
CELERY_ENABLE_UTC = True
CELERY_TASK_TRACK_STARTED = True
CELERY_TASK_TIME_LIMIT = 30 * 60  # 30分钟

# Celery Beat 定时任务
from celery.schedules import crontab

CELERY_BEAT_SCHEDULE = {
    # 每天早上9点检测逾期付款
    'check-overdue-payments': {
        'task': 'apps.sales_management.tasks.check_overdue_payments',
        'schedule': crontab(hour=9, minute=0),
    },
    # 每天更新付款状态
    'update-payment-status': {
        'task': 'apps.sales_management.tasks.update_payment_status',
        'schedule': crontab(hour=0, minute=30),
    },
}

# ============================================
# 日志配置
# ============================================
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {process:d} {thread:d} {message}',
            'style': '{',
        },
        'simple': {
            'format': '{levelname} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'simple',
        },
        'file': {
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': BASE_DIR / 'logs' / 'django.log',
            'maxBytes': 10 * 1024 * 1024,  # 10MB
            'backupCount': 5,
            'formatter': 'verbose',
        },
    },
    'loggers': {
        'django': {
            'handlers': ['console'],
            'level': os.getenv('LOG_LEVEL', 'INFO'),
            'propagate': True,
        },
        'apps': {
            'handlers': ['console', 'file'],
            'level': os.getenv('LOG_LEVEL', 'INFO'),
            'propagate': False,
        },
    },
}

# ============================================
# 默认主键字段类型
# ============================================
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# ============================================
# 业务配置
# ============================================
# 逻辑删除字段名
LOGIC_DELETE_FIELD = 'is_deleted'

# 租户 Schema 前缀
TENANT_SCHEMA_PREFIX = os.getenv('TENANT_SCHEMA_PREFIX', 'tenant_')