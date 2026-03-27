"""
WeMirr Platform Django - RBAC 权限模块
基于角色的访问控制
"""
from django.apps import AppConfig


class RbacConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.rbac'
    verbose_name = '权限管理'