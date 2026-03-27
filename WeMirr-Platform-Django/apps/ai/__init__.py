"""
WeMirr Platform Django - AI 模块
AI 功能相关
"""
from django.apps import AppConfig


class AiConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.ai'
    verbose_name = 'AI模块'