"""
客户管理模块 - 数据模型
复用现有系统基础设施：BaseModel, TenantAwareModel, User
"""
from django.db import models
from django.contrib.auth import get_user_model
from decimal import Decimal

from apps.core.models import BaseModel, TenantAwareModel

User = get_user_model()


class CustomerType(models.TextChoices):
    """客户类型"""
    INDIVIDUAL = 'individual', '个人客户'
    COMPANY = 'company', '企业客户'
    WHOLESALER = 'wholesaler', '批发商'
    RETAILER = 'retailer', '零售商'
    SUPPLIER = 'supplier', '供应商'


class CustomerStatus(models.TextChoices):
    """客户状态"""
    ACTIVE = 'active', '正常'
    INACTIVE = 'inactive', '禁用'
    PENDING = 'pending', '待审核'


class CustomerLevel(models.TextChoices):
    """客户等级"""
    VIP = 'vip', 'VIP客户'
    IMPORTANT = 'important', '重要客户'
    NORMAL = 'normal', '普通客户'
    POTENTIAL = 'potential', '潜在客户'


class Customer(TenantAwareModel):
    """
    客户主表
    复用 TenantAwareModel 实现 tenant_id 字段和多租户隔离
    """
    # 基本信息
    customer_code = models.CharField(
        max_length=50,
        unique=True,
        verbose_name='客户编号',
        help_text='系统自动生成或手动输入'
    )
    customer_name = models.CharField(
        max_length=100,
        verbose_name='客户名称'
    )
    customer_type = models.CharField(
        max_length=20,
        choices=CustomerType.choices,
        default=CustomerType.INDIVIDUAL,
        verbose_name='客户类型'
    )

    # 联系信息
    contact_person = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        verbose_name='联系人'
    )
    phone = models.CharField(
        max_length=20,
        verbose_name='联系电话'
    )
    mobile = models.CharField(
        max_length=20,
        null=True,
        blank=True,
        verbose_name='手机号码'
    )
    email = models.EmailField(
        null=True,
        blank=True,
        verbose_name='邮箱'
    )
    wechat_id = models.CharField(
        max_length=50,
        null=True,
        blank=True,
        verbose_name='微信号'
    )
    wechat_nickname = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        verbose_name='微信昵称'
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
    district = models.CharField(
        max_length=50,
        null=True,
        blank=True,
        verbose_name='区县'
    )
    address = models.TextField(
        null=True,
        blank=True,
        verbose_name='详细地址'
    )

    # 状态与等级
    status = models.CharField(
        max_length=20,
        choices=CustomerStatus.choices,
        default=CustomerStatus.ACTIVE,
        verbose_name='客户状态'
    )
    customer_level = models.CharField(
        max_length=20,
        choices=CustomerLevel.choices,
        default=CustomerLevel.NORMAL,
        verbose_name='客户等级'
    )
    customer_value_score = models.IntegerField(
        default=0,
        verbose_name='价值评分'
    )

    # 财务信息
    credit_limit = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0'),
        verbose_name='信用额度'
    )
    current_debt = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0'),
        verbose_name='当前欠款'
    )
    payment_method = models.CharField(
        max_length=20,
        choices=[
            ('cash', '现金交易'),
            ('credit', '记账交易'),
            ('mixed', '混合交易'),
        ],
        default='cash',
        verbose_name='默认付款方式'
    )
    credit_period = models.CharField(
        max_length=20,
        choices=[
            ('on_delivery', '交货付款'),
            ('net_30', '30天账期'),
            ('net_60', '60天账期'),
            ('net_90', '90天账期'),
            ('monthly', '月结'),
            ('quarterly', '季结'),
            ('custom', '自定义'),
        ],
        default='net_30',
        verbose_name='账期类型'
    )

    # 统计信息
    total_orders = models.IntegerField(
        default=0,
        verbose_name='订单总数'
    )
    total_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0'),
        verbose_name='订单总金额'
    )

    # 标签
    customer_tags = models.JSONField(
        default=list,
        blank=True,
        verbose_name='客户标签'
    )

    # 企业信息
    company_name = models.CharField(
        max_length=200,
        null=True,
        blank=True,
        verbose_name='公司名称'
    )
    tax_number = models.CharField(
        max_length=50,
        null=True,
        blank=True,
        verbose_name='税号'
    )
    bank_name = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        verbose_name='开户银行'
    )
    bank_account = models.CharField(
        max_length=50,
        null=True,
        blank=True,
        verbose_name='银行账号'
    )

    # 备注
    remarks = models.TextField(
        null=True,
        blank=True,
        verbose_name='备注'
    )

    class Meta(TenantAwareModel.Meta):
        db_table = 'customer'
        verbose_name = '客户'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['tenant_id', 'customer_code']),
            models.Index(fields=['tenant_id', 'customer_name']),
            models.Index(fields=['tenant_id', 'customer_type']),
            models.Index(fields=['tenant_id', 'status']),
            models.Index(fields=['tenant_id', 'phone']),
        ]

    def __str__(self):
        return f'{self.customer_code} - {self.customer_name}'

    @property
    def available_credit(self):
        """可用信用额度"""
        return self.credit_limit - self.current_debt

    @property
    def is_overdue(self):
        """是否逾期"""
        return self.current_debt > self.credit_limit

    @property
    def full_address(self):
        """完整地址"""
        parts = [self.province, self.city, self.district, self.address]
        return ''.join(filter(None, parts))


class CustomerContact(BaseModel):
    """
    客户联系人
    """
    customer = models.ForeignKey(
        Customer,
        on_delete=models.CASCADE,
        related_name='contacts',
        verbose_name='所属客户'
    )
    contact_name = models.CharField(
        max_length=100,
        verbose_name='联系人姓名'
    )
    contact_title = models.CharField(
        max_length=50,
        null=True,
        blank=True,
        verbose_name='职位'
    )
    department = models.CharField(
        max_length=50,
        null=True,
        blank=True,
        verbose_name='部门'
    )
    phone = models.CharField(
        max_length=20,
        null=True,
        blank=True,
        verbose_name='电话'
    )
    mobile = models.CharField(
        max_length=20,
        verbose_name='手机'
    )
    email = models.EmailField(
        null=True,
        blank=True,
        verbose_name='邮箱'
    )
    is_primary = models.BooleanField(
        default=False,
        verbose_name='是否主联系人'
    )
    remarks = models.TextField(
        null=True,
        blank=True,
        verbose_name='备注'
    )

    class Meta(BaseModel.Meta):
        db_table = 'customer_contact'
        verbose_name = '客户联系人'
        verbose_name_plural = verbose_name
        ordering = ['-is_primary', '-id']

    def __str__(self):
        return f'{self.customer.customer_name} - {self.contact_name}'


class ChatType(models.TextChoices):
    """沟通类型"""
    PHONE = 'phone', '电话'
    WECHAT = 'wechat', '微信'
    EMAIL = 'email', '邮件'
    VISIT = 'visit', '拜访'
    OTHER = 'other', '其他'


class ChatLog(BaseModel):
    """
    沟通记录
    """


    customer = models.ForeignKey(
        Customer,
        on_delete=models.CASCADE,
        related_name='chat_logs',
        verbose_name='客户'
    )
    chat_type = models.CharField(
        max_length=20,
        choices=ChatType.choices,
        verbose_name='沟通类型'
    )
    chat_date = models.DateTimeField(
        verbose_name='沟通时间'
    )
    content = models.TextField(
        null=True,
        blank=True,
        verbose_name='沟通内容'
    )
    screenshots = models.JSONField(
        default=list,
        blank=True,
        verbose_name='聊天截图'
    )
    operator = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name='操作人'
    )
    is_important = models.BooleanField(
        default=False,
        verbose_name='重要标记'
    )

    class Meta(BaseModel.Meta):
        db_table = 'customer_chat_log'
        verbose_name = '沟通记录'
        verbose_name_plural = verbose_name
        ordering = ['-chat_date']

    def __str__(self):
        return f'{self.customer.customer_name} - {self.chat_type}'


class FollowUp(BaseModel):
    """
    跟进记录
    """
    class FollowUpStatus(models.TextChoices):
        PENDING = 'pending', '待跟进'
        COMPLETED = 'completed', '已完成'
        CANCELLED = 'cancelled', '已取消'

    customer = models.ForeignKey(
        Customer,
        on_delete=models.CASCADE,
        related_name='follow_ups',
        verbose_name='客户'
    )
    follow_date = models.DateTimeField(
        verbose_name='跟进时间'
    )
    follow_type = models.CharField(
        max_length=50,
        verbose_name='跟进类型'
    )
    follow_result = models.TextField(
        null=True,
        blank=True,
        verbose_name='跟进结果'
    )
    next_follow_date = models.DateField(
        null=True,
        blank=True,
        verbose_name='下次跟进日期'
    )
    status = models.CharField(
        max_length=20,
        choices=FollowUpStatus.choices,
        default=FollowUpStatus.PENDING,
        verbose_name='跟进状态'
    )
    operator = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name='跟进人'
    )
    remarks = models.TextField(
        null=True,
        blank=True,
        verbose_name='备注'
    )

    class Meta(BaseModel.Meta):
        db_table = 'customer_follow_up'
        verbose_name = '跟进记录'
        verbose_name_plural = verbose_name
        ordering = ['-follow_date']

    def __str__(self):
        return f'{self.customer.customer_name} - {self.follow_date}'


class CustomerTag(BaseModel):
    """
    客户标签
    """
    name = models.CharField(
        max_length=50,
        unique=True,
        verbose_name='标签名称'
    )
    color = models.CharField(
        max_length=7,
        default='#1890ff',
        verbose_name='标签颜色'
    )
    count = models.IntegerField(
        default=0,
        verbose_name='使用次数'
    )
    description = models.TextField(
        null=True,
        blank=True,
        verbose_name='标签描述'
    )

    class Meta(BaseModel.Meta):
        db_table = 'customer_tag'
        verbose_name = '客户标签'
        verbose_name_plural = verbose_name
        ordering = ['-count', '-id']

    def __str__(self):
        return self.name