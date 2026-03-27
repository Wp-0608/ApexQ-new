"""
WeMirr Platform Django - 系统管理模型
字典、日志、配置等
"""
from django.db import models
from django.contrib.auth import get_user_model
from apps.core.models import BaseModel

User = get_user_model()


class DictType(BaseModel):
    """
    字典类型模型
    """

    name = models.CharField(
        max_length=100,
        verbose_name='字典名称'
    )
    code = models.CharField(
        max_length=100,
        verbose_name='字典编码',
        help_text='唯一标识'
    )
    tenant_id = models.BigIntegerField(
        null=True,
        blank=True,
        verbose_name='租户ID',
        help_text='所属租户ID，null表示全局数据'
    )
    description = models.CharField(
        max_length=200,
        null=True,
        blank=True,
        verbose_name='描述'
    )
    status = models.IntegerField(
        choices=[
            (0, '禁用'),
            (1, '启用'),
        ],
        default=1,
        verbose_name='状态'
    )

    class Meta(BaseModel.Meta):
        db_table = 'sys_dict_type'
        verbose_name = '字典类型'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']
        unique_together = ['tenant_id', 'code']

    def __str__(self):
        return self.name


class DictData(BaseModel):
    """
    字典数据模型
    """

    dict_type = models.ForeignKey(
        DictType,
        on_delete=models.CASCADE,
        related_name='dict_data',
        verbose_name='字典类型'
    )

    label = models.CharField(
        max_length=100,
        verbose_name='字典标签'
    )
    value = models.CharField(
        max_length=100,
        verbose_name='字典值'
    )
    tenant_id = models.BigIntegerField(
        null=True,
        blank=True,
        verbose_name='租户ID',
        help_text='所属租户ID，null表示全局数据'
    )

    # 扩展属性
    css_class = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        verbose_name='CSS类名'
    )
    list_class = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        verbose_name='列表CSS类名'
    )

    # 排序
    sort = models.IntegerField(
        default=0,
        verbose_name='排序'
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

    # 备注
    remark = models.CharField(
        max_length=200,
        null=True,
        blank=True,
        verbose_name='备注'
    )

    class Meta(BaseModel.Meta):
        db_table = 'sys_dict_data'
        verbose_name = '字典数据'
        verbose_name_plural = verbose_name
        ordering = ['sort', 'id']

    def __str__(self):
        return f'{self.dict_type.name} - {self.label}'


class OperationLog(BaseModel):
    """
    操作日志模型
    """

    # 模块信息
    module = models.CharField(
        max_length=50,
        verbose_name='模块名称'
    )
    title = models.CharField(
        max_length=200,
        verbose_name='操作标题'
    )

    # 请求信息
    method = models.CharField(
        max_length=10,
        verbose_name='请求方法'
    )
    path = models.CharField(
        max_length=500,
        verbose_name='请求路径'
    )
    query_params = models.TextField(
        null=True,
        blank=True,
        verbose_name='查询参数'
    )
    request_body = models.TextField(
        null=True,
        blank=True,
        verbose_name='请求体'
    )

    # 响应信息
    status_code = models.IntegerField(
        verbose_name='响应状态码'
    )
    response_body = models.TextField(
        null=True,
        blank=True,
        verbose_name='响应体'
    )

    # 用户信息
    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='operation_logs',
        verbose_name='操作用户'
    )
    username = models.CharField(
        max_length=50,
        null=True,
        blank=True,
        verbose_name='用户名'
    )

    # 客户端信息
    ip = models.CharField(
        max_length=50,
        verbose_name='IP地址'
    )
    user_agent = models.CharField(
        max_length=500,
        null=True,
        blank=True,
        verbose_name='用户代理'
    )

    # 执行信息
    duration = models.IntegerField(
        default=0,
        verbose_name='执行时长(ms)'
    )

    # 业务类型
    business_type = models.IntegerField(
        choices=[
            (0, '其它'),
            (1, '新增'),
            (2, '修改'),
            (3, '删除'),
            (4, '授权'),
            (5, '导出'),
            (6, '导入'),
            (7, '强退'),
            (8, '生成代码'),
            (9, '清空数据'),
        ],
        default=0,
        verbose_name='业务类型'
    )

    tenant_id = models.BigIntegerField(
        null=True,
        blank=True,
        verbose_name='租户ID'
    )

    class Meta(BaseModel.Meta):
        db_table = 'sys_operation_log'
        verbose_name = '操作日志'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.title} - {self.username}'


class LoginLog(BaseModel):
    """
    登录日志模型
    """

    # 用户信息
    username = models.CharField(
        max_length=50,
        verbose_name='用户名'
    )

    # 登录信息
    login_type = models.CharField(
        max_length=20,
        choices=[
            ('password', '密码登录'),
            ('sms', '短信登录'),
            ('wechat', '微信登录'),
            ('dingtalk', '钉钉登录'),
        ],
        default='password',
        verbose_name='登录方式'
    )

    # 客户端信息
    ip = models.CharField(
        max_length=50,
        verbose_name='IP地址'
    )
    location = models.CharField(
        max_length=200,
        null=True,
        blank=True,
        verbose_name='登录地点'
    )
    browser = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        verbose_name='浏览器'
    )
    os = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        verbose_name='操作系统'
    )
    user_agent = models.CharField(
        max_length=500,
        null=True,
        blank=True,
        verbose_name='用户代理'
    )

    # 状态
    status = models.IntegerField(
        choices=[
            (0, '失败'),
            (1, '成功'),
        ],
        default=1,
        verbose_name='登录状态'
    )
    message = models.CharField(
        max_length=200,
        null=True,
        blank=True,
        verbose_name='登录消息'
    )

    tenant_id = models.BigIntegerField(
        null=True,
        blank=True,
        verbose_name='租户ID'
    )

    class Meta(BaseModel.Meta):
        db_table = 'sys_login_log'
        verbose_name = '登录日志'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.username} - {self.ip}'


class SystemConfig(BaseModel):
    """
    系统配置模型
    """

    # 配置信息
    name = models.CharField(
        max_length=100,
        verbose_name='配置名称'
    )
    code = models.CharField(
        max_length=100,
        verbose_name='配置编码'
    )
    value = models.TextField(
        verbose_name='配置值'
    )

    # 配置类型
    config_type = models.CharField(
        max_length=20,
        choices=[
            ('string', '字符串'),
            ('number', '数字'),
            ('boolean', '布尔'),
            ('json', 'JSON'),
        ],
        default='string',
        verbose_name='配置类型'
    )

    # 描述
    description = models.CharField(
        max_length=200,
        null=True,
        blank=True,
        verbose_name='描述'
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

    tenant_id = models.BigIntegerField(
        null=True,
        blank=True,
        verbose_name='租户ID',
        help_text='所属租户ID，null表示全局配置'
    )

    class Meta(BaseModel.Meta):
        db_table = 'sys_config'
        verbose_name = '系统配置'
        verbose_name_plural = verbose_name
        ordering = ['code']
        unique_together = ['tenant_id', 'code']

    def __str__(self):
        return self.name


class Notice(BaseModel):
    """
    系统公告模型
    """

    # 公告信息
    title = models.CharField(
        max_length=200,
        verbose_name='公告标题'
    )
    content = models.TextField(
        verbose_name='公告内容'
    )

    # 公告类型
    notice_type = models.IntegerField(
        choices=[
            (1, '通知'),
            (2, '公告'),
        ],
        default=1,
        verbose_name='公告类型'
    )

    # 状态
    status = models.IntegerField(
        choices=[
            (0, '关闭'),
            (1, '正常'),
        ],
        default=1,
        verbose_name='状态'
    )

    # 发布人
    publisher = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='notices',
        verbose_name='发布人'
    )

    tenant_id = models.BigIntegerField(
        null=True,
        blank=True,
        verbose_name='租户ID'
    )

    class Meta(BaseModel.Meta):
        db_table = 'sys_notice'
        verbose_name = '系统公告'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return self.title


class OssFile(BaseModel):
    """
    OSS文件模型
    用于持久化存储文件元数据，支持 AI 图像识别特征
    """

    # 文件基本信息
    name = models.CharField(
        max_length=255,
        verbose_name='原始文件名'
    )
    filename = models.CharField(
        max_length=255,
        verbose_name='存储文件名'
    )
    path = models.CharField(
        max_length=500,
        verbose_name='文件相对路径'
    )
    ext = models.CharField(
        max_length=20,
        default='',
        verbose_name='文件扩展名'
    )
    size = models.BigIntegerField(
        default=0,
        verbose_name='文件大小(字节)'
    )
    content_type = models.CharField(
        max_length=100,
        default='',
        verbose_name='内容类型'
    )

    # 图片尺寸
    width = models.IntegerField(
        null=True,
        blank=True,
        verbose_name='图片宽度'
    )
    height = models.IntegerField(
        null=True,
        blank=True,
        verbose_name='图片高度'
    )

    # 缩略图
    thumbnail_path = models.CharField(
        max_length=500,
        null=True,
        blank=True,
        verbose_name='缩略图路径'
    )
    thumbnail_width = models.IntegerField(
        null=True,
        blank=True,
        verbose_name='缩略图宽度'
    )
    thumbnail_height = models.IntegerField(
        null=True,
        blank=True,
        verbose_name='缩略图高度'
    )

    # 文件分类
    category = models.CharField(
        max_length=20,
        choices=[
            ('IMAGE', '图片'),
            ('VIDEO', '视频'),
            ('AUDIO', '音频'),
            ('DOCUMENT', '文档'),
            ('OTHER', '其他'),
        ],
        default='OTHER',
        verbose_name='文件分类'
    )

    # 文件哈希（用于去重）
    file_hash = models.CharField(
        max_length=64,
        null=True,
        blank=True,
        db_index=True,
        verbose_name='文件MD5哈希',
        help_text='用于文件精确去重和秒传'
    )

    # 感知哈希（用于图片相似度检测）
    perceptual_hash = models.CharField(
        max_length=16,
        null=True,
        blank=True,
        db_index=True,
        verbose_name='感知哈希',
        help_text='用于图片相似度检测，支持压缩/缩放/格式转换后的去重'
    )

    # 存储平台
    platform = models.CharField(
        max_length=50,
        default='local',
        verbose_name='存储平台'
    )

    # ==================== AI 图像识别特征字段 ====================
    # CLIP 深度特征向量
    feature_vector = models.JSONField(
        null=True,
        blank=True,
        verbose_name='AI特征向量',
        help_text='CLIP 模型提取的 512 维特征向量'
    )
    feature_vector_dim = models.IntegerField(
        null=True,
        blank=True,
        verbose_name='特征向量维度'
    )
    feature_extracted_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='特征提取时间'
    )

    # 视觉特征
    dominant_colors = models.JSONField(
        null=True,
        blank=True,
        verbose_name='主要颜色特征',
        help_text='K-means 提取的主要颜色'
    )
    shape_features = models.JSONField(
        null=True,
        blank=True,
        verbose_name='形状特征',
        help_text='边缘检测和轮廓分析结果'
    )
    texture_features = models.JSONField(
        null=True,
        blank=True,
        verbose_name='纹理特征',
        help_text='灰度共生矩阵分析结果'
    )

    # AI 标签
    ai_tags = models.JSONField(
        default=list,
        verbose_name='AI标签',
        help_text='AI 自动识别的标签'
    )

    # 关联信息
    tenant_id = models.BigIntegerField(
        null=True,
        blank=True,
        verbose_name='租户ID'
    )
    user_id = models.BigIntegerField(
        null=True,
        blank=True,
        verbose_name='上传用户ID'
    )

    class Meta(BaseModel.Meta):
        db_table = 'sys_oss_file'
        verbose_name = 'OSS文件'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['tenant_id', 'user_id']),
            models.Index(fields=['category']),
            models.Index(fields=['platform']),
            models.Index(fields=['feature_extracted_at']),
        ]

    def __str__(self):
        return self.name

    @property
    def format_size(self):
        """格式化文件大小"""
        size_bytes = self.size
        if size_bytes == 0:
            return '0 B'
        units = ['B', 'KB', 'MB', 'GB', 'TB']
        i = 0
        size = float(size_bytes)
        while size >= 1024 and i < len(units) - 1:
            size /= 1024
            i += 1
        return f'{size:.2f} {units[i]}'

    @property
    def has_features(self) -> bool:
        """检查是否已提取 AI 特征"""
        return self.feature_vector is not None

    @property
    def is_image(self) -> bool:
        """检查是否为图片文件"""
        return self.category == 'IMAGE' or self.content_type.startswith('image/')

    @property
    def is_video(self) -> bool:
        """检查是否为视频文件"""
        return self.category == 'VIDEO' or self.content_type.startswith('video/')

    @property
    def is_audio(self) -> bool:
        """检查是否为音频文件"""
        return self.category == 'AUDIO' or self.content_type.startswith('audio/')

    @property
    def is_document(self) -> bool:
        """检查是否为文档文件"""
        return self.category == 'DOCUMENT'

    def get_thumbnail_url(self, request=None):
        """
        获取缩略图 URL
        如果没有缩略图，返回原图 URL（图片）或默认图标 URL
        """
        from django.conf import settings

        if self.thumbnail_path:
            if request:
                return request.build_absolute_uri(f'{settings.MEDIA_URL}{self.thumbnail_path}')
            return f'{settings.MEDIA_URL}{self.thumbnail_path}'

        # 如果是图片但没有缩略图，返回原图
        if self.is_image:
            return None  # 返回 None 表示使用原图

        # 其他类型返回 None，由前端显示默认图标
        return None

    def get_file_icon(self):
        """根据文件类型返回图标名称"""
        if self.is_image:
            return 'carbon:image'
        if self.is_video:
            return 'carbon:video'
        if self.is_audio:
            return 'carbon:music'
        if self.is_document:
            ext = self.ext.lower() if self.ext else ''
            if ext in ['pdf']:
                return 'carbon:document-pdf'
            if ext in ['doc', 'docx']:
                return 'carbon:document-word'
            if ext in ['xls', 'xlsx']:
                return 'carbon:document-xls'
            if ext in ['ppt', 'pptx']:
                return 'carbon:document-ppt'
            return 'carbon:document'
        return 'carbon:file'


class OssConfig(BaseModel):
    """
    OSS配置模型
    用于存储不同存储平台的配置信息
    """

    # 基本信息
    name = models.CharField(
        max_length=100,
        verbose_name='配置名称'
    )
    code = models.CharField(
        max_length=100,
        unique=True,
        verbose_name='配置编码'
    )

    # 存储类型
    storage_type = models.CharField(
        max_length=20,
        choices=[
            ('local', '本地存储'),
            ('s3', '标准S3协议'),
            ('minio', 'MinIO'),
            ('aliyun', '阿里云OSS'),
            ('qiniu', '七牛云'),
            ('tencent', '腾讯云COS'),
            ('huawei', '华为云OBS'),
        ],
        default='local',
        verbose_name='存储类型'
    )

    # 连接配置
    endpoint = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        verbose_name='服务端点'
    )
    bucket_name = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        verbose_name='存储桶名称'
    )
    access_key = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        verbose_name='AccessKey'
    )
    secret_key = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        verbose_name='SecretKey'
    )
    domain = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        verbose_name='自定义域名'
    )
    base_path = models.CharField(
        max_length=255,
        default='uploads',
        verbose_name='基础路径'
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
    description = models.CharField(
        max_length=500,
        null=True,
        blank=True,
        verbose_name='描述'
    )

    tenant_id = models.BigIntegerField(
        null=True,
        blank=True,
        verbose_name='租户ID'
    )

    class Meta(BaseModel.Meta):
        db_table = 'sys_oss_config'
        verbose_name = 'OSS配置'
        verbose_name_plural = verbose_name
        ordering = ['code']

    def __str__(self):
        return self.name