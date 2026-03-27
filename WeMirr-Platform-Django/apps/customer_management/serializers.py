"""
客户管理模块 - 序列化器
复用现有系统基础序列化器
"""
from rest_framework import serializers

from apps.core.serializers.base import BaseModelSerializer, TenantAwareSerializer
from .models import (
    Customer,
    CustomerContact,
    ChatLog,
    FollowUp,
    CustomerTag,
    CustomerType,
    CustomerStatus,
    CustomerLevel,
)


class CustomerTagSerializer(BaseModelSerializer):
    """客户标签序列化器"""

    class Meta(BaseModelSerializer.Meta):
        model = CustomerTag
        fields = '__all__'


class CustomerContactSerializer(BaseModelSerializer):
    """客户联系人序列化器"""

    customer_name = serializers.CharField(
        source='customer.customer_name',
        read_only=True
    )
    customer_code = serializers.CharField(
        source='customer.customer_code',
        read_only=True
    )

    class Meta(BaseModelSerializer.Meta):
        model = CustomerContact
        fields = '__all__'
        read_only_fields = ['customer', 'id', 'created_at', 'updated_at', 'created_by', 'updated_by']


class CustomerContactBriefSerializer(BaseModelSerializer):
    """客户联系人简要序列化器"""

    class Meta(BaseModelSerializer.Meta):
        model = CustomerContact
        fields = ['id', 'contact_name', 'mobile', 'email', 'is_primary']


class ChatLogSerializer(BaseModelSerializer):
    """沟通记录序列化器"""

    operator_name = serializers.CharField(
        source='operator.username',
        read_only=True,
        allow_null=True
    )
    chat_type_display = serializers.CharField(
        source='get_chat_type_display',
        read_only=True
    )

    class Meta(BaseModelSerializer.Meta):
        model = ChatLog
        fields = '__all__'
        read_only_fields = ['customer', 'operator', 'id', 'created_at', 'updated_at']


class FollowUpSerializer(BaseModelSerializer):
    """跟进记录序列化器"""

    operator_name = serializers.CharField(
        source='operator.username',
        read_only=True,
        allow_null=True
    )
    status_display = serializers.CharField(
        source='get_status_display',
        read_only=True
    )

    class Meta(BaseModelSerializer.Meta):
        model = FollowUp
        fields = '__all__'
        read_only_fields = ['customer', 'operator', 'id', 'created_at', 'updated_at']


class CustomerListSerializer(TenantAwareSerializer):
    """客户列表序列化器"""

    customer_type_display = serializers.CharField(
        source='get_customer_type_display',
        read_only=True
    )
    status_display = serializers.CharField(
        source='get_status_display',
        read_only=True
    )
    customer_level_display = serializers.CharField(
        source='get_customer_level_display',
        read_only=True
    )
    payment_method_display = serializers.CharField(
        source='get_payment_method_display',
        read_only=True
    )
    credit_period_display = serializers.CharField(
        source='get_credit_period_display',
        read_only=True
    )
    available_credit = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        read_only=True
    )
    is_overdue = serializers.BooleanField(read_only=True)

    class Meta(TenantAwareSerializer.Meta):
        model = Customer
        fields = [
            'id', 'customer_code', 'customer_name', 'customer_type',
            'customer_type_display', 'contact_person', 'phone', 'mobile',
            'status', 'status_display', 'customer_level', 'customer_level_display',
            'credit_limit', 'current_debt', 'available_credit', 'is_overdue',
            'payment_method', 'payment_method_display', 'credit_period',
            'credit_period_display', 'total_orders', 'total_amount',
            'province', 'city', 'district', 'created_at', 'tenant_id'
        ]


class CustomerDetailSerializer(TenantAwareSerializer):
    """客户详情序列化器"""

    customer_type_display = serializers.CharField(
        source='get_customer_type_display',
        read_only=True
    )
    status_display = serializers.CharField(
        source='get_status_display',
        read_only=True
    )
    customer_level_display = serializers.CharField(
        source='get_customer_level_display',
        read_only=True
    )
    payment_method_display = serializers.CharField(
        source='get_payment_method_display',
        read_only=True
    )
    credit_period_display = serializers.CharField(
        source='get_credit_period_display',
        read_only=True
    )
    available_credit = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        read_only=True
    )
    is_overdue = serializers.BooleanField(read_only=True)
    full_address = serializers.CharField(read_only=True)

    # 关联数据
    contacts = CustomerContactBriefSerializer(many=True, read_only=True)

    class Meta(TenantAwareSerializer.Meta):
        model = Customer
        fields = '__all__'
        read_only_fields = [
            'id', 'created_at', 'updated_at', 'created_by', 'updated_by',
            'customer_code', 'tenant_id'
        ]

    def create(self, validated_data):
        """创建客户时自动生成客户编号和设置租户ID，并创建主联系人"""
        from datetime import datetime
        import random
        from apps.core.context import get_current_tenant_id

        # 生成客户编号: CUS + 年月日 + 4位随机数
        now = datetime.now()
        random_num = random.randint(1, 9999)
        customer_code = f"CUS{now.strftime('%Y%m%d')}{random_num:04d}"

        # 确保编号唯一
        while Customer.objects.filter(customer_code=customer_code).exists():
            random_num = random.randint(1, 9999)
            customer_code = f"CUS{now.strftime('%Y%m%d')}{random_num:04d}"

        validated_data['customer_code'] = customer_code

        # 确保租户ID被设置
        tenant_id = get_current_tenant_id()
        if not tenant_id:
            # 从请求用户获取租户ID
            request = self.context.get('request')
            if request and hasattr(request, 'user') and hasattr(request.user, 'tenant_id'):
                tenant_id = request.user.tenant_id
        
        if tenant_id:
            validated_data['tenant_id'] = tenant_id
        else:
            # 默认租户ID为1
            validated_data['tenant_id'] = 1

        # 创建客户
        customer = super().create(validated_data)

        # 如果有联系人信息，自动创建主联系人
        contact_person = validated_data.get('contact_person')
        phone = validated_data.get('phone')
        mobile = validated_data.get('mobile')
        email = validated_data.get('email')

        if contact_person or phone or mobile:
            CustomerContact.objects.create(
                customer=customer,
                contact_name=contact_person or customer.customer_name,
                phone=phone,
                mobile=mobile or phone or '',
                email=email,
                is_primary=True,
                created_by=customer.created_by
            )

        return customer


class CustomerBriefSerializer(TenantAwareSerializer):
    """客户简要序列化器"""

    class Meta(TenantAwareSerializer.Meta):
        model = Customer
        fields = [
            'id', 'customer_code', 'customer_name', 'contact_person',
            'phone', 'status', 'customer_level', 'tenant_id'
        ]


class CustomerStatisticsSerializer(serializers.Serializer):
    """客户统计序列化器"""

    total_count = serializers.IntegerField()
    by_type = serializers.ListField()
    by_level = serializers.ListField()
    by_status = serializers.ListField()
    total_debt = serializers.DecimalField(max_digits=12, decimal_places=2)
    total_credit = serializers.DecimalField(max_digits=12, decimal_places=2)