"""
WeMirr Platform Django - 租户 URL 配置
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from apps.tenants.views import TenantViewSet, DomainViewSet

router = DefaultRouter()
router.register(r'', TenantViewSet, basename='tenant')
router.register(r'domains', DomainViewSet, basename='domain')

urlpatterns = [
    path('', include(router.urls)),
]