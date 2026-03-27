"""
生产订单管理模块 - 数据模型
复用现有系统基础设施：BaseModel, TenantAwareModel, User, Product
"""
from django.db import models
from django.contrib.auth import get_user_model
from decimal import Decimal

from apps.core.models import BaseModel, TenantAwareModel

User = get_user_model()


class ProductionOrderStatus(models.TextChoices):
    """生产订单状态"""
    DRAFT = 'draft', '草稿'
    PENDING = 'pending', '待审核'
    CONFIRMED = 'confirmed', '已确认'
    IN_PROGRESS = 'in_progress', '生产中'
    COMPLETED = 'completed', '已完成'
    CANCELLED = 'cancelled', '已取消'


class ProductionOrder(TenantAwareModel):
    """
    生产订单主表
    复用 TenantAwareModel 实现 tenant_id 字段和多租户隔离
    """
    # 基本信息
    order_no = models.CharField(
        max_length=50,
        unique=True,
        verbose_name='生产单号'
    )
    order_date = models.DateField(
        verbose_name='下单日期'
    )
    planned_start_date = models.DateField(
        null=True,
        blank=True,
        verbose_name='计划开始日期'
    )
    planned_end_date = models.DateField(
        null=True,
        blank=True,
        verbose_name='计划完成日期'
    )
    actual_start_date = models.DateField(
        null=True,
        blank=True,
        verbose_name='实际开始日期'
    )
    actual_end_date = models.DateField(
        null=True,
        blank=True,
        verbose_name='实际完成日期'
    )

    # 关联销售订单
    sales_order_id = models.BigIntegerField(
        null=True,
        blank=True,
        verbose_name='销售订单ID'
    )

    # 状态
    status = models.CharField(
        max_length=20,
        choices=ProductionOrderStatus.choices,
        default=ProductionOrderStatus.DRAFT,
        verbose_name='订单状态'
    )

    # 优先级
    priority = models.CharField(
        max_length=20,
        choices=[
            ('low', '低'),
            ('normal', '普通'),
            ('high', '高'),
            ('urgent', '紧急'),
        ],
        default='normal',
        verbose_name='优先级'
    )

    # 审批信息
    approved_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='approved_production_orders',
        verbose_name='审批人'
    )
    approved_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='审批时间'
    )

    # 备注
    remarks = models.TextField(
        null=True,
        blank=True,
        verbose_name='备注'
    )

    class Meta(TenantAwareModel.Meta):
        db_table = 'production_order'
        verbose_name = '生产订单'
        verbose_name_plural = verbose_name
        ordering = ['-order_date', '-id']
        indexes = [
            models.Index(fields=['tenant_id', 'order_no']),
            models.Index(fields=['tenant_id', 'status']),
            models.Index(fields=['tenant_id', 'order_date']),
        ]

    def __str__(self):
        return self.order_no


class ProductionOrderItemStatus(models.TextChoices):
    """生产订单明细状态"""
    PENDING = 'pending', '待生产'
    IN_PROGRESS = 'in_progress', '生产中'
    COMPLETED = 'completed', '已完成'
    CANCELLED = 'cancelled', '已取消'
    PARTIALLY_CANCELLED = 'partially_cancelled', '部分取消'


class ProductionOrderItem(BaseModel):
    """
    生产订单明细
    复用 Product 模型
    支持与销售订单明细的一对一关联和取消处理
    """
    production_order = models.ForeignKey(
        ProductionOrder,
        on_delete=models.CASCADE,
        related_name='items',
        verbose_name='生产订单'
    )
    product = models.ForeignKey(
        'product_management.Product',
        on_delete=models.SET_NULL,
        null=True,
        related_name='production_items',
        verbose_name='产品'
    )

    # 产品信息快照
    product_code = models.CharField(
        max_length=50,
        verbose_name='产品编号'
    )
    product_name = models.CharField(
        max_length=200,
        verbose_name='产品名称'
    )
    specification = models.CharField(
        max_length=200,
        null=True,
        blank=True,
        verbose_name='规格型号'
    )
    unit = models.CharField(
        max_length=20,
        null=True,
        blank=True,
        verbose_name='单位'
    )

    # 关联销售订单明细（一对一）
    sales_order_item_id = models.BigIntegerField(
        null=True,
        blank=True,
        verbose_name='销售订单明细ID'
    )

    # 明细状态
    status = models.CharField(
        max_length=20,
        choices=ProductionOrderItemStatus.choices,
        default=ProductionOrderItemStatus.PENDING,
        verbose_name='明细状态'
    )

    # 数量
    planned_qty = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name='计划数量'
    )
    original_planned_qty = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.0'),
        verbose_name='原始计划数量'
    )
    completed_qty = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.0'),
        verbose_name='完成数量'
    )
    qualified_qty = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.0'),
        verbose_name='合格数量'
    )
    defective_qty = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.0'),
        verbose_name='次品数量'
    )
    cancelled_qty = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.0'),
        verbose_name='取消数量'
    )

    # 工序进度
    process_progress = models.IntegerField(
        default=0,
        verbose_name='工序进度(%)'
    )
    # 工序详细进度 (JSON格式: {"typeset": "finish", "carve": "process", ...})
    process_progress_detail = models.JSONField(
        default=dict,
        blank=True,
        verbose_name='工序详细进度'
    )

    # 取消相关
    cancel_reason = models.CharField(
        max_length=200,
        null=True,
        blank=True,
        verbose_name='取消原因'
    )
    cancelled_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='取消时间'
    )
    cancelled_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='cancelled_production_items',
        verbose_name='取消操作人'
    )

    remarks = models.TextField(
        null=True,
        blank=True,
        verbose_name='备注'
    )

    class Meta(BaseModel.Meta):
        db_table = 'production_order_item'
        verbose_name = '生产订单明细'
        verbose_name_plural = verbose_name
        ordering = ['production_order', 'id']

    def __str__(self):
        return f'{self.production_order.order_no} - {self.product_name}'

    @property
    def completion_rate(self):
        """完成率"""
        if self.planned_qty == 0:
            return 0
        return (self.completed_qty / self.planned_qty) * 100

    @property
    def qualification_rate(self):
        """合格率"""
        if self.completed_qty == 0:
            return 0
        return (self.qualified_qty / self.completed_qty) * 100


class ProductionProgressLog(BaseModel):
    """
    生产进度日志
    """
    production_order = models.ForeignKey(
        ProductionOrder,
        on_delete=models.CASCADE,
        related_name='progress_logs',
        verbose_name='生产订单'
    )
    order_item = models.ForeignKey(
        ProductionOrderItem,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='progress_logs',
        verbose_name='订单明细'
    )
    process_name = models.CharField(
        max_length=100,
        verbose_name='工序名称'
    )
    progress = models.IntegerField(
        default=0,
        verbose_name='进度(%)'
    )
    completed_qty = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.0'),
        verbose_name='完成数量'
    )
    operator = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name='操作人'
    )
    remarks = models.TextField(
        null=True,
        blank=True,
        verbose_name='备注'
    )

    class Meta(BaseModel.Meta):
        db_table = 'production_progress_log'
        verbose_name = '生产进度日志'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.production_order.order_no} - {self.process_name}'


class QualityCheck(BaseModel):
    """
    质量检查记录
    """
    class CheckResult(models.TextChoices):
        PASS = 'pass', '合格'
        FAIL = 'fail', '不合格'
        PENDING = 'pending', '待定'

    production_order = models.ForeignKey(
        ProductionOrder,
        on_delete=models.CASCADE,
        related_name='quality_checks',
        verbose_name='生产订单'
    )
    order_item = models.ForeignKey(
        ProductionOrderItem,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='quality_checks',
        verbose_name='订单明细'
    )
    check_date = models.DateTimeField(
        verbose_name='检查日期'
    )
    check_type = models.CharField(
        max_length=50,
        verbose_name='检查类型'
    )
    check_qty = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name='检查数量'
    )
    qualified_qty = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.0'),
        verbose_name='合格数量'
    )
    defective_qty = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.0'),
        verbose_name='次品数量'
    )
    result = models.CharField(
        max_length=20,
        choices=CheckResult.choices,
        default=CheckResult.PENDING,
        verbose_name='检查结果'
    )
    photos = models.JSONField(
        default=list,
        blank=True,
        verbose_name='检查照片'
    )
    inspector = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name='检查人'
    )
    remarks = models.TextField(
        null=True,
        blank=True,
        verbose_name='备注'
    )

    class Meta(BaseModel.Meta):
        db_table = 'production_quality_check'
        verbose_name = '质量检查记录'
        verbose_name_plural = verbose_name
        ordering = ['-check_date']

    def __str__(self):
        return f'{self.production_order.order_no} - {self.check_type}'

    @property
    def qualification_rate(self):
        """合格率"""
        if self.check_qty == 0:
            return 0
        return (self.qualified_qty / self.check_qty) * 100


class MaterialUsage(BaseModel):
    """
    物料使用记录
    """
    production_order = models.ForeignKey(
        ProductionOrder,
        on_delete=models.CASCADE,
        related_name='material_usages',
        verbose_name='生产订单'
    )
    material_code = models.CharField(
        max_length=50,
        verbose_name='物料编码'
    )
    material_name = models.CharField(
        max_length=200,
        verbose_name='物料名称'
    )
    specification = models.CharField(
        max_length=200,
        null=True,
        blank=True,
        verbose_name='规格型号'
    )
    unit = models.CharField(
        max_length=20,
        null=True,
        blank=True,
        verbose_name='单位'
    )
    planned_qty = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.0'),
        verbose_name='计划用量'
    )
    actual_qty = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name='实际用量'
    )
    usage_date = models.DateField(
        verbose_name='领用日期'
    )
    operator = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name='操作人'
    )
    remarks = models.TextField(
        null=True,
        blank=True,
        verbose_name='备注'
    )

    class Meta(BaseModel.Meta):
        db_table = 'production_material_usage'
        verbose_name = '物料使用记录'
        verbose_name_plural = verbose_name
        ordering = ['-usage_date']

    def __str__(self):
        return f'{self.production_order.order_no} - {self.material_name}'

    @property
    def usage_variance(self):
        """用量差异"""
        return self.actual_qty - self.planned_qty


class ProductionMaterial(TenantAwareModel):
    """
    生产资料库
    存储产品设计、生产相关的资料文件，可复用
    """
    # 资料类型
    MATERIAL_TYPE_CHOICES = [
        ('design', '设计文件'),
        ('cad', 'CAD图纸'),
        ('image', '图片'),
        ('document', '文档'),
        ('video', '视频'),
        ('other', '其他'),
    ]

    # 基本信息
    name = models.CharField(
        max_length=200,
        verbose_name='资料名称'
    )
    material_type = models.CharField(
        max_length=20,
        choices=MATERIAL_TYPE_CHOICES,
        default='other',
        verbose_name='资料类型'
    )

    # 关联产品（可选，为空表示通用资料）
    product_id = models.IntegerField(
        null=True,
        blank=True,
        verbose_name='产品ID'
    )
    product_name = models.CharField(
        max_length=200,
        null=True,
        blank=True,
        verbose_name='产品名称'
    )
    product_code = models.CharField(
        max_length=50,
        null=True,
        blank=True,
        verbose_name='产品编码'
    )

    # 文件信息
    file_url = models.CharField(
        max_length=500,
        verbose_name='文件路径'
    )
    file_name = models.CharField(
        max_length=200,
        verbose_name='文件名'
    )
    file_size = models.BigIntegerField(
        default=0,
        verbose_name='文件大小(字节)'
    )

    # 参数信息（JSON格式，存储设计参数、生产参数等）
    parameters = models.JSONField(
        default=dict,
        blank=True,
        verbose_name='参数信息'
    )

    # 生产备注
    production_remarks = models.TextField(
        null=True,
        blank=True,
        verbose_name='生产备注'
    )

    # 是否为模板（可复用的资料）
    is_template = models.BooleanField(
        default=False,
        verbose_name='是否为模板'
    )

    # 使用次数
    usage_count = models.IntegerField(
        default=0,
        verbose_name='使用次数'
    )

    # 创建人
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name='创建人'
    )

    class Meta(TenantAwareModel.Meta):
        db_table = 'production_material'
        verbose_name = '生产资料'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return self.name


class ProductionItemMaterial(BaseModel):
    """
    生产明细资料关联
    记录每次生产使用的资料
    """
    production_item = models.ForeignKey(
        'ProductionOrderItem',
        on_delete=models.CASCADE,
        related_name='materials',
        verbose_name='生产明细'
    )
    material = models.ForeignKey(
        ProductionMaterial,
        on_delete=models.SET_NULL,
        null=True,
        related_name='item_usages',
        verbose_name='资料'
    )

    # 快照资料信息（防止资料被删除后无法查看）
    material_name = models.CharField(
        max_length=200,
        verbose_name='资料名称'
    )
    material_type = models.CharField(
        max_length=20,
        verbose_name='资料类型'
    )
    file_url = models.CharField(
        max_length=500,
        verbose_name='文件路径'
    )
    parameters = models.JSONField(
        default=dict,
        blank=True,
        verbose_name='参数信息'
    )
    production_remarks = models.TextField(
        null=True,
        blank=True,
        verbose_name='生产备注'
    )

    class Meta(BaseModel.Meta):
        db_table = 'production_item_material'
        verbose_name = '生产明细资料'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.production_item} - {self.material_name}'