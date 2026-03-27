"""
WeMirr Platform Django - 系统管理模块
字典、日志、配置等
"""
from django.apps import AppConfig


class SystemConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.system'
    verbose_name = '系统管理'