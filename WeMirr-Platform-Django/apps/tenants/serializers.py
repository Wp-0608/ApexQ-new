"""
WeMirr Platform Django - 租户序列化器
"""
from rest_framework import serializers
from apps.tenants.models import Tenant, TenantDomain, TenantConfig


class TenantSerializer(serializers.ModelSerializer):
    """
    租户序列化器
    """

    class Meta:
        model = Tenant
        fields = [
            'id', 'name', 'code', 'contact_name', 'contact_phone',
            'contact_email', 'province', 'city', 'address', 'status',
            'package', 'expire_time', 'config', 'logo',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class TenantCreateSerializer(serializers.ModelSerializer):
    """
    租户创建序列化器
    """

    domain = serializers.CharField(
        max_length=253,
        required=True,
        help_text='租户域名'
    )

    class Meta:
        model = Tenant
        fields = [
            'name', 'code', 'domain', 'contact_name', 'contact_phone',
            'contact_email', 'province', 'city', 'address', 'status',
            'package', 'expire_time', 'config'
        ]

    def validate_code(self, value):
        """验证租户编码"""
        if Tenant.objects.filter(code=value).exists():
            raise serializers.ValidationError('Tenant code already exists')
        return value

    def validate_domain(self, value):
        """验证域名"""
        if TenantDomain.objects.filter(domain=value).exists():
            raise serializers.ValidationError('Domain already exists')
        return value


class TenantUpdateSerializer(serializers.ModelSerializer):
    """
    租户更新序列化器
    """

    class Meta:
        model = Tenant
        fields = [
            'name', 'contact_name', 'contact_phone', 'contact_email',
            'province', 'city', 'address', 'status', 'package',
            'expire_time', 'config', 'logo'
        ]


class DomainSerializer(serializers.ModelSerializer):
    """
    域名序列化器
    """

    tenant_name = serializers.CharField(source='tenant.name', read_only=True)

    class Meta:
        model = TenantDomain
        fields = [
            'id', 'domain', 'tenant', 'tenant_name', 'is_primary',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class TenantConfigSerializer(serializers.ModelSerializer):
    """
    租户配置序列化器
    """

    class Meta:
        model = TenantConfig
        fields = [
            'id', 'tenant', 'features', 'ui_config', 'business_config'
        ]
        read_only_fields = ['id', 'tenant']


class TenantBriefSerializer(serializers.ModelSerializer):
    """
    租户简要信息序列化器
    """

    class Meta:
        model = Tenant
        fields = ['id', 'name', 'code', 'status']