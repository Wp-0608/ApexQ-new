"""
客户管理模块 - 过滤器
"""
import django_filters
from django.db.models import Q, F

from .models import Customer, CustomerContact, ChatLog, FollowUp


class CustomerFilter(django_filters.FilterSet):
    """客户过滤器"""

    # 精确匹配
    customer_type = django_filters.CharFilter(field_name='customer_type')
    status = django_filters.CharFilter(field_name='status')
    customer_level = django_filters.CharFilter(field_name='customer_level')
    payment_method = django_filters.CharFilter(field_name='payment_method')
    credit_period = django_filters.CharFilter(field_name='credit_period')

    # 模糊匹配
    customer_name = django_filters.CharFilter(
        field_name='customer_name',
        lookup_expr='icontains'
    )
    contact_person = django_filters.CharFilter(
        field_name='contact_person',
        lookup_expr='icontains'
    )
    company_name = django_filters.CharFilter(
        field_name='company_name',
        lookup_expr='icontains'
    )

    # 地区筛选
    province = django_filters.CharFilter(field_name='province')
    city = django_filters.CharFilter(field_name='city')
    district = django_filters.CharFilter(field_name='district')

    # 数值范围
    credit_limit_min = django_filters.NumberFilter(
        field_name='credit_limit',
        lookup_expr='gte'
    )
    credit_limit_max = django_filters.NumberFilter(
        field_name='credit_limit',
        lookup_expr='lte'
    )
    current_debt_min = django_filters.NumberFilter(
        field_name='current_debt',
        lookup_expr='gte'
    )
    current_debt_max = django_filters.NumberFilter(
        field_name='current_debt',
        lookup_expr='lte'
    )
    total_amount_min = django_filters.NumberFilter(
        field_name='total_amount',
        lookup_expr='gte'
    )
    total_amount_max = django_filters.NumberFilter(
        field_name='total_amount',
        lookup_expr='lte'
    )

    # 日期范围
    created_at_start = django_filters.DateTimeFilter(
        field_name='created_at',
        lookup_expr='gte'
    )
    created_at_end = django_filters.DateTimeFilter(
        field_name='created_at',
        lookup_expr='lte'
    )

    # 是否逾期
    is_overdue = django_filters.BooleanFilter(method='filter_is_overdue')

    def filter_is_overdue(self, queryset, name, value):
        """筛选逾期客户"""
        if value:
            return queryset.filter(current_debt__gt=F('credit_limit'))
        return queryset.filter(current_debt__lte=F('credit_limit'))

    # 标签筛选
    tags = django_filters.CharFilter(method='filter_tags')

    def filter_tags(self, queryset, name, value):
        """筛选包含指定标签的客户"""
        if value:
            tags = value.split(',')
            return queryset.filter(customer_tags__contains=tags)
        return queryset

    # 综合搜索
    keyword = django_filters.CharFilter(method='filter_keyword')

    def filter_keyword(self, queryset, name, value):
        """综合关键词搜索"""
        if value:
            return queryset.filter(
                Q(customer_code__icontains=value) |
                Q(customer_name__icontains=value) |
                Q(contact_person__icontains=value) |
                Q(phone__icontains=value) |
                Q(mobile__icontains=value) |
                Q(company_name__icontains=value)
            )
        return queryset

    class Meta:
        model = Customer
        fields = [
            'customer_type', 'status', 'customer_level',
            'payment_method', 'credit_period',
            'province', 'city', 'district',
        ]


class CustomerContactFilter(django_filters.FilterSet):
    """客户联系人过滤器"""

    customer = django_filters.NumberFilter(field_name='customer__id')
    is_primary = django_filters.BooleanFilter(field_name='is_primary')
    contact_name = django_filters.CharFilter(
        field_name='contact_name',
        lookup_expr='icontains'
    )

    class Meta:
        model = CustomerContact
        fields = ['customer', 'is_primary']


class ChatLogFilter(django_filters.FilterSet):
    """沟通记录过滤器"""

    customer = django_filters.NumberFilter(field_name='customer__id')
    chat_type = django_filters.CharFilter(field_name='chat_type')
    is_important = django_filters.BooleanFilter(field_name='is_important')

    # 日期范围
    chat_date_start = django_filters.DateTimeFilter(
        field_name='chat_date',
        lookup_expr='gte'
    )
    chat_date_end = django_filters.DateTimeFilter(
        field_name='chat_date',
        lookup_expr='lte'
    )

    class Meta:
        model = ChatLog
        fields = ['customer', 'chat_type', 'is_important']


class FollowUpFilter(django_filters.FilterSet):
    """跟进记录过滤器"""

    customer = django_filters.NumberFilter(field_name='customer__id')
    status = django_filters.CharFilter(field_name='status')
    follow_type = django_filters.CharFilter(field_name='follow_type')

    # 日期范围
    follow_date_start = django_filters.DateTimeFilter(
        field_name='follow_date',
        lookup_expr='gte'
    )
    follow_date_end = django_filters.DateTimeFilter(
        field_name='follow_date',
        lookup_expr='lte'
    )
    next_follow_date_start = django_filters.DateFilter(
        field_name='next_follow_date',
        lookup_expr='gte'
    )
    next_follow_date_end = django_filters.DateFilter(
        field_name='next_follow_date',
        lookup_expr='lte'
    )

    class Meta:
        model = FollowUp
        fields = ['customer', 'status', 'follow_type']