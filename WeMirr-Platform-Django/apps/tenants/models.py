"""
WeMirr Platform Django - 租户模型
基于字段级隔离的多租户实现（适用于 MySQL）
"""
from django.db import models
from apps.core.models import BaseModel


class Tenant(BaseModel):
    """
    租户模型
    基于字段级隔离，适用于 MySQL
    """

    # 租户基本信息
    name = models.CharField(
        max_length=100,
        verbose_name='租户名称',
        help_text='租户显示名称'
    )
    code = models.CharField(
        max_length=50,
        unique=True,
        verbose_name='租户编码',
        help_text='租户唯一标识'
    )

    # 联系信息
    contact_name = models.CharField(
        max_length=50,
        verbose_name='联系人',
        null=True,
        blank=True
    )
    contact_phone = models.CharField(
        max_length=20,
        verbose_name='联系电话',
        null=True,
        blank=True
    )
    contact_email = models.EmailField(
        verbose_name='联系邮箱',
        null=True,
        blank=True
    )

    # 地址信息
    province = models.CharField(
        max_length=50,
        verbose_name='省份',
        null=True,
        blank=True
    )
    city = models.CharField(
        max_length=50,
        verbose_name='城市',
        null=True,
        blank=True
    )
    address = models.CharField(
        max_length=200,
        verbose_name='详细地址',
        null=True,
        blank=True
    )

    # 租户状态
    status = models.IntegerField(
        choices=[
            (0, '禁用'),
            (1, '启用'),
            (2, '试用'),
            (3, '欠费'),
        ],
        default=1,
        verbose_name='租户状态'
    )

    # 套餐信息
    package = models.CharField(
        max_length=50,
        default='standard',
        verbose_name='套餐类型'
    )
    expire_time = models.DateTimeField(
        verbose_name='过期时间',
        null=True,
        blank=True
    )

    # 配置信息
    config = models.JSONField(
        default=dict,
        verbose_name='租户配置',
        help_text='租户自定义配置'
    )

    # Logo
    logo = models.ImageField(
        upload_to='tenant/logos/',
        null=True,
        blank=True,
        verbose_name='租户Logo'
    )

    class Meta(BaseModel.Meta):
        db_table = 'sys_tenant'
        verbose_name = '租户'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return self.name

    @property
    def is_active(self):
        """租户是否可用"""
        return self.status == 1


class TenantDomain(BaseModel):
    """
    租户域名模型
    租户与域名的绑定关系
    """

    domain = models.CharField(
        max_length=253,
        unique=True,
        db_index=True,
        verbose_name='域名'
    )

    tenant = models.ForeignKey(
        Tenant,
        on_delete=models.CASCADE,
        related_name='domains',
        verbose_name='租户'
    )

    is_primary = models.BooleanField(
        default=True,
        verbose_name='主域名'
    )

    class Meta(BaseModel.Meta):
        db_table = 'sys_tenant_domain'
        verbose_name = '租户域名'
        verbose_name_plural = verbose_name

    def __str__(self):
        return self.domain


class TenantConfig(models.Model):
    """
    租户配置表
    存储租户级别的配置项
    """

    tenant = models.OneToOneField(
        Tenant,
        on_delete=models.CASCADE,
        related_name='tenant_config',
        verbose_name='租户'
    )

    # 功能开关
    features = models.JSONField(
        default=dict,
        verbose_name='功能开关'
    )

    # 界面配置
    ui_config = models.JSONField(
        default=dict,
        verbose_name='界面配置'
    )

    # 业务配置
    business_config = models.JSONField(
        default=dict,
        verbose_name='业务配置'
    )

    class Meta:
        db_table = 'sys_tenant_config'
        verbose_name = '租户配置'
        verbose_name_plural = verbose_name

    def __str__(self):
        return f'{self.tenant.name} 配置'