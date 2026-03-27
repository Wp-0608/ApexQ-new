"""
销售订单管理模块 - 数据模型
复用现有系统基础设施：BaseModel, TenantAwareModel, User, Customer, Product
"""
from django.db import models
from django.contrib.auth import get_user_model
from decimal import Decimal

from apps.core.models import BaseModel, TenantAwareModel

User = get_user_model()


class SalesOrderStatus(models.TextChoices):
    """销售订单状态"""
    DRAFT = 'draft', '草稿'
    PENDING = 'pending', '待审核'
    CONFIRMED = 'confirmed', '已确认'
    PRODUCTION = 'production', '生产中'
    SHIPPED = 'shipped', '已发货'
    COMPLETED = 'completed', '已完成'
    CANCELLED = 'cancelled', '已取消'


class PaymentStatus(models.TextChoices):
    """付款状态"""
    UNPAID = 'unpaid', '未付款'
    PARTIAL = 'partial', '部分付款'
    PAID = 'paid', '已付清'


class SalesOrder(TenantAwareModel):
    """
    销售订单主表
    复用 TenantAwareModel 实现 tenant_id 字段和多租户隔离
    复用 Customer 模型作为客户
    """
    # 基本信息
    order_no = models.CharField(
        max_length=50,
        unique=True,
        verbose_name='订单编号'
    )
    order_date = models.DateField(
        verbose_name='订单日期'
    )
    delivery_date = models.DateField(
        null=True,
        blank=True,
        verbose_name='交货日期'
    )

    # 客户信息（复用Customer模型）
    customer = models.ForeignKey(
        'customer_management.Customer',
        on_delete=models.SET_NULL,
        null=True,
        related_name='sales_orders',
        verbose_name='客户'
    )
    customer_contact = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        verbose_name='客户联系人'
    )
    customer_phone = models.CharField(
        max_length=20,
        null=True,
        blank=True,
        verbose_name='客户电话'
    )
    delivery_address = models.TextField(
        null=True,
        blank=True,
        verbose_name='收货地址'
    )

    # 状态
    status = models.CharField(
        max_length=20,
        choices=SalesOrderStatus.choices,
        default=SalesOrderStatus.PENDING,
        verbose_name='订单状态'
    )

    # 金额信息
    total_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0'),
        verbose_name='订单总额'
    )
    discount_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0'),
        verbose_name='优惠金额'
    )
    tax_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0'),
        verbose_name='税额'
    )
    paid_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0'),
        verbose_name='已付金额'
    )
    # 定金
    deposit_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0'),
        verbose_name='定金金额'
    )
    # 付款状态
    payment_status = models.CharField(
        max_length=20,
        choices=PaymentStatus.choices,
        default=PaymentStatus.UNPAID,
        verbose_name='付款状态'
    )
    # 账期月份（格式：YYYY-MM，如 2024-03 表示3月份结算）
    settlement_month = models.CharField(
        max_length=7,
        null=True,
        blank=True,
        verbose_name='账期月份',
        help_text='格式：YYYY-MM，如 2024-03'
    )
    
    # 对账单关联（防止交叉污染）
    statement_id = models.BigIntegerField(
        null=True,
        blank=True,
        verbose_name='对账单 ID'
    )
    statement_no = models.CharField(
        max_length=50,
        null=True,
        blank=True,
        verbose_name='对账单号'
    )

    # 销售人员
    sales_person = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='sales_orders',
        verbose_name='销售人员'
    )

    # 审批信息
    approved_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='approved_sales_orders',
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
        db_table = 'sales_order'
        verbose_name = '销售订单'
        verbose_name_plural = verbose_name
        ordering = ['-order_date', '-id']
        indexes = [
            models.Index(fields=['tenant_id', 'order_no']),
            models.Index(fields=['tenant_id', 'customer']),
            models.Index(fields=['tenant_id', 'status']),
            models.Index(fields=['tenant_id', 'order_date']),
        ]

    def __str__(self):
        return self.order_no

    @property
    def unpaid_amount(self):
        """未付金额"""
        return self.total_amount - self.paid_amount

    @property
    def is_paid(self):
        """是否已付款"""
        return self.paid_amount >= self.total_amount


class SalesOrderItemStatus(models.TextChoices):
    """销售订单明细状态"""
    PENDING = 'pending', '待处理'
    PRODUCTION = 'production', '生产中'
    READY = 'ready', '待发货'
    SHIPPED = 'shipped', '已发货'
    CANCELLED = 'cancelled', '已取消'
    RETURNED = 'returned', '已退货'


class SalesOrderItem(BaseModel):
    """
    销售订单明细
    复用 Product 和 ProductSpecification 模型
    支持明细级别的生产订单关联和取消处理
    """
    sales_order = models.ForeignKey(
        SalesOrder,
        on_delete=models.CASCADE,
        related_name='items',
        verbose_name='销售订单'
    )
    product = models.ForeignKey(
        'product_management.Product',
        on_delete=models.SET_NULL,
        null=True,
        related_name='sales_order_items',
        verbose_name='产品'
    )
    specification = models.ForeignKey(
        'product_management.ProductSpecification',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='sales_order_items',
        verbose_name='规格'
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
    spec_name = models.CharField(
        max_length=200,
        null=True,
        blank=True,
        verbose_name='规格名称'
    )
    unit = models.CharField(
        max_length=20,
        null=True,
        blank=True,
        verbose_name='单位'
    )

    # 数量与价格
    quantity = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name='数量'
    )
    shipped_qty = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0'),
        verbose_name='已发货数量'
    )
    unit_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name='单价'
    )
    discount_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('0'),
        verbose_name='折扣率(%)'
    )
    line_total = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0'),
        verbose_name='行总计'
    )

    # 明细状态（支持单独取消）
    status = models.CharField(
        max_length=20,
        choices=SalesOrderItemStatus.choices,
        default=SalesOrderItemStatus.PENDING,
        verbose_name='明细状态'
    )

    # 生产关联（明细级别关联）
    production_order_id = models.BigIntegerField(
        null=True,
        blank=True,
        verbose_name='生产订单ID'
    )
    production_order_item_id = models.BigIntegerField(
        null=True,
        blank=True,
        verbose_name='生产订单明细ID'
    )

    # 库存来源追踪
    stock_source = models.CharField(
        max_length=20,
        choices=[
            ('stock', '库存发货'),
            ('production', '生产发货'),
            ('mixed', '混合来源'),
        ],
        null=True,
        blank=True,
        verbose_name='库存来源'
    )
    stock_qty = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0'),
        verbose_name='库存发货数量'
    )
    production_qty = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0'),
        verbose_name='生产发货数量'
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
        related_name='cancelled_sales_items',
        verbose_name='取消操作人'
    )

    remarks = models.TextField(
        null=True,
        blank=True,
        verbose_name='备注'
    )

    class Meta(BaseModel.Meta):
        db_table = 'sales_order_item'
        verbose_name = '销售订单明细'
        verbose_name_plural = verbose_name
        ordering = ['sales_order', 'id']

    def __str__(self):
        return f'{self.sales_order.order_no} - {self.product_name}'

    @property
    def unshipped_qty(self):
        """未发货数量"""
        return self.quantity - self.shipped_qty


class DeliveryRecord(BaseModel):
    """
    发货记录
    """
    sales_order = models.ForeignKey(
        SalesOrder,
        on_delete=models.CASCADE,
        related_name='deliveries',
        verbose_name='销售订单'
    )
    delivery_no = models.CharField(
        max_length=50,
        verbose_name='发货单号'
    )
    delivery_date = models.DateField(
        verbose_name='发货日期'
    )
    logistics_company = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        verbose_name='物流公司'
    )
    tracking_no = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        verbose_name='物流单号'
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
        db_table = 'sales_delivery'
        verbose_name = '发货记录'
        verbose_name_plural = verbose_name
        ordering = ['-delivery_date']

    def __str__(self):
        return f'{self.sales_order.order_no} - {self.delivery_no}'


class DeliveryItem(BaseModel):
    """
    发货明细
    """
    delivery = models.ForeignKey(
        DeliveryRecord,
        on_delete=models.CASCADE,
        related_name='items',
        verbose_name='发货记录'
    )
    order_item = models.ForeignKey(
        SalesOrderItem,
        on_delete=models.SET_NULL,
        null=True,
        related_name='delivery_items',
        verbose_name='订单明细'
    )
    quantity = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name='发货数量'
    )

    class Meta(BaseModel.Meta):
        db_table = 'sales_delivery_item'
        verbose_name = '发货明细'
        verbose_name_plural = verbose_name


class StatementType(models.TextChoices):
    """对账单类型"""
    SINGLE = 'single', '单客户'
    BATCH = 'batch', '批量生成'


class StatementStatus(models.TextChoices):
    """对账单状态"""
    PENDING = 'pending', '待确认'
    CONFIRMED = 'confirmed', '已确认'
    SETTLED = 'settled', '已结算'


class StatementPaymentStatus(models.TextChoices):
    """对账单付款状态"""
    UNPAID = 'unpaid', '未付款'
    PARTIAL = 'partial', '部分付款'
    PAID = 'paid', '已付清'


class Statement(TenantAwareModel):
    """
    对账单
    复用 TenantAwareModel 实现 tenant_id 字段和多租户隔离
    """
    statement_no = models.CharField(
        max_length=50,
        verbose_name='对账单号'
    )
    customer = models.ForeignKey(
        'customer_management.Customer',
        on_delete=models.SET_NULL,
        null=True,
        related_name='statements',
        verbose_name='客户'
    )
    statement_date = models.DateField(
        verbose_name='对账日期'
    )
    period_start = models.DateField(
        verbose_name='账期开始'
    )
    period_end = models.DateField(
        verbose_name='账期结束'
    )
    
    # 对账单类型
    statement_type = models.CharField(
        max_length=20,
        choices=StatementType.choices,
        default=StatementType.SINGLE,
        verbose_name='对账单类型'
    )
    
    # 批次号（批量生成时共用）
    batch_no = models.CharField(
        max_length=50,
        null=True,
        blank=True,
        verbose_name='批次号'
    )
    
    # 金额信息
    total_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0'),
        verbose_name='对账金额'
    )
    paid_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0'),
        verbose_name='已付金额'
    )
    
    # 付款状态
    payment_status = models.CharField(
        max_length=20,
        choices=StatementPaymentStatus.choices,
        default=StatementPaymentStatus.UNPAID,
        verbose_name='付款状态'
    )
    
    # 状态（待确认/已确认/已结算）
    status = models.CharField(
        max_length=20,
        choices=StatementStatus.choices,
        default=StatementStatus.PENDING,
        verbose_name='状态'
    )
    confirmed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='confirmed_statements',
        verbose_name='确认人'
    )
    confirmed_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='确认时间'
    )
    remarks = models.TextField(
        null=True,
        blank=True,
        verbose_name='备注'
    )

    class Meta(TenantAwareModel.Meta):
        db_table = 'sales_statement'
        verbose_name = '对账单'
        verbose_name_plural = verbose_name
        ordering = ['-statement_date']
        indexes = [
            models.Index(fields=['tenant_id', 'customer']),
            models.Index(fields=['tenant_id', 'statement_date']),
            models.Index(fields=['tenant_id', 'payment_status']),
            models.Index(fields=['batch_no']),
        ]

    def __str__(self):
        return self.statement_no
    
    @property
    def unpaid_amount(self):
        """未付金额"""
        return self.total_amount - self.paid_amount
    
    @property
    def is_paid(self):
        """是否已付款"""
        return self.paid_amount >= self.total_amount
    
    def update_payment_status(self):
        """更新付款状态"""
        if self.paid_amount <= 0:
            self.payment_status = StatementPaymentStatus.UNPAID
        elif self.paid_amount >= self.total_amount:
            self.payment_status = StatementPaymentStatus.PAID
        else:
            self.payment_status = StatementPaymentStatus.PARTIAL


class PaymentRecord(BaseModel):
    """
    付款记录（录入即生效）
    """
    class PaymentMethod(models.TextChoices):
        CASH = 'cash', '现金'
        BANK = 'bank', '银行转账'
        ALIPAY = 'alipay', '支付宝'
        WECHAT = 'wechat', '微信'
        OTHER = 'other', '其他'

    class PaymentType(models.TextChoices):
        DEPOSIT = 'deposit', '定金'
        BALANCE = 'balance', '尾款'
        FULL = 'full', '全款'

    sales_order = models.ForeignKey(
        SalesOrder,
        on_delete=models.CASCADE,
        related_name='payments',
        verbose_name='销售订单'
    )
    payment_no = models.CharField(
        max_length=50,
        verbose_name='付款单号'
    )
    payment_type = models.CharField(
        max_length=20,
        choices=PaymentType.choices,
        default=PaymentType.BALANCE,
        verbose_name='付款类型'
    )
    payment_method = models.CharField(
        max_length=20,
        choices=PaymentMethod.choices,
        verbose_name='付款方式'
    )
    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name='付款金额'
    )
    payment_date = models.DateTimeField(
        verbose_name='付款时间'
    )
    voucher_no = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        verbose_name='凭证号'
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
        db_table = 'sales_payment'
        verbose_name = '付款记录'
        verbose_name_plural = verbose_name
        ordering = ['-payment_date']

    def __str__(self):
        return f'{self.sales_order.order_no} - {self.payment_no}'


class OrderAuditLog(BaseModel):
    """
    订单操作日志
    """
    class ActionType(models.TextChoices):
        CREATE = 'create', '创建订单'
        UPDATE = 'update', '更新订单'
        DELETE = 'delete', '删除订单'
        STATUS_CHANGE = 'status_change', '状态变更'
        PRICE_CHANGE = 'price_change', '价格修改'
        QUANTITY_CHANGE = 'quantity_change', '数量修改'

    order = models.ForeignKey(
        SalesOrder,
        on_delete=models.CASCADE,
        related_name='audit_logs',
        verbose_name='订单'
    )
    action_type = models.CharField(
        max_length=20,
        choices=ActionType.choices,
        verbose_name='操作类型'
    )
    field_name = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        verbose_name='字段名称'
    )
    old_value = models.TextField(
        null=True,
        blank=True,
        verbose_name='旧值'
    )
    new_value = models.TextField(
        null=True,
        blank=True,
        verbose_name='新值'
    )
    operator = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name='操作人'
    )
    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True,
        verbose_name='IP地址'
    )
    remarks = models.TextField(
        null=True,
        blank=True,
        verbose_name='备注'
    )

    class Meta(BaseModel.Meta):
        db_table = 'sales_order_audit_log'
        verbose_name = '订单操作日志'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.order.order_no} - {self.get_action_type_display()}'  # type: ignore


class StatementAuditLog(BaseModel):
    """
    对账单操作日志
    """
    class ActionType(models.TextChoices):
        CREATE = 'create', '创建对账单'
        UPDATE = 'update', '更新对账单'
        DELETE = 'delete', '删除对账单'
        STATUS_CHANGE = 'status_change', '状态变更'
        PAYMENT = 'payment', '付款'

    statement = models.ForeignKey(
        'Statement',
        on_delete=models.CASCADE,
        related_name='audit_logs',
        verbose_name='对账单'
    )
    action_type = models.CharField(
        max_length=20,
        choices=ActionType.choices,
        verbose_name='操作类型'
    )
    field_name = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        verbose_name='字段名称'
    )
    old_value = models.TextField(
        null=True,
        blank=True,
        verbose_name='旧值'
    )
    new_value = models.TextField(
        null=True,
        blank=True,
        verbose_name='新值'
    )
    operator = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name='操作人'
    )
    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True,
        verbose_name='IP 地址'
    )
    remarks = models.TextField(
        null=True,
        blank=True,
        verbose_name='备注'
    )

    class Meta(BaseModel.Meta):
        db_table = 'sales_statement_audit_log'
        verbose_name = '对账单操作日志'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.statement.statement_no} - {self.get_action_type_display()}'  # type: ignore


class PaymentReminder(BaseModel):
    """催款记录"""

    class ReminderType(models.TextChoices):
        AUTO = 'auto', '系统自动'
        MANUAL = 'manual', '人工催款'

    class ReminderMethod(models.TextChoices):
        SMS = 'sms', '短信'
        PHONE = 'phone', '电话'
        EMAIL = 'email', '邮件'
        WECHAT = 'wechat', '微信'

    class ResponseStatus(models.TextChoices):
        NONE = 'none', '未回复'
        PROMISED = 'promised', '承诺付款'
        REFUSED = 'refused', '拒绝付款'
        PAID = 'paid', '已付款'

    sales_order = models.ForeignKey(
        SalesOrder,
        on_delete=models.CASCADE,
        related_name='reminders',
        verbose_name='销售订单'
    )
    customer = models.ForeignKey(
        'customer_management.Customer',
        on_delete=models.SET_NULL,
        null=True,
        verbose_name='客户'
    )
    reminder_type = models.CharField(
        max_length=20,
        choices=ReminderType.choices,
        default=ReminderType.AUTO,
        verbose_name='催款类型'
    )
    reminder_method = models.CharField(
        max_length=20,
        choices=ReminderMethod.choices,
        verbose_name='催款方式'
    )
    amount_due = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name='应收金额'
    )
    overdue_days = models.IntegerField(
        default=0,
        verbose_name='逾期天数'
    )
    content = models.TextField(
        verbose_name='催款内容'
    )
    sent_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='发送时间'
    )
    response_status = models.CharField(
        max_length=20,
        choices=ResponseStatus.choices,
        default=ResponseStatus.NONE,
        verbose_name='回复状态'
    )
    response_remark = models.TextField(
        null=True,
        blank=True,
        verbose_name='回复备注'
    )
    operator = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name='操作人'
    )

    class Meta(BaseModel.Meta):
        db_table = 'sales_payment_reminder'
        verbose_name = '催款记录'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.sales_order.order_no} - 催款记录'

class StatementItem(TenantAwareModel):
    """
    对账单明细 - 关联销售订单明细
    保存产品快照数据，防止原始数据变更影响历史对账单
    复用 TenantAwareModel 实现 tenant_id 字段和多租户隔离
    """
    statement = models.ForeignKey(
        'Statement',
        on_delete=models.CASCADE,
        related_name='items',
        verbose_name='对账单'
    )
    sales_order = models.ForeignKey(
        'SalesOrder',
        on_delete=models.SET_NULL,
        null=True,
        verbose_name='销售订单'
    )
    sales_order_item = models.ForeignKey(
        'SalesOrderItem',
        on_delete=models.SET_NULL,
        null=True,
        verbose_name='销售订单明细'
    )
    
    # 产品快照（防止产品变更影响历史数据）
    product_code = models.CharField(
        max_length=50,
        verbose_name='产品编号'
    )
    product_name = models.CharField(
        max_length=200,
        verbose_name='产品名称'
    )
    product_image_url = models.CharField(
        max_length=500,
        null=True,
        blank=True,
        verbose_name='产品图片 URL'
    )
    specification = models.CharField(
        max_length=200,
        null=True,
        blank=True,
        verbose_name='规格'
    )
    unit = models.CharField(
        max_length=20,
        null=True,
        blank=True,
        verbose_name='单位'
    )
    
    # 数量与价格
    quantity = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name='数量'
    )
    unit_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name='单价'
    )
    line_total = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0'),
        verbose_name='行总计'
    )
    
    # 已付款分摊（用于追踪对账单付款进度）
    paid_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0'),
        verbose_name='已分摊金额'
    )
    
    # 备注
    remarks = models.TextField(
        null=True,
        blank=True,
        verbose_name='备注'
    )

    class Meta(TenantAwareModel.Meta):
        db_table = 'sales_statement_item'
        verbose_name = '对账单明细'
        verbose_name_plural = verbose_name
        ordering = ['statement', 'id']
        indexes = [
            models.Index(fields=['statement', 'sales_order']),
        ]

    def __str__(self):
        return f'{self.statement.statement_no} - {self.product_name}'
    
    @property
    def unpaid_amount(self):
        """未分摊金额"""
        return self.line_total - self.paid_amount


class StatementPaymentRecord(TenantAwareModel):
    """
    对账单付款记录
    记录对账单的每次付款及分摊明细
    复用 TenantAwareModel 实现 tenant_id 字段和多租户隔离
    """
    statement = models.ForeignKey(
        'Statement',
        on_delete=models.CASCADE,
        related_name='payment_records',
        verbose_name='对账单'
    )
    payment_no = models.CharField(
        max_length=50,
        verbose_name='付款单号'
    )
    payment_method = models.CharField(
        max_length=20,
        choices=PaymentRecord.PaymentMethod.choices,
        verbose_name='付款方式'
    )
    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name='付款金额'
    )
    payment_date = models.DateTimeField(
        verbose_name='付款时间'
    )
    voucher_no = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        verbose_name='凭证号'
    )
    operator = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name='操作人'
    )
    
    # 分摊明细（JSON 存储）
    # [{"order_id": 1, "order_no": "SO20240101001", "amount": 1000, "item_id": 1}, ...]
    allocation_details = models.JSONField(
        default=list,
        blank=True,
        verbose_name='分摊明细'
    )
    
    remarks = models.TextField(
        null=True,
        blank=True,
        verbose_name='备注'
    )

    class Meta(TenantAwareModel.Meta):
        db_table = 'sales_statement_payment_record'
        verbose_name = '对账单付款记录'
        verbose_name_plural = verbose_name
        ordering = ['-payment_date']

    def __str__(self):
        return f'{self.statement.statement_no} - {self.payment_no} - ¥{self.amount}'

