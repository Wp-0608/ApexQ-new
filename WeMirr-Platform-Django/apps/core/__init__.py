"""
WeMirr Platform Django - 核心模块
提供基础模型、中间件、工具类等
"""
from django.apps import AppConfig


class CoreConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.core'
    verbose_name = '核心模块'