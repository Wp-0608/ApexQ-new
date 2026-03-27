"""
WeMirr Platform Django - AI 序列化器
"""
from rest_framework import serializers
from apps.ai.models import AIModel, AITask, AIConversation, AIMessage


class AIModelSerializer(serializers.ModelSerializer):
    """
    AI 模型序列化器
    """
    
    model_type_display = serializers.CharField(
        source='get_model_type_display', read_only=True
    )
    provider_display = serializers.CharField(
        source='get_provider_display', read_only=True
    )
    status_display = serializers.CharField(
        source='get_status_display', read_only=True
    )
    
    class Meta:
        model = AIModel
        fields = [
            'id', 'name', 'code', 'model_type', 'model_type_display',
            'provider', 'provider_display', 'model_name', 'api_key',
            'api_base', 'parameters', 'status', 'status_display',
            'description', 'tenant_id', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'tenant_id', 'created_at', 'updated_at']
        extra_kwargs = {
            'api_key': {'write_only': True}
        }


class AIModelBriefSerializer(serializers.ModelSerializer):
    """
    AI 模型简要序列化器
    """
    
    class Meta:
        model = AIModel
        fields = ['id', 'name', 'code', 'model_type', 'provider', 'model_name']


class AITaskSerializer(serializers.ModelSerializer):
    """
    AI 任务序列化器
    """
    
    task_type_display = serializers.CharField(
        source='get_task_type_display', read_only=True
    )
    status_display = serializers.CharField(
        source='get_status_display', read_only=True
    )
    model_name = serializers.CharField(
        source='model.name', read_only=True, allow_null=True
    )
    
    class Meta:
        model = AITask
        fields = [
            'id', 'task_id', 'task_type', 'task_type_display', 'model',
            'model_name', 'input_text', 'output_text', 'input_tokens',
            'output_tokens', 'total_tokens', 'cost', 'duration', 'status',
            'status_display', 'error_message', 'user_id', 'metadata',
            'tenant_id', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'task_id', 'output_text', 'input_tokens', 'output_tokens',
            'total_tokens', 'cost', 'duration', 'status', 'error_message',
            'tenant_id', 'created_at', 'updated_at'
        ]


class AIMessageSerializer(serializers.ModelSerializer):
    """
    AI 消息序列化器
    """
    
    role_display = serializers.CharField(
        source='get_role_display', read_only=True
    )
    
    class Meta:
        model = AIMessage
        fields = [
            'id', 'conversation', 'role', 'role_display', 'content',
            'tokens', 'metadata', 'created_at'
        ]
        read_only_fields = ['id', 'tokens', 'created_at']


class AIConversationSerializer(serializers.ModelSerializer):
    """
    AI 对话序列化器
    """
    
    model_name = serializers.CharField(
        source='model.name', read_only=True, allow_null=True
    )
    status_display = serializers.CharField(
        source='get_status_display', read_only=True
    )
    
    class Meta:
        model = AIConversation
        fields = [
            'id', 'title', 'model', 'model_name', 'user_id', 'status',
            'status_display', 'message_count', 'config', 'tenant_id',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'user_id', 'message_count', 'tenant_id', 'created_at', 'updated_at']


class AIConversationDetailSerializer(serializers.ModelSerializer):
    """
    AI 对话详情序列化器（包含消息）
    """
    
    messages = AIMessageSerializer(many=True, read_only=True)
    model_name = serializers.CharField(
        source='model.name', read_only=True, allow_null=True
    )
    
    class Meta:
        model = AIConversation
        fields = [
            'id', 'title', 'model', 'model_name', 'user_id', 'status',
            'message_count', 'config', 'messages', 'tenant_id',
            'created_at', 'updated_at'
        ]


class ChatRequestSerializer(serializers.Serializer):
    """
    聊天请求序列化器
    """
    
    message = serializers.CharField(
        help_text='用户消息'
    )
    conversation_id = serializers.IntegerField(
        required=False,
        allow_null=True,
        help_text='对话ID（可选，不传则创建新对话）'
    )
    model_id = serializers.IntegerField(
        required=False,
        allow_null=True,
        help_text='模型ID（可选）'
    )
    stream = serializers.BooleanField(
        default=False,
        help_text='是否流式输出'
    )
    temperature = serializers.FloatField(
        required=False,
        min_value=0,
        max_value=2,
        help_text='温度参数'
    )
    max_tokens = serializers.IntegerField(
        required=False,
        min_value=1,
        help_text='最大Token数'
    )


class ChatResponseSerializer(serializers.Serializer):
    """
    聊天响应序列化器
    """
    
    conversation_id = serializers.IntegerField()
    message_id = serializers.IntegerField()
    content = serializers.CharField()
    tokens = serializers.IntegerField()
    finish_reason = serializers.CharField(allow_null=True)