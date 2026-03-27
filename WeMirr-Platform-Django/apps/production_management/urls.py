"""
生产订单管理模块 - 路由配置
"""
from rest_framework.routers import DefaultRouter

from .views import (
    ProductionOrderViewSet,
    ProductionOrderItemViewSet,
    ProductionProgressLogViewSet,
    QualityCheckViewSet,
    MaterialUsageViewSet,
    ProductionMaterialViewSet,
    ProductionItemMaterialViewSet,
)

router = DefaultRouter()

# 注册视图集
router.register(r'orders', ProductionOrderViewSet, basename='production-order')
router.register(r'items', ProductionOrderItemViewSet, basename='production-order-item')
router.register(r'progress-logs', ProductionProgressLogViewSet, basename='production-progress-log')
router.register(r'quality-checks', QualityCheckViewSet, basename='quality-check')
router.register(r'material-usages', MaterialUsageViewSet, basename='material-usage')
router.register(r'materials', ProductionMaterialViewSet, basename='production-material')
router.register(r'item-materials', ProductionItemMaterialViewSet, basename='production-item-material')

urlpatterns = router.urls