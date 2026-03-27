"""
生产订单管理模块 - 序列化器
"""
from django.db.models import Sum
from rest_framework import serializers

from apps.core.serializers.base import BaseModelSerializer, TenantAwareSerializer
from .models import (
    ProductionOrder,
    ProductionOrderItem,
    ProductionProgressLog,
    QualityCheck,
    MaterialUsage,
    ProductionMaterial,
    ProductionItemMaterial,
)


class ProductionOrderItemSerializer(BaseModelSerializer):
    """生产订单明细序列化器"""

    completion_rate = serializers.DecimalField(
        max_digits=5,
        decimal_places=2,
        read_only=True
    )
    qualification_rate = serializers.DecimalField(
        max_digits=5,
        decimal_places=2,
        read_only=True
    )
    # 产品图片
    product_image = serializers.SerializerMethodField()
    stock_qty = serializers.SerializerMethodField()
    # 工序进度（用于前端显示）
    process_progress = serializers.SerializerMethodField()

    class Meta(BaseModelSerializer.Meta):
        model = ProductionOrderItem
        fields = '__all__'
        read_only_fields = ['production_order', 'completed_qty', 'qualified_qty', 'defective_qty', 'id', 'created_at', 'updated_at']

    def get_product_image(self, obj):
        if obj.product:
            return obj.product.main_image
        return None

    def get_stock_qty(self, obj):
        if obj.product:
            return obj.product.stock_qty or 0
        return 0

    def get_process_progress(self, obj):
        """返回工序进度详情"""
        # 如果有详细进度，返回详细进度
        if obj.process_progress_detail:
            return obj.process_progress_detail
        # 否则返回默认值
        return {
            'typeset': 'wait',
            'carve': 'wait',
            'polish': 'wait',
            'paint': 'wait',
            'quality': 'wait',
            'packaging': 'wait',
        }


class ProductionProgressLogSerializer(BaseModelSerializer):
    """生产进度日志序列化器"""

    operator_name = serializers.CharField(
        source='operator.username',
        read_only=True,
        allow_null=True
    )

    class Meta(BaseModelSerializer.Meta):
        model = ProductionProgressLog
        fields = '__all__'
        read_only_fields = ['production_order', 'operator', 'id', 'created_at', 'updated_at']


class QualityCheckSerializer(BaseModelSerializer):
    """质量检查记录序列化器"""

    result_display = serializers.CharField(
        source='get_result_display',
        read_only=True
    )
    qualification_rate = serializers.DecimalField(
        max_digits=5,
        decimal_places=2,
        read_only=True
    )
    inspector_name = serializers.CharField(
        source='inspector.username',
        read_only=True,
        allow_null=True
    )

    class Meta(BaseModelSerializer.Meta):
        model = QualityCheck
        fields = '__all__'
        read_only_fields = ['production_order', 'inspector', 'id', 'created_at', 'updated_at']


class MaterialUsageSerializer(BaseModelSerializer):
    """物料使用记录序列化器"""

    usage_variance = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        read_only=True
    )
    operator_name = serializers.CharField(
        source='operator.username',
        read_only=True,
        allow_null=True
    )

    class Meta(BaseModelSerializer.Meta):
        model = MaterialUsage
        fields = '__all__'
        read_only_fields = ['production_order', 'operator', 'id', 'created_at', 'updated_at']


class ProductionOrderListSerializer(TenantAwareSerializer):
    """生产订单列表序列化器"""

    status_display = serializers.CharField(
        source='get_status_display',
        read_only=True
    )
    priority_display = serializers.CharField(
        source='get_priority_display',
        read_only=True
    )
    approved_by_name = serializers.CharField(
        source='approved_by.username',
        read_only=True,
        allow_null=True
    )
    item_count = serializers.SerializerMethodField()
    # 产品信息（取第一个明细）
    product_id = serializers.SerializerMethodField()
    product_name = serializers.SerializerMethodField()
    product_code = serializers.SerializerMethodField()
    product_image = serializers.SerializerMethodField()
    planned_quantity = serializers.SerializerMethodField()
    completed_quantity = serializers.SerializerMethodField()
    # 明细数据
    items = ProductionOrderItemSerializer(many=True, read_only=True)

    class Meta(TenantAwareSerializer.Meta):
        model = ProductionOrder
        fields = [
            'id', 'order_no', 'order_date', 'planned_start_date', 'planned_end_date',
            'actual_start_date', 'actual_end_date', 'status', 'status_display',
            'priority', 'priority_display', 'approved_by', 'approved_by_name',
            'approved_at', 'tenant_id', 'created_at', 'item_count',
            'product_id', 'product_name', 'product_code', 'product_image',
            'planned_quantity', 'completed_quantity', 'sales_order_id',
            'items'  # 添加明细数据
        ]

    def get_item_count(self, obj):
        return obj.items.count()

    def get_product_id(self, obj):
        first_item = obj.items.first()
        return first_item.product_id if first_item else None

    def get_product_name(self, obj):
        first_item = obj.items.first()
        return first_item.product_name if first_item else ''

    def get_product_code(self, obj):
        first_item = obj.items.first()
        return first_item.product_code if first_item else ''

    def get_product_image(self, obj):
        first_item = obj.items.first()
        if first_item:
            # 优先从产品外键获取图片
            if first_item.product and first_item.product.main_image:
                return first_item.product.main_image
        return None

    def get_planned_quantity(self, obj):
        return obj.items.aggregate(total=Sum('planned_qty'))['total'] or 0

    def get_completed_quantity(self, obj):
        return obj.items.aggregate(total=Sum('completed_qty'))['total'] or 0


class ProductionOrderDetailSerializer(TenantAwareSerializer):
    """生产订单详情序列化器"""

    status_display = serializers.CharField(
        source='get_status_display',
        read_only=True
    )
    priority_display = serializers.CharField(
        source='get_priority_display',
        read_only=True
    )
    approved_by_name = serializers.CharField(
        source='approved_by.username',
        read_only=True,
        allow_null=True
    )

    # 关联数据
    items = ProductionOrderItemSerializer(many=True, read_only=True)
    progress_logs = ProductionProgressLogSerializer(many=True, read_only=True)
    quality_checks = QualityCheckSerializer(many=True, read_only=True)

    class Meta(TenantAwareSerializer.Meta):
        model = ProductionOrder
        fields = '__all__'
        read_only_fields = [
            'id', 'created_at', 'updated_at', 'created_by', 'updated_by',
            'order_no', 'tenant_id'
        ]


class ProductionOrderBriefSerializer(TenantAwareSerializer):
    """生产订单简要序列化器"""

    status_display = serializers.CharField(
        source='get_status_display',
        read_only=True
    )

    class Meta(TenantAwareSerializer.Meta):
        model = ProductionOrder
        fields = [
            'id', 'order_no', 'order_date', 'status', 'status_display',
            'priority', 'tenant_id'
        ]


class ProductionStatisticsSerializer(serializers.Serializer):
    """生产统计序列化器"""

    total_count = serializers.IntegerField()
    by_status = serializers.ListField()
    by_priority = serializers.ListField()
    completion_rate = serializers.DecimalField(max_digits=5, decimal_places=2)
    qualification_rate = serializers.DecimalField(max_digits=5, decimal_places=2)


class ProductionMaterialSerializer(TenantAwareSerializer):
    """生产资料序列化器"""

    material_type_display = serializers.CharField(
        source='get_material_type_display',
        read_only=True
    )
    created_by_name = serializers.CharField(
        source='created_by.username',
        read_only=True,
        allow_null=True
    )

    class Meta(TenantAwareSerializer.Meta):
        model = ProductionMaterial
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at', 'created_by', 'usage_count', 'tenant_id']


class ProductionMaterialBriefSerializer(serializers.Serializer):
    """生产资料简要序列化器（用于列表选择）"""

    id = serializers.IntegerField()
    name = serializers.CharField()
    material_type = serializers.CharField()
    material_type_display = serializers.CharField()
    file_url = serializers.CharField()
    file_name = serializers.CharField()
    product_name = serializers.CharField(allow_null=True)
    parameters = serializers.JSONField()
    production_remarks = serializers.CharField(allow_null=True)
    usage_count = serializers.IntegerField()


class ProductionItemMaterialSerializer(BaseModelSerializer):
    """生产明细资料序列化器"""

    material_type_display = serializers.CharField(
        source='get_material_type_display',
        read_only=True
    )

    class Meta(BaseModelSerializer.Meta):
        model = ProductionItemMaterial
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at', 'production_item']


class ProductionItemMaterialCreateSerializer(serializers.Serializer):
    """创建生产明细资料的序列化器"""

    material_id = serializers.IntegerField(required=False, allow_null=True)
    name = serializers.CharField(max_length=200)
    material_type = serializers.CharField(max_length=20, default='other')
    file_url = serializers.CharField(max_length=500)
    file_name = serializers.CharField(max_length=200)
    parameters = serializers.JSONField(default=dict)
    production_remarks = serializers.CharField(allow_null=True, required=False)
    save_as_template = serializers.BooleanField(default=False)