"""
WeMirr Platform Django - 用户模型
自定义用户模型，支持多租户
"""
from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.utils import timezone
from apps.core.models import BaseModel


class UserManager(BaseUserManager):
    """
    自定义用户管理器
    默认过滤软删除数据
    """

    def get_queryset(self):
        """默认返回未删除的记录"""
        queryset = super().get_queryset()
        return queryset.filter(is_deleted=False)

    def create_user(self, username, password=None, **extra_fields):
        """创建普通用户"""
        if not username:
            raise ValueError('用户名不能为空')

        user = self.model(username=username, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, username, password=None, **extra_fields):
        """创建超级用户"""
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)

        if extra_fields.get('is_staff') is not True:
            raise ValueError('超级用户必须设置 is_staff=True')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('超级用户必须设置 is_superuser=True')

        return self.create_user(username, password, **extra_fields)

    def get_by_natural_key(self, username):
        """支持手机号和邮箱登录"""
        try:
            return self.get(username=username)
        except self.model.DoesNotExist:
            try:
                return self.get(phone=username)
            except self.model.DoesNotExist:
                try:
                    return self.get(email=username)
                except self.model.DoesNotExist:
                    return None

    def with_deleted(self):
        """获取所有记录（包括已删除）"""
        return super().get_queryset()

    def deleted_only(self):
        """仅获取已删除的记录"""
        return super().get_queryset().filter(is_deleted=True)


class User(AbstractBaseUser, PermissionsMixin, BaseModel):
    """
    用户模型
    支持多租户、手机号/邮箱登录
    """
    
    # 基本信息
    username = models.CharField(
        max_length=50,
        unique=True,
        verbose_name='用户名',
        help_text='用户登录名'
    )
    nickname = models.CharField(
        max_length=50,
        null=True,
        blank=True,
        verbose_name='昵称'
    )
    real_name = models.CharField(
        max_length=50,
        null=True,
        blank=True,
        verbose_name='真实姓名'
    )
    
    # 联系方式
    email = models.EmailField(
        null=True,
        blank=True,
        verbose_name='邮箱'
    )
    phone = models.CharField(
        max_length=20,
        null=True,
        blank=True,
        verbose_name='手机号'
    )
    
    # 头像
    avatar = models.ImageField(
        upload_to='user/avatars/',
        null=True,
        blank=True,
        verbose_name='头像'
    )
    
    # 性别
    gender = models.IntegerField(
        choices=[
            (0, '未知'),
            (1, '男'),
            (2, '女'),
        ],
        default=0,
        verbose_name='性别'
    )
    
    # 租户关联
    tenant_id = models.BigIntegerField(
        null=True,
        blank=True,
        verbose_name='租户ID',
        help_text='所属租户'
    )
    
    # 部门关联
    dept_id = models.BigIntegerField(
        null=True,
        blank=True,
        verbose_name='部门ID'
    )
    
    # 状态
    is_staff = models.BooleanField(
        default=False,
        verbose_name='员工状态'
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name='激活状态'
    )
    
    # 登录信息
    last_login_ip = models.CharField(
        max_length=50,
        null=True,
        blank=True,
        verbose_name='最后登录IP'
    )
    last_login_time = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='最后登录时间'
    )
    
    # 扩展信息
    config = models.JSONField(
        default=dict,
        verbose_name='用户配置'
    )
    
    objects = UserManager()
    
    USERNAME_FIELD = 'username'
    REQUIRED_FIELDS = []
    
    class Meta(BaseModel.Meta):
        db_table = 'sys_user'
        verbose_name = '用户'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['tenant_id']),
            models.Index(fields=['phone']),
            models.Index(fields=['email']),
        ]
    
    def __str__(self):
        return self.username
    
    @property
    def display_name(self):
        """显示名称"""
        return self.nickname or self.real_name or self.username
    
    def update_login_info(self, ip):
        """更新登录信息"""
        self.last_login_ip = ip
        self.last_login_time = timezone.now()
        self.save(update_fields=['last_login_ip', 'last_login_time'])


class UserProfile(models.Model):
    """
    用户详情
    存储用户的扩展信息
    """
    
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='profile',
        verbose_name='用户'
    )
    
    # 个人信息
    birthday = models.DateField(
        null=True,
        blank=True,
        verbose_name='生日'
    )
    id_card = models.CharField(
        max_length=18,
        null=True,
        blank=True,
        verbose_name='身份证号'
    )
    
    # 地址信息
    province = models.CharField(
        max_length=50,
        null=True,
        blank=True,
        verbose_name='省份'
    )
    city = models.CharField(
        max_length=50,
        null=True,
        blank=True,
        verbose_name='城市'
    )
    address = models.CharField(
        max_length=200,
        null=True,
        blank=True,
        verbose_name='详细地址'
    )
    
    # 工作信息
    job_number = models.CharField(
        max_length=50,
        null=True,
        blank=True,
        verbose_name='工号'
    )
    position = models.CharField(
        max_length=50,
        null=True,
        blank=True,
        verbose_name='职位'
    )
    
    # 签名
    signature = models.CharField(
        max_length=200,
        null=True,
        blank=True,
        verbose_name='个性签名'
    )
    
    class Meta:
        db_table = 'sys_user_profile'
        verbose_name = '用户详情'
        verbose_name_plural = verbose_name
    
    def __str__(self):
        return f'{self.user.username} 的详情'


class UserSocial(models.Model):
    """
    用户社交账号绑定
    """
    
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='social_accounts',
        verbose_name='用户'
    )
    
    # 社交平台
    platform = models.CharField(
        max_length=20,
        choices=[
            ('wechat', '微信'),
            ('wechat_open', '微信开放平台'),
            ('qq', 'QQ'),
            ('weibo', '微博'),
            ('dingtalk', '钉钉'),
            ('feishu', '飞书'),
        ],
        verbose_name='平台'
    )
    
    # 平台用户信息
    openid = models.CharField(
        max_length=100,
        verbose_name='OpenID'
    )
    unionid = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        verbose_name='UnionID'
    )
    
    # 绑定信息
    nickname = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        verbose_name='昵称'
    )
    avatar = models.URLField(
        null=True,
        blank=True,
        verbose_name='头像'
    )
    
    # 时间
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='绑定时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'sys_user_social'
        verbose_name = '用户社交账号'
        verbose_name_plural = verbose_name
        unique_together = ['platform', 'openid']
    
    def __str__(self):
        return f'{self.user.username} - {self.platform}'