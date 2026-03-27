"""
WeMirr Platform Django - 系统管理视图
"""
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from django.db.models import Q

from apps.core.views import BaseViewSet, TenantAwareViewSet
from apps.core.exceptions import BusinessException
from apps.system.models import (
    DictType, DictData, OperationLog, LoginLog, SystemConfig, Notice
)
from apps.system.serializers import (
    DictTypeSerializer, DictDataSerializer, DictDataBriefSerializer,
    OperationLogSerializer, LoginLogSerializer,
    SystemConfigSerializer, NoticeSerializer
)


class DictTypeViewSet(TenantAwareViewSet):
    """
    字典类型视图集
    """
    
    queryset = DictType.objects.all()
    serializer_class = DictTypeSerializer
    filterset_fields = ['name', 'code', 'status']
    search_fields = ['name', 'code', 'description']
    
    @action(detail=True, methods=['get'])
    def data(self, request, pk=None):
        """获取字典类型下的字典数据"""
        dict_type = self.get_object()
        data = DictData.objects.filter(dict_type=dict_type, status=1)
        
        return Response({
            'code': status.HTTP_200_OK,
            'message': 'success',
            'data': DictDataBriefSerializer(data, many=True).data
        })


class DictDataViewSet(TenantAwareViewSet):
    """
    字典数据视图集
    """
    
    queryset = DictData.objects.all()
    serializer_class = DictDataSerializer
    filterset_fields = ['dict_type', 'label', 'value', 'status']
    search_fields = ['label', 'value']
    
    @action(detail=False, methods=['get'], permission_classes=[AllowAny])
    def by_code(self, request):
        """根据字典编码获取字典数据"""
        code = request.query_params.get('code')
        
        if not code:
            raise BusinessException('请提供字典编码')
        
        try:
            dict_type = DictType.objects.get(code=code, status=1)
        except DictType.DoesNotExist:
            raise BusinessException('字典类型不存在')
        
        data = DictData.objects.filter(dict_type=dict_type, status=1)
        
        return Response({
            'code': status.HTTP_200_OK,
            'message': 'success',
            'data': DictDataBriefSerializer(data, many=True).data
        })


class OperationLogViewSet(TenantAwareViewSet):
    """
    操作日志视图集
    """
    
    queryset = OperationLog.objects.all()
    serializer_class = OperationLogSerializer
    filterset_fields = ['module', 'title', 'method', 'user', 'status_code', 'business_type']
    search_fields = ['title', 'username', 'path']
    
    @action(detail=False, methods=['post'])
    def clean(self, request):
        """清空日志"""
        days = request.data.get('days', 30)
        
        from django.utils import timezone
        from datetime import timedelta
        
        cutoff_date = timezone.now() - timedelta(days=days)
        count, _ = OperationLog.objects.filter(created_at__lt=cutoff_date).delete()
        
        return Response({
            'code': status.HTTP_200_OK,
            'message': f'已清理 {count} 条日志',
            'data': {'deleted_count': count}
        })


class LoginLogViewSet(TenantAwareViewSet):
    """
    登录日志视图集
    """
    
    queryset = LoginLog.objects.all()
    serializer_class = LoginLogSerializer
    filterset_fields = ['username', 'login_type', 'status', 'ip']
    search_fields = ['username', 'ip', 'location']
    
    @action(detail=False, methods=['post'])
    def clean(self, request):
        """清空日志"""
        days = request.data.get('days', 30)
        
        from django.utils import timezone
        from datetime import timedelta
        
        cutoff_date = timezone.now() - timedelta(days=days)
        count, _ = LoginLog.objects.filter(created_at__lt=cutoff_date).delete()
        
        return Response({
            'code': status.HTTP_200_OK,
            'message': f'已清理 {count} 条日志',
            'data': {'deleted_count': count}
        })


class SystemConfigViewSet(TenantAwareViewSet):
    """
    系统配置视图集
    """
    
    queryset = SystemConfig.objects.all()
    serializer_class = SystemConfigSerializer
    filterset_fields = ['name', 'code', 'config_type', 'status']
    search_fields = ['name', 'code', 'description']
    
    @action(detail=False, methods=['get'], permission_classes=[AllowAny])
    def by_code(self, request):
        """根据配置编码获取配置值"""
        code = request.query_params.get('code')
        
        if not code:
            raise BusinessException('请提供配置编码')
        
        try:
            config = SystemConfig.objects.get(code=code, status=1)
        except SystemConfig.DoesNotExist:
            raise BusinessException('配置不存在')
        
        return Response({
            'code': status.HTTP_200_OK,
            'message': 'success',
            'data': {
                'code': config.code,
                'value': config.value,
                'config_type': config.config_type,
            }
        })


class NoticeViewSet(TenantAwareViewSet):
    """
    系统公告视图集
    """
    
    queryset = Notice.objects.all()
    serializer_class = NoticeSerializer
    filterset_fields = ['title', 'notice_type', 'status', 'publisher']
    search_fields = ['title', 'content']