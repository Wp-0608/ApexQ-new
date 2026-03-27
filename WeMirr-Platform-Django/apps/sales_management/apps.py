"""
销售订单管理模块配置
"""
from django.apps import AppConfig


class SalesManagementConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.sales_management'
    verbose_name = '销售订单管理'