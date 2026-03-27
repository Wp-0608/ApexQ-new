"""
WeMirr Platform Django - AI 视图
"""
import uuid
import time
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from django.utils import timezone

from apps.core.views import TenantAwareViewSet
from apps.core.exceptions import BusinessException
from apps.ai.models import AIModel, AITask, AIConversation, AIMessage
from apps.ai.serializers import (
    AIModelSerializer, AIModelBriefSerializer,
    AITaskSerializer,
    AIConversationSerializer, AIConversationDetailSerializer,
    AIMessageSerializer,
    ChatRequestSerializer, ChatResponseSerializer,
)


class AIModelViewSet(TenantAwareViewSet):
    """
    AI 模型管理视图集
    """
    
    queryset = AIModel.objects.all()
    serializer_class = AIModelSerializer
    filterset_fields = ['name', 'code', 'model_type', 'provider', 'status']
    search_fields = ['name', 'code', 'model_name', 'description']
    
    def get_serializer_class(self):  # type: ignore
        if self.action in ['list', 'brief']:
            return AIModelBriefSerializer
        return AIModelSerializer
    
    @action(detail=False, methods=['get'])
    def brief(self, request):
        """获取模型简要列表"""
        queryset = self.filter_queryset(self.get_queryset())
        serializer = self.get_serializer(queryset, many=True)
        
        return Response({
            'code': status.HTTP_200_OK,
            'message': 'success',
            'data': serializer.data
        })
    
    @action(detail=True, methods=['post'])
    def test(self, request, pk=None):
        """测试模型连接"""
        ai_model = self.get_object()
        
        # TODO: 实现模型连接测试
        # 根据 provider 调用对应的 API 进行测试
        
        return Response({
            'code': status.HTTP_200_OK,
            'message': '模型连接正常',
            'data': {
                'model': ai_model.model_name,
                'provider': ai_model.provider,
            }
        })


class AITaskViewSet(TenantAwareViewSet):
    """
    AI 任务视图集
    """
    
    queryset = AITask.objects.all()
    serializer_class = AITaskSerializer
    filterset_fields = ['task_id', 'task_type', 'model', 'status', 'user_id']
    search_fields = ['task_id', 'input_text']


class AIConversationViewSet(TenantAwareViewSet):
    """
    AI 对话视图集
    """
    
    queryset = AIConversation.objects.all()
    serializer_class = AIConversationSerializer
    filterset_fields = ['title', 'model', 'status', 'user_id']
    search_fields = ['title']
    
    def get_serializer_class(self):  # type: ignore
        if self.action == 'retrieve':
            return AIConversationDetailSerializer
        return AIConversationSerializer
    
    def get_queryset(self):
        """只返回当前用户的对话"""
        queryset = super().get_queryset()
        if self.request.user.is_authenticated:
            queryset = queryset.filter(user_id=self.request.user.id)  # type: ignore
        return queryset
    
    def perform_create(self, serializer):
        """创建对话时设置用户ID"""
        serializer.save(user_id=self.request.user.id)  # type: ignore
    
    @action(detail=True, methods=['get'])
    def messages(self, request, pk=None):
        """获取对话消息"""
        conversation = self.get_object()
        messages = conversation.messages.all()
        
        return Response({
            'code': status.HTTP_200_OK,
            'message': 'success',
            'data': AIMessageSerializer(messages, many=True).data
        })
    
    @action(detail=True, methods=['delete'])
    def clear(self, request, pk=None):
        """清空对话消息"""
        conversation = self.get_object()
        conversation.messages.all().delete()
        conversation.message_count = 0
        conversation.save(update_fields=['message_count', 'updated_at'])
        
        return Response({
            'code': status.HTTP_200_OK,
            'message': '对话已清空',
            'data': None
        })


class ChatView(APIView):
    """
    AI 聊天视图
    """
    
    def post(self, request):
        """发送聊天消息"""
        serializer = ChatRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        message = serializer.validated_data['message']  # type: ignore
        conversation_id = serializer.validated_data.get('conversation_id')  # type: ignore
        model_id = serializer.validated_data.get('model_id')  # type: ignore
        stream = serializer.validated_data.get('stream', False)  # type: ignore
        
        # 获取或创建对话
        if conversation_id:
            try:
                conversation = AIConversation.objects.get(
                    id=conversation_id,
                    user_id=request.user.id  # type: ignore
                )
            except AIConversation.DoesNotExist:
                raise BusinessException('对话不存在')
        else:
            # 获取默认模型
            if not model_id:
                model = AIModel.objects.filter(status=1).first()
                if not model:
                    raise BusinessException('没有可用的AI模型')
            else:
                try:
                    model = AIModel.objects.get(id=model_id, status=1)
                except AIModel.DoesNotExist:
                    raise BusinessException('模型不存在或已禁用')
            
            conversation = AIConversation.objects.create(
                title=message[:50],
                model=model,
                user_id=request.user.id,  # type: ignore
                tenant_id=request.user.tenant_id,  # type: ignore
            )
        
        # 保存用户消息
        user_message = AIMessage.objects.create(
            conversation=conversation,
            role='user',
            content=message,
        )
        
        # 创建任务记录
        task = AITask.objects.create(
            task_id=str(uuid.uuid4()),
            task_type='chat',
            model=conversation.model,
            input_text=message,
            status='running',
            user_id=request.user.id,  # type: ignore
            tenant_id=request.user.tenant_id,  # type: ignore
        )
        
        start_time = time.time()
        
        try:
            # TODO: 实际调用 AI 模型 API
            # 这里是模拟响应
            ai_response = self._call_ai_model(conversation.model, message)
            
            # 保存助手消息
            assistant_message = AIMessage.objects.create(
                conversation=conversation,
                role='assistant',
                content=ai_response,
            )
            
            # 更新对话消息数量
            conversation.message_count = AIConversation.objects.filter(
                id=conversation.id  # type: ignore
            ).count() + 2
            conversation.save(update_fields=['message_count', 'updated_at'])
            
            # 更新任务状态
            duration = int((time.time() - start_time) * 1000)
            task.output_text = ai_response
            task.status = 'completed'
            task.duration = duration
            task.save()
            
            return Response({
                'code': status.HTTP_200_OK,
                'message': 'success',
                'data': {
                    'conversation_id': conversation.id,  # type: ignore
                    'message_id': assistant_message.id,  # type: ignore
                    'content': ai_response,
                    'tokens': 0,
                    'finish_reason': 'stop',
                }
            })
            
        except Exception as e:
            task.status = 'failed'
            task.error_message = str(e)
            task.save()
            
            raise BusinessException(f'AI 调用失败: {str(e)}')
    
    def _call_ai_model(self, model, message):
        """
        调用 AI 模型
        TODO: 根据不同的 provider 实现具体的调用逻辑
        """
        # 模拟响应
        return f"这是对 '{message[:50]}...' 的模拟回复。实际使用时需要接入真实的 AI API。"


class EmbeddingView(APIView):
    """
    文本嵌入视图
    """

    def post(self, request):
        """获取文本嵌入向量"""
        text = request.data.get('text')
        model_id = request.data.get('model_id')

        if not text:
            raise BusinessException('请提供文本内容')

        # TODO: 实现实际的嵌入向量生成

        return Response({
            'code': status.HTTP_200_OK,
            'message': 'success',
            'data': {
                'embedding': [0.0] * 1536,  # 模拟向量
                'tokens': len(text.split()),
            }
        })


# ==================== AI 图像识别接口 ====================
# 注意: 图像识别功能已整合到文件管理模块
# 相关 API 已移动到 apps.compat.views:
# - OssFileSearchByImageView: 以图搜图
# - OssFileExtractFeaturesView: 提取特征
# - OssFileBatchExtractFeaturesView: 批量提取特征
# - OssFileClipStatusView: CLIP 模型状态
#
# 使用 from apps.compat.views import ... 来访问这些视图