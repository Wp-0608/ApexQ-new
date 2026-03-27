"""
客户管理模块配置
"""
from django.apps import AppConfig


class CustomerManagementConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.customer_management'
    verbose_name = '客户管理'