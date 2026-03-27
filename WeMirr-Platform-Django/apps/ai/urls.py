"""
WeMirr Platform Django - AI URL 配置
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter

from apps.ai.views import (
    AIModelViewSet,
    AITaskViewSet,
    AIConversationViewSet,
    ChatView,
    EmbeddingView,
)

router = DefaultRouter()
router.register(r'models', AIModelViewSet, basename='ai-model')
router.register(r'tasks', AITaskViewSet, basename='ai-task')
router.register(r'conversations', AIConversationViewSet, basename='ai-conversation')

urlpatterns = [
    path('', include(router.urls)),

    # 聊天接口
    path('chat', ChatView.as_view(), name='ai-chat'),

    # 嵌入接口
    path('embedding', EmbeddingView.as_view(), name='ai-embedding'),

    # 注意: 图像识别相关 API 已整合到文件管理模块
    # 以图搜图: POST /suite/oss/files/search-by-image
    # 提取特征: POST /suite/oss/files/{id}/extract-features
    # 批量提取: POST /suite/oss/files/batch-extract-features
    # CLIP 状态: GET /suite/oss/files/clip-status
]