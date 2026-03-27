"""
销售订单管理模块 - 序列化器
复用现有系统基础序列化器
"""
from rest_framework import serializers

from apps.core.serializers.base import BaseModelSerializer, TenantAwareSerializer
from .models import (
    SalesOrder,
    SalesOrderItem,
    DeliveryRecord,
    DeliveryItem,
    Statement,
    PaymentRecord,
    PaymentReminder,
)


class SalesOrderItemSerializer(BaseModelSerializer):
    """销售订单明细序列化器"""

    unshipped_qty = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        read_only=True
    )
    product_image_url = serializers.SerializerMethodField(read_only=True)
    specifications = serializers.CharField(source='spec_name', read_only=True)
    # 兼容前端字段名
    total_price = serializers.DecimalField(
        source='line_total',
        max_digits=12,
        decimal_places=2,
        read_only=True
    )
    product_unit = serializers.CharField(source='unit', read_only=True)

    class Meta(BaseModelSerializer.Meta):
        model = SalesOrderItem
        fields = '__all__'
        read_only_fields = ['sales_order', 'shipped_qty', 'line_total', 'id', 'created_at', 'updated_at']

    def get_product_image_url(self, obj):
        """获取产品图片URL"""
        if obj.product and obj.product.main_image:
            return obj.product.main_image
        if obj.product and obj.product.images:
            # images 是 JSONField 列表，每个元素是 {image_url: ..., is_main: ...}
            images = obj.product.images
            if isinstance(images, list) and len(images) > 0:
                return images[0].get('image_url') if isinstance(images[0], dict) else images[0]
        return None


class DeliveryItemSerializer(BaseModelSerializer):
    """发货明细序列化器"""

    product_name = serializers.CharField(
        source='order_item.product_name',
        read_only=True
    )

    class Meta(BaseModelSerializer.Meta):
        model = DeliveryItem
        fields = '__all__'
        read_only_fields = ['delivery', 'id', 'created_at', 'updated_at']


class DeliveryRecordSerializer(BaseModelSerializer):
    """发货记录序列化器"""

    operator_name = serializers.CharField(
        source='operator.username',
        read_only=True,
        allow_null=True
    )
    items = DeliveryItemSerializer(many=True, read_only=True)

    class Meta(BaseModelSerializer.Meta):
        model = DeliveryRecord
        fields = '__all__'
        read_only_fields = ['sales_order', 'operator', 'id', 'created_at', 'updated_at']


class PaymentRecordSerializer(BaseModelSerializer):
    """付款记录序列化器"""

    payment_method_display = serializers.CharField(
        source='get_payment_method_display',
        read_only=True
    )
    payment_type_display = serializers.CharField(
        source='get_payment_type_display',
        read_only=True
    )
    operator_name = serializers.CharField(
        source='operator.username',
        read_only=True,
        allow_null=True
    )
    # 关联订单信息
    order_no = serializers.CharField(
        source='sales_order.order_no',
        read_only=True
    )
    order_date = serializers.DateField(
        source='sales_order.order_date',
        read_only=True
    )
    # 关联客户信息
    customer_id = serializers.IntegerField(
        source='sales_order.customer_id',
        read_only=True
    )
    customer_name = serializers.CharField(
        source='sales_order.customer.customer_name',
        read_only=True,
        allow_null=True
    )
    # 订单金额信息
    order_total_amount = serializers.DecimalField(
        source='sales_order.total_amount',
        max_digits=12,
        decimal_places=2,
        read_only=True
    )
    order_paid_amount = serializers.DecimalField(
        source='sales_order.paid_amount',
        max_digits=12,
        decimal_places=2,
        read_only=True
    )

    class Meta(BaseModelSerializer.Meta):
        model = PaymentRecord
        fields = '__all__'
        read_only_fields = ['sales_order', 'operator', 'id', 'created_at', 'updated_at', 'payment_no']


class StatementSerializer(BaseModelSerializer):
    """对账单序列化器"""

    customer_name = serializers.CharField(
        source='customer.customer_name',
        read_only=True,
        allow_null=True
    )
    status_display = serializers.CharField(
        source='get_status_display',
        read_only=True
    )
    confirmed_by_name = serializers.CharField(
        source='confirmed_by.username',
        read_only=True,
        allow_null=True
    )

    class Meta(BaseModelSerializer.Meta):
        model = Statement
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at']

class StatementGenerateSerializer(serializers.Serializer):
    """对账单生成请求序列化器"""
    customer_id = serializers.IntegerField(
        required=False,
        help_text='客户 ID（单客户生成时必需）'
    )
    period_start = serializers.DateField(
        required=True,
        help_text='账期开始日期'
    )
    period_end = serializers.DateField(
        required=True,
        help_text='账期结束日期'
    )
    is_batch = serializers.BooleanField(
        required=False,
        default=False,
        help_text='是否批量生成'
    )

    def validate(self, attrs):
        """验证数据"""
        if not attrs.get('is_batch') and not attrs.get('customer_id'):
            raise serializers.ValidationError('单客户生成时必须提供 customer_id')
        
        if attrs['period_start'] > attrs['period_end']:
            raise serializers.ValidationError('账期开始日期不能晚于结束日期')
        
        return attrs


class StatementPaymentSerializer(serializers.Serializer):
    """对账单付款请求序列化器"""
    amount = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        required=True,
        help_text='付款金额'
    )
    payment_method = serializers.ChoiceField(
        choices=[
            ('cash', '现金'),
            ('bank', '银行转账'),
            ('alipay', '支付宝'),
            ('wechat', '微信'),
            ('other', '其他'),
        ],
        required=True,
        help_text='付款方式'
    )
    payment_date = serializers.DateTimeField(
        required=True,
        help_text='付款时间'
    )
    voucher_no = serializers.CharField(
        max_length=100,
        required=False,
        allow_blank=True,
        help_text='凭证号'
    )
    remarks = serializers.CharField(
        required=False,
        allow_blank=True,
        help_text='备注'
    )

    def validate_amount(self, value):
        """验证金额"""
        if value <= 0:
            raise serializers.ValidationError('付款金额必须大于 0')
        return value


class SalesOrderListSerializer(TenantAwareSerializer):
    """销售订单列表序列化器"""

    status_display = serializers.CharField(
        source='get_status_display',
        read_only=True
    )
    payment_status_display = serializers.CharField(
        source='get_payment_status_display',
        read_only=True
    )
    customer_name = serializers.CharField(
        source='customer.customer_name',
        read_only=True,
        allow_null=True
    )
    sales_person_name = serializers.CharField(
        source='sales_person.username',
        read_only=True,
        allow_null=True
    )
    unpaid_amount = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        read_only=True
    )
    is_paid = serializers.BooleanField(read_only=True)
    item_count = serializers.SerializerMethodField()

    class Meta(TenantAwareSerializer.Meta):
        model = SalesOrder
        fields = [
            'id', 'order_no', 'order_date', 'delivery_date',
            'customer', 'customer_name', 'customer_contact', 'customer_phone',
            'status', 'status_display', 'total_amount', 'discount_amount',
            'tax_amount', 'paid_amount', 'unpaid_amount', 'is_paid',
            'deposit_amount', 'payment_status', 'payment_status_display', 'settlement_month',
            'sales_person', 'sales_person_name', 'tenant_id', 'created_at',
            'item_count'
        ]

    def get_item_count(self, obj):
        return obj.items.count()


class SalesOrderDetailSerializer(TenantAwareSerializer):
    """销售订单详情序列化器"""

    status_display = serializers.CharField(
        source='get_status_display',
        read_only=True
    )
    customer_name = serializers.CharField(
        source='customer.customer_name',
        read_only=True,
        allow_null=True
    )
    sales_person_name = serializers.CharField(
        source='sales_person.username',
        read_only=True,
        allow_null=True
    )
    approved_by_name = serializers.CharField(
        source='approved_by.username',
        read_only=True,
        allow_null=True
    )
    unpaid_amount = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        read_only=True
    )
    is_paid = serializers.BooleanField(read_only=True)

    # 关联数据
    items = SalesOrderItemSerializer(many=True, read_only=True)
    deliveries = DeliveryRecordSerializer(many=True, read_only=True)
    payments = PaymentRecordSerializer(many=True, read_only=True)

    class Meta(TenantAwareSerializer.Meta):
        model = SalesOrder
        fields = '__all__'
        read_only_fields = [
            'id', 'created_at', 'updated_at', 'created_by', 'updated_by',
            'tenant_id', 'paid_amount', 'status', 'order_no'
        ]


class SalesOrderBriefSerializer(TenantAwareSerializer):
    """销售订单简要序列化器"""

    customer_name = serializers.CharField(
        source='customer.customer_name',
        read_only=True,
        allow_null=True
    )
    status_display = serializers.CharField(
        source='get_status_display',
        read_only=True
    )

    class Meta(TenantAwareSerializer.Meta):
        model = SalesOrder
        fields = [
            'id', 'order_no', 'order_date', 'customer', 'customer_name',
            'status', 'status_display', 'total_amount', 'tenant_id'
        ]


class SalesStatisticsSerializer(serializers.Serializer):
    """销售统计序列化器"""

    total_count = serializers.IntegerField()
    by_status = serializers.ListField()
    total_amount = serializers.DecimalField(max_digits=15, decimal_places=2)
    total_paid = serializers.DecimalField(max_digits=15, decimal_places=2)
    total_unpaid = serializers.DecimalField(max_digits=15, decimal_places=2)


class PaymentReminderSerializer(BaseModelSerializer):
    """催款记录序列化器"""

    reminder_type_display = serializers.CharField(
        source='get_reminder_type_display',
        read_only=True
    )
    reminder_method_display = serializers.CharField(
        source='get_reminder_method_display',
        read_only=True
    )
    response_status_display = serializers.CharField(
        source='get_response_status_display',
        read_only=True
    )
    order_no = serializers.CharField(
        source='sales_order.order_no',
        read_only=True
    )
    customer_name = serializers.CharField(
        source='customer.customer_name',
        read_only=True,
        allow_null=True
    )
    operator_name = serializers.CharField(
        source='operator.username',
        read_only=True,
        allow_null=True
    )

    class Meta(BaseModelSerializer.Meta):
        model = PaymentReminder
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at']