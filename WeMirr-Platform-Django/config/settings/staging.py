"""
WeMirr Platform Django - 预发布环境配置
与生产环境配置基本一致，但保留部分调试功能
"""
from .production import *
import os

# ============================================
# 调试配置
# ============================================
DEBUG = False
ALLOWED_HOSTS = os.getenv('ALLOWED_HOSTS', 'staging.wemirr.com').split(',')

# ============================================
# 数据库配置
# ============================================
DATABASES['default']['NAME'] = os.getenv('DB_NAME', 'wemirr_platform_staging')

# ============================================
# 日志配置
# ============================================
LOGGING['loggers']['django']['level'] = 'INFO'
LOGGING['loggers']['apps']['level'] = 'DEBUG'

# ============================================
# Sentry 配置
# ============================================
if SENTRY_DSN:
    sentry_sdk.init(
        dsn=SENTRY_DSN,
        integrations=[DjangoIntegration()],
        traces_sample_rate=0.5,  # 预发布环境采样率更高
        environment='staging',
    )