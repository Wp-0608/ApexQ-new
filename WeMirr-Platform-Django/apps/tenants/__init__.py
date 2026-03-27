"""
WeMirr Platform Django - 租户模块
多租户管理功能
"""
from django.apps import AppConfig


class TenantsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.tenants'
    verbose_name = '租户管理'