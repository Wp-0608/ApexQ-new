"""
生产订单管理模块 - 过滤器
"""
import django_filters
from django.db.models import Q

from .models import ProductionOrder


class ProductionOrderFilter(django_filters.FilterSet):
    """生产订单过滤器"""

    # 精确匹配
    status = django_filters.CharFilter(field_name='status')
    priority = django_filters.CharFilter(field_name='priority')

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
    planned_start_date_start = django_filters.DateFilter(
        field_name='planned_start_date',
        lookup_expr='gte'
    )
    planned_start_date_end = django_filters.DateFilter(
        field_name='planned_start_date',
        lookup_expr='lte'
    )
    planned_end_date_start = django_filters.DateFilter(
        field_name='planned_end_date',
        lookup_expr='gte'
    )
    planned_end_date_end = django_filters.DateFilter(
        field_name='planned_end_date',
        lookup_expr='lte'
    )

    # 综合搜索
    keyword = django_filters.CharFilter(method='filter_keyword')

    def filter_keyword(self, queryset, name, value):
        """综合关键词搜索"""
        if value:
            return queryset.filter(
                Q(order_no__icontains=value) |
                Q(remarks__icontains=value)
            )
        return queryset

    class Meta:
        model = ProductionOrder
        fields = ['status', 'priority']