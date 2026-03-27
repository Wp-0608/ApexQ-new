"""
WeMirr Platform Django - RBAC URL 配置
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter

from apps.rbac.views import (
    MenuViewSet,
    RoleViewSet,
    DepartmentViewSet,
    UserRoleViewSet,
    PermissionViewSet,
)

router = DefaultRouter()
router.register(r'menus', MenuViewSet, basename='menu')
router.register(r'roles', RoleViewSet, basename='role')
router.register(r'depts', DepartmentViewSet, basename='dept')
router.register(r'user-roles', UserRoleViewSet, basename='user-role')
router.register(r'permissions', PermissionViewSet, basename='permission')

urlpatterns = [
    path('', include(router.urls)),
]