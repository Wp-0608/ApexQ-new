"""
WeMirr Platform Django - 系统管理序列化器
"""
from rest_framework import serializers
from apps.system.models import (
    DictType, DictData, OperationLog, LoginLog, SystemConfig, Notice
)


class DictTypeSerializer(serializers.ModelSerializer):
    """
    字典类型序列化器
    """
    
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    
    class Meta:
        model = DictType
        fields = [
            'id', 'name', 'code', 'description', 'status',
            'status_display', 'tenant_id', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'tenant_id', 'created_at', 'updated_at']


class DictDataSerializer(serializers.ModelSerializer):
    """
    字典数据序列化器
    """
    
    dict_type_name = serializers.CharField(source='dict_type.name', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    
    class Meta:
        model = DictData
        fields = [
            'id', 'dict_type', 'dict_type_name', 'label', 'value',
            'css_class', 'list_class', 'sort', 'status', 'status_display',
            'remark', 'tenant_id', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'tenant_id', 'created_at', 'updated_at']


class DictDataBriefSerializer(serializers.ModelSerializer):
    """
    字典数据简要序列化器
    """
    
    class Meta:
        model = DictData
        fields = ['id', 'label', 'value', 'sort']


class OperationLogSerializer(serializers.ModelSerializer):
    """
    操作日志序列化器
    """
    
    business_type_display = serializers.CharField(
        source='get_business_type_display', read_only=True
    )
    user_nickname = serializers.CharField(
        source='user.nickname', read_only=True, allow_null=True
    )
    
    class Meta:
        model = OperationLog
        fields = [
            'id', 'module', 'title', 'method', 'path', 'query_params',
            'request_body', 'status_code', 'response_body', 'user',
            'username', 'user_nickname', 'ip', 'user_agent', 'duration',
            'business_type', 'business_type_display', 'tenant_id',
            'created_at', 'updated_at'
        ]
        read_only_fields = '__all__'


class LoginLogSerializer(serializers.ModelSerializer):
    """
    登录日志序列化器
    """
    
    login_type_display = serializers.CharField(
        source='get_login_type_display', read_only=True
    )
    status_display = serializers.CharField(
        source='get_status_display', read_only=True
    )
    
    class Meta:
        model = LoginLog
        fields = [
            'id', 'username', 'login_type', 'login_type_display',
            'ip', 'location', 'browser', 'os', 'user_agent',
            'status', 'status_display', 'message', 'tenant_id',
            'created_at', 'updated_at'
        ]
        read_only_fields = '__all__'


class SystemConfigSerializer(serializers.ModelSerializer):
    """
    系统配置序列化器
    """
    
    config_type_display = serializers.CharField(
        source='get_config_type_display', read_only=True
    )
    status_display = serializers.CharField(
        source='get_status_display', read_only=True
    )
    
    class Meta:
        model = SystemConfig
        fields = [
            'id', 'name', 'code', 'value', 'config_type',
            'config_type_display', 'description', 'status',
            'status_display', 'tenant_id', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'tenant_id', 'created_at', 'updated_at']


class NoticeSerializer(serializers.ModelSerializer):
    """
    系统公告序列化器
    """
    
    notice_type_display = serializers.CharField(
        source='get_notice_type_display', read_only=True
    )
    status_display = serializers.CharField(
        source='get_status_display', read_only=True
    )
    publisher_name = serializers.CharField(
        source='publisher.nickname', read_only=True, allow_null=True
    )
    
    class Meta:
        model = Notice
        fields = [
            'id', 'title', 'content', 'notice_type', 'notice_type_display',
            'status', 'status_display', 'publisher', 'publisher_name',
            'tenant_id', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'tenant_id', 'publisher', 'created_at', 'updated_at']