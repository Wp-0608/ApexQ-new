"""
产品管理模块 - 路由配置
"""
from rest_framework.routers import DefaultRouter

from .views import (
    ProductCategoryViewSet,
    ProductUnitViewSet,
    ProductViewSet,
    ProductSpecificationViewSet,
    ProductPriceViewSet,
    StockViewSet,
    ProductImageViewSet,
)

router = DefaultRouter()

# 注册视图集
router.register(r'categories', ProductCategoryViewSet, basename='product-category')
router.register(r'units', ProductUnitViewSet, basename='product-unit')
router.register(r'products', ProductViewSet, basename='product')
router.register(r'specifications', ProductSpecificationViewSet, basename='product-specification')
router.register(r'prices', ProductPriceViewSet, basename='product-price')
router.register(r'stocks', StockViewSet, basename='stock')
router.register(r'images', ProductImageViewSet, basename='product-image')

urlpatterns = router.urls