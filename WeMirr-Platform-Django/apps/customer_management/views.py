"""
客户管理模块 - 视图集
复用现有系统 BaseViewSet 和 TenantAwareViewSet
"""
import time

from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Q, Count, Sum
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter

from apps.core.views.base import TenantAwareViewSet, BulkOperationMixin
from .models import Customer, CustomerContact, ChatLog, FollowUp, CustomerTag
from .serializers import (
    CustomerListSerializer,
    CustomerDetailSerializer,
    CustomerBriefSerializer,
    CustomerContactSerializer,
    ChatLogSerializer,
    FollowUpSerializer,
    CustomerTagSerializer,
)
from .filters import CustomerFilter


class CustomerViewSet(TenantAwareViewSet, BulkOperationMixin):
    """
    客户管理视图集
    复用 TenantAwareViewSet 实现多租户数据隔离
    """

    queryset = Customer.objects.select_related(
        'created_by', 'updated_by'
    ).prefetch_related('contacts').all()

    serializer_class = CustomerDetailSerializer
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = CustomerFilter
    search_fields = [
        'customer_code', 'customer_name', 'contact_person',
        'phone', 'mobile', 'company_name'
    ]
    ordering_fields = [
        'created_at', 'customer_code', 'customer_name',
        'total_amount', 'current_debt', 'credit_limit'
    ]
    ordering = ['-created_at']

    def get_serializer_class(self):  # type: ignore
        """根据动作选择序列化器"""
        if self.action in ['list', 'page']:
            return CustomerListSerializer
        elif self.action in ['brief', 'select']:
            return CustomerBriefSerializer
        return CustomerDetailSerializer

    @action(detail=False, methods=['post'])
    def page(self, request):
        """分页查询（POST 方式）"""
        queryset = self.filter_queryset(self.get_queryset())

        # 从请求体获取分页参数
        page = request.data.get('page', 1)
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

    @action(detail=False, methods=['get'])
    def statistics(self, request):
        """获取客户统计数据"""
        queryset = self.filter_queryset(self.get_queryset())

        data = {
            'total_count': queryset.count(),
            'by_type': list(queryset.values('customer_type').annotate(
                count=Count('id')
            ).order_by('customer_type')),
            'by_level': list(queryset.values('customer_level').annotate(
                count=Count('id'),
                total_amount=Sum('total_amount')
            ).order_by('customer_level')),
            'by_status': list(queryset.values('status').annotate(
                count=Count('id')
            ).order_by('status')),
            'total_debt': queryset.aggregate(
                total=Sum('current_debt')
            )['total'] or 0,
            'total_credit': queryset.aggregate(
                total=Sum('credit_limit')
            )['total'] or 0,
        }

        return Response(data)

    @action(detail=False, methods=['get'])
    def select(self, request):
        """获取客户选择列表（用于下拉框）"""
        queryset = self.filter_queryset(self.get_queryset())
        queryset = queryset.filter(status='active')[:100]

        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['get', 'post'])
    def contacts(self, request, pk=None):
        """客户联系人管理"""
        customer = self.get_object()

        if request.method == 'GET':
            contacts = customer.contacts.all()
            serializer = CustomerContactSerializer(contacts, many=True)
            return Response({
                'code': status.HTTP_200_OK,
                'message': 'success',
                'data': serializer.data,
                'timestamp': int(time.time() * 1000)
            })

        elif request.method == 'POST':
            serializer = CustomerContactSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            serializer.save(customer=customer)
            return Response({
                'code': status.HTTP_200_OK,
                'message': 'created',
                'data': serializer.data,
                'timestamp': int(time.time() * 1000)
            }, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['get', 'post'])
    def chat_logs(self, request, pk=None):
        """沟通记录管理"""
        customer = self.get_object()

        if request.method == 'GET':
            chat_logs = customer.chat_logs.all()
            serializer = ChatLogSerializer(chat_logs, many=True)
            return Response({
                'code': status.HTTP_200_OK,
                'message': 'success',
                'data': serializer.data,
                'timestamp': int(time.time() * 1000)
            })

        elif request.method == 'POST':
            serializer = ChatLogSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            serializer.save(customer=customer, operator=request.user)
            return Response({
                'code': status.HTTP_200_OK,
                'message': 'created',
                'data': serializer.data,
                'timestamp': int(time.time() * 1000)
            }, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['get', 'post'])
    def follow_ups(self, request, pk=None):
        """跟进记录管理"""
        customer = self.get_object()

        if request.method == 'GET':
            follow_ups = customer.follow_ups.all()
            serializer = FollowUpSerializer(follow_ups, many=True)
            return Response({
                'code': status.HTTP_200_OK,
                'message': 'success',
                'data': serializer.data,
                'timestamp': int(time.time() * 1000)
            })

        elif request.method == 'POST':
            serializer = FollowUpSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            serializer.save(customer=customer, operator=request.user)
            return Response({
                'code': status.HTTP_200_OK,
                'message': 'created',
                'data': serializer.data,
                'timestamp': int(time.time() * 1000)
            }, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def update_debt(self, request, pk=None):
        """更新客户欠款（供其他模块调用）"""
        customer = self.get_object()
        amount = request.data.get('amount', 0)

        customer.current_debt += amount
        customer.save(update_fields=['current_debt', 'updated_at'])

        return Response({
            'code': status.HTTP_200_OK,
            'message': '欠款更新成功',
            'data': {
                'current_debt': customer.current_debt,
                'available_credit': customer.available_credit
            }
        })


class CustomerContactViewSet(TenantAwareViewSet):
    """客户联系人视图集"""

    queryset = CustomerContact.objects.select_related(
        'customer', 'created_by'
    ).all()
    serializer_class = CustomerContactSerializer
    filterset_fields = ['customer', 'is_primary']
    search_fields = ['contact_name', 'mobile', 'email']
    ordering = ['-is_primary', '-id']

    @action(detail=True, methods=['post'])
    def set_primary(self, request, pk=None):
        """设置为主联系人"""
        contact = self.get_object()

        # 取消其他主联系人
        CustomerContact.objects.filter(
            customer=contact.customer,
            is_primary=True
        ).update(is_primary=False)

        # 设置当前为主联系人
        contact.is_primary = True
        contact.save(update_fields=['is_primary', 'updated_at'])

        return Response({
            'code': status.HTTP_200_OK,
            'message': '设置成功'
        })


class ChatLogViewSet(TenantAwareViewSet):
    """沟通记录视图集"""

    queryset = ChatLog.objects.select_related(
        'customer', 'operator'
    ).all()
    serializer_class = ChatLogSerializer
    filterset_fields = ['customer', 'chat_type', 'is_important']
    search_fields = ['content']
    ordering = ['-chat_date']


class FollowUpViewSet(TenantAwareViewSet):
    """跟进记录视图集"""

    queryset = FollowUp.objects.select_related(
        'customer', 'operator'
    ).all()
    serializer_class = FollowUpSerializer
    filterset_fields = ['customer', 'status', 'follow_type']
    search_fields = ['follow_result', 'remarks']
    ordering = ['-follow_date']

    @action(detail=True, methods=['post'])
    def complete(self, request, pk=None):
        """完成跟进"""
        follow_up = self.get_object()
        follow_up.status = 'completed'
        follow_up.follow_result = request.data.get('follow_result', '')
        follow_up.save(update_fields=['status', 'follow_result', 'updated_at'])

        return Response({
            'code': status.HTTP_200_OK,
            'message': '跟进已完成'
        })


class CustomerTagViewSet(TenantAwareViewSet):
    """客户标签视图集"""

    queryset = CustomerTag.objects.all()
    serializer_class = CustomerTagSerializer
    pagination_class = None  # 标签不分页
    search_fields = ['name']
    ordering = ['-count', '-id']