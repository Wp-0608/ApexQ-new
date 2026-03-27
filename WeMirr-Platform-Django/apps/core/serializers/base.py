"""
WeMirr Platform Django - 基础序列化器
"""
from rest_framework import serializers
from django.conf import settings


class BaseModelSerializer(serializers.ModelSerializer):
    """
    基础序列化器
    提供公共字段和验证方法
    """
    
    # 只读字段
    created_at = serializers.DateTimeField(read_only=True, format='%Y-%m-%d %H:%M:%S')  # type: ignore
    updated_at = serializers.DateTimeField(read_only=True, format='%Y-%m-%d %H:%M:%S')  # type: ignore
    created_by_name = serializers.CharField(source='created_by.username', read_only=True, allow_null=True)
    updated_by_name = serializers.CharField(source='updated_by.username', read_only=True, allow_null=True)
    
    class Meta:
        abstract = True
        read_only_fields = ['created_at', 'updated_at', 'created_by', 'updated_by', 'is_deleted']
    
    def get_request_user(self):
        """
        获取当前请求用户
        """
        request = self.context.get('request')
        if request and hasattr(request, 'user'):
            return request.user
        return None
    
    def create(self, validated_data):
        """
        创建时自动设置创建人
        """
        user = self.get_request_user()
        if user:
            validated_data['created_by'] = user
        return super().create(validated_data)
    
    def update(self, instance, validated_data):
        """
        更新时自动设置更新人
        """
        user = self.get_request_user()
        if user:
            validated_data['updated_by'] = user
        return super().update(instance, validated_data)


class TenantAwareSerializer(BaseModelSerializer):
    """
    租户感知序列化器
    自动处理租户字段
    """

    tenant_id = serializers.IntegerField(read_only=True)

    class Meta(BaseModelSerializer.Meta):
        abstract = True

    def create(self, validated_data):
        """
        创建时自动设置租户ID
        优先从上下文获取，其次从当前用户获取
        """
        from apps.core.context import get_current_tenant_id

        tenant_id = get_current_tenant_id()
        
        # 如果上下文中没有租户ID，尝试从当前用户获取
        if not tenant_id:
            user = self.get_request_user()
            if user and hasattr(user, 'tenant_id') and user.tenant_id:
                tenant_id = user.tenant_id
        
        if tenant_id:
            validated_data['tenant_id'] = tenant_id
        else:
            # 如果仍然没有租户ID，设置默认值1（用于开发/测试环境）
            validated_data['tenant_id'] = 1

        return super().create(validated_data)


class DynamicFieldsSerializerMixin:
    """
    动态字段序列化器混入类
    支持通过 fields 参数指定返回字段
    """
    
    def __init__(self, *args, **kwargs):
        # 获取要保留的字段
        fields = kwargs.pop('fields', None)
        exclude_fields = kwargs.pop('exclude_fields', None)
        
        super().__init__(*args, **kwargs)
        
        if fields is not None:
            # 只保留指定字段
            allowed = set(fields)
            existing = set(self.fields)  # type: ignore
            for field_name in existing - allowed:
                self.fields.pop(field_name)  # type: ignore
        
        if exclude_fields is not None:
            # 排除指定字段
            for field_name in exclude_fields:
                self.fields.pop(field_name, None)  # type: ignore


class ChoiceField(serializers.Field):
    """
    选择字段
    用于显示选择的文本值
    """
    
    def __init__(self, choices, **kwargs):
        self.choices = dict(choices)
        super().__init__(**kwargs)
    
    def to_representation(self, value):
        return {
            'value': value,
            'label': self.choices.get(value, value)
        }
    
    def to_internal_value(self, data):
        if data in self.choices:
            return data
        raise serializers.ValidationError(f'无效的选择值: {data}')


class TreeSerializer(serializers.Serializer):
    """
    树形结构序列化器
    用于处理树形数据
    """
    
    id = serializers.IntegerField()
    name = serializers.CharField()
    parent_id = serializers.IntegerField(allow_null=True)
    children = serializers.SerializerMethodField()
    
    def get_children(self, obj):
        children = getattr(obj, 'children', [])
        if children:
            return TreeSerializer(children, many=True).data
        return []