"""
WeMirr Platform Django - 基础视图
提供通用的 CRUD 视图基类
"""
from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.decorators import action
from django.db.models import Q
from django_filters.rest_framework import DjangoFilterBackend

from apps.core.pagination import StandardPagination
from apps.core.exceptions import BusinessException, DataNotFoundError


class BaseViewSet(viewsets.ModelViewSet):
    """
    基础视图集
    提供标准的 CRUD 操作
    """

    # 分页类
    pagination_class = StandardPagination

    # 过滤后端
    filter_backends = [DjangoFilterBackend]

    # 过滤字段
    filterset_fields = []

    # 搜索字段
    search_fields = []

    # 排序字段
    ordering_fields = ['created_at', 'updated_at']
    ordering = ['-created_at']

    # 只读字段
    readonly_fields = []

    def get_queryset(self):
        """
        获取查询集，默认过滤已删除记录
        """
        queryset = super().get_queryset()

        # 过滤逻辑删除
        if hasattr(queryset.model, 'is_deleted'):
            queryset = queryset.filter(is_deleted=False)

        return queryset

    def perform_create(self, serializer):
        """
        创建时设置创建人
        """
        user = self.request.user if self.request.user.is_authenticated else None
        serializer.save(created_by=user)

    def create(self, request, *args, **kwargs):
        """
        创建记录，返回标准响应格式
        """
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        headers = self.get_success_headers(serializer.data)
        return Response({
            'code': status.HTTP_200_OK,
            'message': '创建成功',
            'data': serializer.data
        }, status=status.HTTP_200_OK, headers=headers)

    def perform_update(self, serializer):
        """
        更新时设置更新人
        """
        user = self.request.user if self.request.user.is_authenticated else None
        serializer.save(updated_by=user)

    def update(self, request, *args, **kwargs):
        """
        更新记录，返回标准响应格式
        """
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)
        return Response({
            'code': status.HTTP_200_OK,
            'message': '更新成功',
            'data': serializer.data
        })

    def perform_destroy(self, instance):
        """
        删除时执行逻辑删除
        """
        if hasattr(instance, 'is_deleted'):
            instance.is_deleted = True
            instance.save(update_fields=['is_deleted', 'updated_at'])
        else:
            instance.delete()

    def destroy(self, request, *args, **kwargs):
        """
        删除记录，返回标准响应格式
        """
        instance = self.get_object()
        self.perform_destroy(instance)
        return Response({
            'code': status.HTTP_200_OK,
            'message': '删除成功',
            'data': None
        })

    @action(detail=False, methods=['post'])
    def page(self, request):
        """
        分页查询（POST 方式）
        适配 fast-crud 的 pageRequest
        """
        queryset = self.filter_queryset(self.get_queryset())

        # 从请求体获取分页参数
        page = request.data.get('page', request.data.get('current', 1))
        page_size = request.data.get('pageSize', request.data.get('size', 20))

        # 分页
        start = (int(page) - 1) * int(page_size)
        end = start + int(page_size)

        total = queryset.count()
        items = queryset[start:end]

        serializer = self.get_serializer(items, many=True)

        return Response({
            'current': int(page),
            'size': int(page_size),
            'total': total,
            'records': serializer.data,
        })

    @action(detail=True, methods=['post'])
    def restore(self, request, pk=None):
        """
        恢复已删除的记录
        """
        instance = self.get_object()
        
        if not hasattr(instance, 'is_deleted'):
            raise BusinessException('该模型不支持恢复操作')
        
        if not instance.is_deleted:
            raise BusinessException('该记录未被删除')
        
        instance.is_deleted = False
        instance.save(update_fields=['is_deleted', 'updated_at'])
        
        return Response({
            'code': status.HTTP_200_OK,
            'message': '恢复成功',
            'data': self.get_serializer(instance).data
        })
    
    @action(detail=False, methods=['get'])
    def deleted(self, request):
        """
        获取已删除的记录
        """
        queryset = self.get_queryset().filter(is_deleted=True)
        page = self.paginate_queryset(queryset)
        
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)


class ReadOnlyViewSet(viewsets.ReadOnlyModelViewSet):
    """
    只读视图集
    仅提供列表和详情查询
    """
    
    pagination_class = StandardPagination
    filter_backends = [DjangoFilterBackend]
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        if hasattr(queryset.model, 'is_deleted'):
            queryset = queryset.filter(is_deleted=False)
        
        return queryset


class TenantAwareViewSet(BaseViewSet):
    """
    租户感知视图集
    自动过滤当前租户的数据
    """

    def get_queryset(self):
        from apps.core.context import get_current_tenant_id

        queryset = super().get_queryset()

        # 获取租户ID
        tenant_id = get_current_tenant_id()
        
        # 如果上下文中没有租户ID，尝试从当前用户获取
        if not tenant_id:
            request = self.request
            if request and hasattr(request, 'user') and request.user.is_authenticated:
                user_tenant_id = getattr(request.user, 'tenant_id', None)
                if user_tenant_id:
                    tenant_id = user_tenant_id

        # 如果有租户ID，过滤数据
        if tenant_id and hasattr(queryset.model, 'tenant_id'):
            queryset = queryset.filter(tenant_id=tenant_id)

        return queryset


class BulkOperationMixin:
    """
    批量操作混入类
    """
    
    @action(detail=False, methods=['post'])
    def bulk_delete(self, request):
        """
        批量删除
        """
        ids = request.data.get('ids', [])
        
        if not ids:
            raise BusinessException('请选择要删除的记录')
        
        queryset = self.get_queryset().filter(id__in=ids)  # type: ignore
        count = queryset.count()
        
        if count == 0:
            raise DataNotFoundError('未找到要删除的记录')
        
        # 执行逻辑删除
        if hasattr(queryset.model, 'is_deleted'):
            queryset.update(is_deleted=True)
        else:
            queryset.delete()
        
        return Response({
            'code': status.HTTP_200_OK,
            'message': f'成功删除 {count} 条记录',
            'data': {'deleted_count': count}
        })
    
    @action(detail=False, methods=['post'])
    def bulk_update(self, request):
        """
        批量更新
        """
        ids = request.data.get('ids', [])
        update_data = request.data.get('data', {})
        
        if not ids:
            raise BusinessException('请选择要更新的记录')
        
        if not update_data:
            raise BusinessException('请提供更新数据')
        
        queryset = self.get_queryset().filter(id__in=ids)  # type: ignore
        count = queryset.count()
        
        if count == 0:
            raise DataNotFoundError('未找到要更新的记录')
        
        # 过滤只读字段
        for field in getattr(self, 'readonly_fields', []):
            update_data.pop(field, None)
        
        queryset.update(**update_data)
        
        return Response({
            'code': status.HTTP_200_OK,
            'message': f'成功更新 {count} 条记录',
            'data': {'updated_count': count}
        })