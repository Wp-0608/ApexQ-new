"""
WeMirr Platform Django - 系统管理 URL 配置
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter

from apps.system.views import (
    DictTypeViewSet,
    DictDataViewSet,
    OperationLogViewSet,
    LoginLogViewSet,
    SystemConfigViewSet,
    NoticeViewSet,
)

router = DefaultRouter()
router.register(r'dict-types', DictTypeViewSet, basename='dict-type')
router.register(r'dict-data', DictDataViewSet, basename='dict-data')
router.register(r'operation-logs', OperationLogViewSet, basename='operation-log')
router.register(r'login-logs', LoginLogViewSet, basename='login-log')
router.register(r'configs', SystemConfigViewSet, basename='system-config')
router.register(r'notices', NoticeViewSet, basename='notice')

urlpatterns = [
    path('', include(router.urls)),
]