"""
客户管理模块 - 路由配置
"""
from rest_framework.routers import DefaultRouter

from .views import (
    CustomerViewSet,
    CustomerContactViewSet,
    ChatLogViewSet,
    FollowUpViewSet,
    CustomerTagViewSet,
)

router = DefaultRouter()

# 注册视图集
router.register(r'customers', CustomerViewSet, basename='customer')
router.register(r'contacts', CustomerContactViewSet, basename='customer-contact')
router.register(r'chat-logs', ChatLogViewSet, basename='chat-log')
router.register(r'follow-ups', FollowUpViewSet, basename='follow-up')
router.register(r'tags', CustomerTagViewSet, basename='customer-tag')

urlpatterns = router.urls