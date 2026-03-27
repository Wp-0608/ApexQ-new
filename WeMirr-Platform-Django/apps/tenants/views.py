"""
WeMirr Platform Django - 租户视图
"""
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.views import BaseViewSet
from apps.core.exceptions import BusinessException
from apps.tenants.models import Tenant, TenantDomain, TenantConfig
from apps.tenants.serializers import (
    TenantSerializer,
    TenantCreateSerializer,
    TenantUpdateSerializer,
    DomainSerializer,
    TenantConfigSerializer,
)


class TenantViewSet(BaseViewSet):
    """
    租户管理视图集
    """

    queryset = Tenant.objects.all()
    serializer_class = TenantSerializer
    filterset_fields = ['name', 'code', 'status', 'package']
    search_fields = ['name', 'code', 'contact_name']

    def get_serializer_class(self):  # type: ignore
        """根据动作选择序列化器"""
        if self.action == 'create':
            return TenantCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return TenantUpdateSerializer
        return TenantSerializer

    def perform_create(self, serializer):
        """创建租户"""
        domain = serializer.validated_data.pop('domain', None)
        tenant = serializer.save()

        # 创建域名
        if domain:
            TenantDomain.objects.create(
                domain=domain,
                tenant=tenant,
                is_primary=True
            )

    @action(detail=True, methods=['post'])
    def enable(self, request, pk=None):
        """启用租户"""
        tenant = self.get_object()
        tenant.status = 1
        tenant.save(update_fields=['status', 'updated_at'])

        return Response({
            'code': status.HTTP_200_OK,
            'message': 'Tenant enabled',
            'data': TenantSerializer(tenant).data
        })

    @action(detail=True, methods=['post'])
    def disable(self, request, pk=None):
        """禁用租户"""
        tenant = self.get_object()
        tenant.status = 0
        tenant.save(update_fields=['status', 'updated_at'])

        return Response({
            'code': status.HTTP_200_OK,
            'message': 'Tenant disabled',
            'data': TenantSerializer(tenant).data
        })

    @action(detail=True, methods=['get'])
    def config(self, request, pk=None):
        """获取租户配置"""
        tenant = self.get_object()
        config, _ = TenantConfig.objects.get_or_create(tenant=tenant)

        return Response({
            'code': status.HTTP_200_OK,
            'message': 'success',
            'data': TenantConfigSerializer(config).data
        })

    @action(detail=True, methods=['put'])
    def update_config(self, request, pk=None):
        """更新租户配置"""
        tenant = self.get_object()
        config, _ = TenantConfig.objects.get_or_create(tenant=tenant)

        serializer = TenantConfigSerializer(
            config,
            data=request.data,
            partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response({
            'code': status.HTTP_200_OK,
            'message': 'Config updated',
            'data': serializer.data
        })


class DomainViewSet(BaseViewSet):
    """
    域名管理视图集
    """

    queryset = TenantDomain.objects.all()
    serializer_class = DomainSerializer
    filterset_fields = ['domain', 'tenant', 'is_primary']
    search_fields = ['domain']

    @action(detail=True, methods=['post'])
    def set_primary(self, request, pk=None):
        """设置为主域名"""
        domain = self.get_object()

        # 取消其他主域名
        TenantDomain.objects.filter(
            tenant=domain.tenant,
            is_primary=True
        ).update(is_primary=False)

        # 设置当前为主域名
        domain.is_primary = True
        domain.save(update_fields=['is_primary', 'updated_at'])

        return Response({
            'code': status.HTTP_200_OK,
            'message': 'Primary domain set',
            'data': DomainSerializer(domain).data
        })