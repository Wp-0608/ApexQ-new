"""
WeMirr Platform Django - 主 URL 配置
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)

urlpatterns = [
    # Admin
    path('admin/', admin.site.urls),

    # API 文档
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),

    # ==================== 前端兼容 API (wemirr-platform-ui) ====================
    # 必须放在标准 API 之前，以便优先匹配
    path('api/', include('config.compat_urls')),

    # ==================== 标准 REST API ====================
    # 认证相关
    path('api/auth/', include('apps.users.urls.auth')),

    # 用户管理
    path('api/users/', include('apps.users.urls.users')),

    # RBAC 权限
    path('api/rbac/', include('apps.rbac.urls')),

    # 系统管理
    path('api/system/', include('apps.system.urls')),

    # 租户管理
    path('api/tenants/', include('apps.tenants.urls')),

    # AI 模块
    path('api/ai/', include('apps.ai.urls')),

    # ==================== 业务模块 API ====================
    # 客户管理
    path('api/customer-management/', include('apps.customer_management.urls')),

    # 产品管理
    path('api/product-management/', include('apps.product_management.urls')),

    # 销售订单管理
    path('api/sales-management/', include('apps.sales_management.urls')),

    # 生产订单管理
    path('api/production-management/', include('apps.production_management.urls')),
]

# 开发环境静态文件服务
if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    
    # Debug Toolbar
    if 'debug_toolbar' in settings.INSTALLED_APPS:
        import debug_toolbar
        urlpatterns = [
            path('__debug__/', include(debug_toolbar.urls)),
        ] + urlpatterns