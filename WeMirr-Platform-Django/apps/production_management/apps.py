"""
生产订单管理模块配置
"""
from django.apps import AppConfig


class ProductionManagementConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.production_management'
    verbose_name = '生产订单管理'