"""
WeMirr Platform Django - AI 模型
AI 模型管理、任务记录等
"""
from decimal import Decimal
from django.db import models
from apps.core.models import BaseModel, TenantAwareModel


class AIModel(TenantAwareModel):
    """
    AI 模型配置
    """
    
    # 基本信息
    name = models.CharField(
        max_length=100,
        verbose_name='模型名称'
    )
    code = models.CharField(
        max_length=100,
        verbose_name='模型编码'
    )
    
    # 模型类型
    model_type = models.CharField(
        max_length=50,
        choices=[
            ('llm', '大语言模型'),
            ('embedding', '嵌入模型'),
            ('image', '图像模型'),
            ('audio', '音频模型'),
            ('video', '视频模型'),
            ('other', '其他'),
        ],
        default='llm',
        verbose_name='模型类型'
    )
    
    # 模型来源
    provider = models.CharField(
        max_length=50,
        choices=[
            ('openai', 'OpenAI'),
            ('anthropic', 'Anthropic'),
            ('google', 'Google'),
            ('baidu', '百度'),
            ('alibaba', '阿里'),
            ('tencent', '腾讯'),
            ('local', '本地部署'),
            ('other', '其他'),
        ],
        default='openai',
        verbose_name='模型提供商'
    )
    
    # 模型配置
    model_name = models.CharField(
        max_length=100,
        verbose_name='模型标识',
        help_text='如: gpt-4, claude-3-opus'
    )
    api_key = models.CharField(
        max_length=200,
        null=True,
        blank=True,
        verbose_name='API密钥'
    )
    api_base = models.URLField(
        null=True,
        blank=True,
        verbose_name='API地址'
    )
    
    # 参数配置
    parameters = models.JSONField(
        default=dict,
        verbose_name='模型参数',
        help_text='如: temperature, max_tokens等'
    )
    
    # 状态
    status = models.IntegerField(
        choices=[
            (0, '禁用'),
            (1, '启用'),
        ],
        default=1,
        verbose_name='状态'
    )
    
    # 描述
    description = models.TextField(
        null=True,
        blank=True,
        verbose_name='描述'
    )
    
    class Meta(TenantAwareModel.Meta):
        db_table = 'ai_model'
        verbose_name = 'AI模型'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']
        unique_together = ['tenant_id', 'code']
    
    def __str__(self):
        return self.name


class AITask(TenantAwareModel):
    """
    AI 任务记录
    """
    
    # 任务信息
    task_id = models.CharField(
        max_length=100,
        unique=True,
        verbose_name='任务ID'
    )
    task_type = models.CharField(
        max_length=50,
        choices=[
            ('chat', '对话'),
            ('completion', '补全'),
            ('embedding', '嵌入'),
            ('image_generation', '图像生成'),
            ('image_analysis', '图像分析'),
            ('audio_transcription', '音频转写'),
            ('translation', '翻译'),
            ('summarization', '摘要'),
            ('other', '其他'),
        ],
        default='chat',
        verbose_name='任务类型'
    )
    
    # 模型
    model = models.ForeignKey(
        AIModel,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='tasks',
        verbose_name='AI模型'
    )
    
    # 输入输出
    input_text = models.TextField(
        verbose_name='输入内容'
    )
    output_text = models.TextField(
        null=True,
        blank=True,
        verbose_name='输出内容'
    )
    
    # Token 统计
    input_tokens = models.IntegerField(
        default=0,
        verbose_name='输入Token数'
    )
    output_tokens = models.IntegerField(
        default=0,
        verbose_name='输出Token数'
    )
    total_tokens = models.IntegerField(
        default=0,
        verbose_name='总Token数'
    )
    
    # 费用
    cost = models.DecimalField(
        max_digits=10,
        decimal_places=6,
        default=Decimal('0'),
        verbose_name='费用(美元)'
    )
    
    # 执行信息
    duration = models.IntegerField(
        default=0,
        verbose_name='执行时长(ms)'
    )
    
    # 状态
    status = models.CharField(
        max_length=20,
        choices=[
            ('pending', '等待中'),
            ('running', '执行中'),
            ('completed', '已完成'),
            ('failed', '失败'),
            ('cancelled', '已取消'),
        ],
        default='pending',
        verbose_name='任务状态'
    )
    error_message = models.TextField(
        null=True,
        blank=True,
        verbose_name='错误信息'
    )
    
    # 用户
    user_id = models.BigIntegerField(
        null=True,
        blank=True,
        verbose_name='用户ID'
    )
    
    # 扩展信息
    metadata = models.JSONField(
        default=dict,
        verbose_name='元数据'
    )
    
    class Meta(TenantAwareModel.Meta):
        db_table = 'ai_task'
        verbose_name = 'AI任务'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']
    
    def __str__(self):
        return f'{self.task_id} - {self.task_type}'


class AIConversation(TenantAwareModel):
    """
    AI 对话会话
    """
    
    # 会话信息
    title = models.CharField(
        max_length=200,
        null=True,
        blank=True,
        verbose_name='会话标题'
    )
    
    # 模型
    model = models.ForeignKey(
        AIModel,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='conversations',
        verbose_name='AI模型'
    )
    
    # 用户
    user_id = models.BigIntegerField(
        null=True,
        blank=True,
        verbose_name='用户ID'
    )
    
    # 状态
    status = models.IntegerField(
        choices=[
            (0, '已关闭'),
            (1, '进行中'),
        ],
        default=1,
        verbose_name='状态'
    )
    
    # 消息数量
    message_count = models.IntegerField(
        default=0,
        verbose_name='消息数量'
    )
    
    # 扩展信息
    config = models.JSONField(
        default=dict,
        verbose_name='会话配置'
    )
    
    class Meta(TenantAwareModel.Meta):
        db_table = 'ai_conversation'
        verbose_name = 'AI对话'
        verbose_name_plural = verbose_name
        ordering = ['-updated_at']
    
    def __str__(self):
        return self.title or f'对话 {self.id}'  # type: ignore


class AIMessage(BaseModel):
    """
    AI 对话消息
    """

    conversation = models.ForeignKey(
        AIConversation,
        on_delete=models.CASCADE,
        related_name='messages',
        verbose_name='对话'
    )

    # 消息角色
    role = models.CharField(
        max_length=20,
        choices=[
            ('system', '系统'),
            ('user', '用户'),
            ('assistant', '助手'),
            ('function', '函数'),
        ],
        verbose_name='角色'
    )

    # 消息内容
    content = models.TextField(
        verbose_name='消息内容'
    )

    # Token 数
    tokens = models.IntegerField(
        default=0,
        verbose_name='Token数'
    )

    # 扩展信息
    metadata = models.JSONField(
        default=dict,
        verbose_name='元数据'
    )

    class Meta(BaseModel.Meta):
        db_table = 'ai_message'
        verbose_name = 'AI消息'
        verbose_name_plural = verbose_name
        ordering = ['created_at']

    def __str__(self):
        return f'{self.role}: {self.content[:50]}...'


# 注意: ImageFile 模型已迁移到 apps.system.models.OssFile
# OssFile 现在包含了 AI 特征字段，支持图像识别功能
# 使用 from apps.system.models import OssFile 来访问图片文件
