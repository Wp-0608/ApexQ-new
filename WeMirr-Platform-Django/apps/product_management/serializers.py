"""
产品管理模块 - 序列化器
复用现有系统基础序列化器
"""
from rest_framework import serializers

from apps.core.serializers.base import BaseModelSerializer, TenantAwareSerializer
from .models import (
    ProductCategory,
    ProductUnit,
    Product,
    ProductSpecification,
    ProductPrice,
    Stock,
    ProductImage,
)


class ProductCategorySerializer(TenantAwareSerializer):
    """产品分类序列化器"""

    parent_name = serializers.CharField(
        source='parent.name',
        read_only=True,
        allow_null=True
    )
    children = serializers.SerializerMethodField()

    class Meta(TenantAwareSerializer.Meta):
        model = ProductCategory
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at', 'tenant_id']

    def get_children(self, obj):
        children = obj.children.filter(is_deleted=False)
        return ProductCategorySerializer(children, many=True).data


class ProductCategoryTreeSerializer(serializers.Serializer):
    """产品分类树形序列化器"""

    id = serializers.IntegerField()
    name = serializers.CharField()
    code = serializers.CharField()
    parent_id = serializers.IntegerField(allow_null=True)
    children = serializers.SerializerMethodField()

    def get_children(self, obj):
        children = getattr(obj, 'children', [])
        if children:
            return ProductCategoryTreeSerializer(children, many=True).data
        return []


class ProductUnitSerializer(BaseModelSerializer):
    """产品单位序列化器"""

    class Meta(BaseModelSerializer.Meta):
        model = ProductUnit
        fields = '__all__'


class ProductImageSerializer(BaseModelSerializer):
    """产品图片序列化器"""

    class Meta(BaseModelSerializer.Meta):
        model = ProductImage
        fields = '__all__'
        read_only_fields = ['product', 'id', 'created_at', 'updated_at']


class ProductSpecificationSerializer(BaseModelSerializer):
    """产品规格序列化器"""

    status_display = serializers.CharField(
        source='get_status_display',
        read_only=True
    )

    class Meta(BaseModelSerializer.Meta):
        model = ProductSpecification
        fields = '__all__'
        read_only_fields = ['product', 'id', 'created_at', 'updated_at']


class ProductSpecificationBriefSerializer(BaseModelSerializer):
    """产品规格简要序列化器"""

    class Meta(BaseModelSerializer.Meta):
        model = ProductSpecification
        fields = [
            'id', 'spec_code', 'spec_name', 
            'length', 'width', 'thickness', 'dimension_unit',
            'unit_price', 'sale_price', 'cost_price',
            'stock_qty', 'status', 'process_notes'
        ]


class ProductListSerializer(TenantAwareSerializer):
    """产品列表序列化器"""

    status_display = serializers.CharField(
        source='get_status_display',
        read_only=True
    )
    category_name = serializers.CharField(
        source='category.name',
        read_only=True,
        allow_null=True
    )
    unit_name = serializers.CharField(
        source='unit.name',
        read_only=True,
        allow_null=True
    )
    supplier_name = serializers.CharField(
        source='supplier.customer_name',
        read_only=True,
        allow_null=True
    )
    is_low_stock = serializers.BooleanField(read_only=True)
    is_overstock = serializers.BooleanField(read_only=True)

    specifications = ProductSpecificationBriefSerializer(many=True, read_only=True)
    images = ProductImageSerializer(many=True, read_only=True, source='product_images')

    class Meta(TenantAwareSerializer.Meta):
        model = Product
        fields = [
            'id', 'product_name', 'product_short_name',
            'category', 'category_name', 'tags',
            'unit', 'unit_name', 'cost_price', 'sale_price', 'min_price',
            'max_price', 'stock_qty', 'min_stock_qty', 'max_stock_qty',
            'status', 'status_display', 'supplier', 'supplier_name',
            'main_image', 'is_low_stock', 'is_overstock', 'tenant_id',
            'created_at', 'specifications', 'images'
        ]


class ProductDetailSerializer(TenantAwareSerializer):
    """产品详情序列化器"""

    status_display = serializers.CharField(
        source='get_status_display',
        read_only=True
    )
    category_name = serializers.CharField(
        source='category.name',
        read_only=True,
        allow_null=True
    )
    unit_name = serializers.CharField(
        source='unit.name',
        read_only=True,
        allow_null=True
    )
    supplier_name = serializers.CharField(
        source='supplier.customer_name',
        read_only=True,
        allow_null=True
    )
    is_low_stock = serializers.BooleanField(read_only=True)
    is_overstock = serializers.BooleanField(read_only=True)

    # 关联数据
    specifications = ProductSpecificationBriefSerializer(many=True, read_only=True)
    images = ProductImageSerializer(many=True, read_only=True, source='product_images')

    class Meta(TenantAwareSerializer.Meta):
        model = Product
        fields = '__all__'
        read_only_fields = [
            'id', 'created_at', 'updated_at', 'created_by', 'updated_by',
            'tenant_id'
        ]


class ProductBriefSerializer(TenantAwareSerializer):
    """产品简要序列化器"""

    category_name = serializers.CharField(
        source='category.name',
        read_only=True,
        allow_null=True
    )
    unit_name = serializers.CharField(
        source='unit.name',
        read_only=True,
        allow_null=True
    )

    class Meta(TenantAwareSerializer.Meta):
        model = Product
        fields = [
            'id', 'product_name', 'tags',
            'sale_price', 'stock_qty', 'unit', 'unit_name',
            'category', 'category_name', 'main_image', 'status', 'tenant_id'
        ]


class ProductPriceSerializer(BaseModelSerializer):
    """产品价格序列化器"""

    price_type_display = serializers.CharField(
        source='get_price_type_display',
        read_only=True
    )
    product_name = serializers.CharField(
        source='product.product_name',
        read_only=True
    )
    spec_name = serializers.CharField(
        source='specification.spec_name',
        read_only=True,
        allow_null=True
    )

    class Meta(BaseModelSerializer.Meta):
        model = ProductPrice
        fields = '__all__'
        read_only_fields = ['product', 'id', 'created_at', 'updated_at']


class StockSerializer(BaseModelSerializer):
    """库存记录序列化器"""

    stock_type_display = serializers.CharField(
        source='get_stock_type_display',
        read_only=True
    )
    product_name = serializers.CharField(
        source='product.product_name',
        read_only=True
    )
    product_id_display = serializers.IntegerField(
        source='product.id',
        read_only=True
    )
    spec_name = serializers.CharField(
        source='specification.spec_name',
        read_only=True,
        allow_null=True
    )
    operator_name = serializers.CharField(
        source='operator.username',
        read_only=True,
        allow_null=True
    )

    class Meta(BaseModelSerializer.Meta):
        model = Stock
        fields = '__all__'
        read_only_fields = ['product', 'operator', 'id', 'created_at', 'updated_at']


class StockCreateSerializer(BaseModelSerializer):
    """库存创建序列化器"""

    class Meta(BaseModelSerializer.Meta):
        model = Stock
        fields = [
            'product', 'specification', 'stock_type', 'quantity',
            'warehouse', 'batch_no', 'related_order', 'remarks'
        ]


class ProductStatisticsSerializer(serializers.Serializer):
    """产品统计序列化器"""

    total_count = serializers.IntegerField()
    by_status = serializers.ListField()
    by_category = serializers.ListField()
    low_stock_count = serializers.IntegerField()
    overstock_count = serializers.IntegerField()
    total_stock_value = serializers.DecimalField(max_digits=15, decimal_places=2)