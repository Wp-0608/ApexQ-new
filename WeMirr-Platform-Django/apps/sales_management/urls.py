"""
销售订单管理模块 - 路由配置
"""
from rest_framework.routers import DefaultRouter

from .views import (
    SalesOrderViewSet,
    SalesOrderItemViewSet,
    DeliveryRecordViewSet,
    StatementViewSet,
    PaymentRecordViewSet,
    ReceivablesViewSet,
    PaymentReminderViewSet,
)

router = DefaultRouter()

# 注册视图集
router.register(r'orders', SalesOrderViewSet, basename='sales-order')
router.register(r'items', SalesOrderItemViewSet, basename='sales-order-item')
router.register(r'deliveries', DeliveryRecordViewSet, basename='delivery')
router.register(r'statements', StatementViewSet, basename='statement')
router.register(r'payments', PaymentRecordViewSet, basename='sales-payment')
router.register(r'receivables', ReceivablesViewSet, basename='receivables')
router.register(r'reminders', PaymentReminderViewSet, basename='payment-reminder')

urlpatterns = router.urls