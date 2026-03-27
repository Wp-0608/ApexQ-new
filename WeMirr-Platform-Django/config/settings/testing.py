"""
WeMirr Platform Django - 测试环境配置
"""
from .base import *
import os

# ============================================
# 调试配置
# ============================================
DEBUG = True
ALLOWED_HOSTS = ['*']

# ============================================
# 数据库配置
# ============================================
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': os.getenv('DB_NAME', 'wemirr_platform_test'),
        'USER': os.getenv('DB_USER', 'root'),
        'PASSWORD': os.getenv('DB_PASSWORD', ''),
        'HOST': os.getenv('DB_HOST', 'localhost'),
        'PORT': os.getenv('DB_PORT', '3306'),
        'OPTIONS': {
            'charset': 'utf8mb4',
        },
        'TEST': {
            'CHARSET': 'utf8mb4',
            'COLLATION': 'utf8mb4_unicode_ci',
        },
    }
}

# ============================================
# CORS 配置
# ============================================
CORS_ALLOW_ALL_ORIGINS = True

# ============================================
# 测试专用配置
# ============================================
PASSWORD_HASHERS = [
    'django.contrib.auth.hashers.MD5PasswordHasher',  # 测试时使用更快的哈希
]

# ============================================
# 邮件配置
# ============================================
EMAIL_BACKEND = 'django.core.mail.backends.locmem.EmailBackend'