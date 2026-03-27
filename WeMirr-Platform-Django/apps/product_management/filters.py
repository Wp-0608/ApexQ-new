"""
产品管理模块 - 过滤器
"""
import django_filters
from django.db.models import Q, F

from .models import Product, Stock


class ProductFilter(django_filters.FilterSet):
    """产品过滤器"""

    # 精确匹配
    status = django_filters.CharFilter(field_name='status')
    category = django_filters.NumberFilter(field_name='category__id')
    unit = django_filters.NumberFilter(field_name='unit__id')
    supplier = django_filters.NumberFilter(field_name='supplier__id')

    # 模糊匹配
    product_name = django_filters.CharFilter(
        field_name='product_name',
        lookup_expr='icontains'
    )

    # 价格范围
    cost_price_min = django_filters.NumberFilter(
        field_name='cost_price',
        lookup_expr='gte'
    )
    cost_price_max = django_filters.NumberFilter(
        field_name='cost_price',
        lookup_expr='lte'
    )
    sale_price_min = django_filters.NumberFilter(
        field_name='sale_price',
        lookup_expr='gte'
    )
    sale_price_max = django_filters.NumberFilter(
        field_name='sale_price',
        lookup_expr='lte'
    )

    # 库存范围
    stock_qty_min = django_filters.NumberFilter(
        field_name='stock_qty',
        lookup_expr='gte'
    )
    stock_qty_max = django_filters.NumberFilter(
        field_name='stock_qty',
        lookup_expr='lte'
    )

    # 库存状态
    is_low_stock = django_filters.BooleanFilter(method='filter_is_low_stock')
    is_overstock = django_filters.BooleanFilter(method='filter_is_overstock')

    def filter_is_low_stock(self, queryset, name, value):
        """筛选库存不足的产品"""
        if value:
            return queryset.filter(stock_qty__lt=F('min_stock_qty'))
        return queryset.filter(stock_qty__gte=F('min_stock_qty'))

    def filter_is_overstock(self, queryset, name, value):
        """筛选库存过剩的产品"""
        if value:
            return queryset.filter(
                stock_qty__gt=F('max_stock_qty'),
                max_stock_qty__gt=0
            )
        return queryset.exclude(
            stock_qty__gt=F('max_stock_qty'),
            max_stock_qty__gt=0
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

    # 综合搜索
    keyword = django_filters.CharFilter(method='filter_keyword')

    def filter_keyword(self, queryset, name, value):
        """综合关键词搜索"""
        if value:
            return queryset.filter(
                Q(product_name__icontains=value) |
                Q(product_short_name__icontains=value)
            )
        return queryset

    class Meta:
        model = Product
        fields = ['status', 'category', 'unit', 'supplier']


class StockFilter(django_filters.FilterSet):
    """库存记录过滤器"""

    product = django_filters.NumberFilter(field_name='product__id')
    specification = django_filters.NumberFilter(field_name='specification__id')
    stock_type = django_filters.CharFilter(field_name='stock_type')
    warehouse = django_filters.CharFilter(
        field_name='warehouse',
        lookup_expr='icontains'
    )
    batch_no = django_filters.CharFilter(
        field_name='batch_no',
        lookup_expr='icontains'
    )
    related_order = django_filters.CharFilter(
        field_name='related_order',
        lookup_expr='icontains'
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

    class Meta:
        model = Stock
        fields = ['product', 'specification', 'stock_type', 'warehouse']