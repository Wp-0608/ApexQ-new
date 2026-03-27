"""
销售订单管理模块 - 过滤器
"""
import django_filters
from django.db.models import Q, F

from .models import SalesOrder


class SalesOrderFilter(django_filters.FilterSet):
    """销售订单过滤器"""

    # 精确匹配
    status = django_filters.CharFilter(field_name='status')
    customer = django_filters.NumberFilter(field_name='customer__id')
    sales_person = django_filters.NumberFilter(field_name='sales_person__id')

    # 模糊匹配
    order_no = django_filters.CharFilter(
        field_name='order_no',
        lookup_expr='icontains'
    )

    # 日期范围
    order_date_start = django_filters.DateFilter(
        field_name='order_date',
        lookup_expr='gte'
    )
    order_date_end = django_filters.DateFilter(
        field_name='order_date',
        lookup_expr='lte'
    )
    delivery_date_start = django_filters.DateFilter(
        field_name='delivery_date',
        lookup_expr='gte'
    )
    delivery_date_end = django_filters.DateFilter(
        field_name='delivery_date',
        lookup_expr='lte'
    )

    # 金额范围
    total_amount_min = django_filters.NumberFilter(
        field_name='total_amount',
        lookup_expr='gte'
    )
    total_amount_max = django_filters.NumberFilter(
        field_name='total_amount',
        lookup_expr='lte'
    )

    # 付款状态
    is_paid = django_filters.BooleanFilter(method='filter_is_paid')

    def filter_is_paid(self, queryset, name, value):
        """筛选付款状态"""
        if value:
            return queryset.filter(paid_amount__gte=F('total_amount'))
        return queryset.filter(paid_amount__lt=F('total_amount'))

    # 综合搜索
    keyword = django_filters.CharFilter(method='filter_keyword')

    def filter_keyword(self, queryset, name, value):
        """综合关键词搜索"""
        if value:
            return queryset.filter(
                Q(order_no__icontains=value) |
                Q(customer__customer_name__icontains=value) |
                Q(remarks__icontains=value)
            )
        return queryset

    class Meta:
        model = SalesOrder
        fields = ['status', 'customer', 'sales_person']