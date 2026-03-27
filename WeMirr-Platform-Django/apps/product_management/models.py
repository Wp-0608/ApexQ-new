"""
产品管理模块 - 数据模型
复用现有系统基础设施：BaseModel, TenantAwareModel, User, Customer
"""
from django.db import models
from django.contrib.auth import get_user_model
from decimal import Decimal

from apps.core.models import BaseModel, TenantAwareModel

User = get_user_model()


class ProductCategory(TenantAwareModel):
    """
    产品分类
    """
    name = models.CharField(
        max_length=100,
        verbose_name='分类名称'
    )
    code = models.CharField(
        max_length=50,
        verbose_name='分类编码'
    )
    parent = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='children',
        verbose_name='父级分类'
    )
    sort = models.IntegerField(
        default=0,
        verbose_name='排序'
    )
    description = models.TextField(
        null=True,
        blank=True,
        verbose_name='分类描述'
    )

    class Meta(TenantAwareModel.Meta):
        db_table = 'product_category'
        verbose_name = '产品分类'
        verbose_name_plural = verbose_name
        ordering = ['sort', '-id']
        indexes = [
            models.Index(fields=['tenant_id', 'code']),
        ]

    def __str__(self):
        return self.name


class ProductUnit(BaseModel):
    """
    产品单位
    """
    name = models.CharField(
        max_length=50,
        verbose_name='单位名称'
    )
    code = models.CharField(
        max_length=20,
        unique=True,
        verbose_name='单位编码'
    )
    is_base = models.BooleanField(
        default=False,
        verbose_name='是否基础单位'
    )
    conversion_factor = models.DecimalField(
        max_digits=10,
        decimal_places=4,
        default=Decimal('1'),
        verbose_name='换算系数'
    )

    class Meta(BaseModel.Meta):
        db_table = 'product_unit'
        verbose_name = '产品单位'
        verbose_name_plural = verbose_name
        ordering = ['-is_base', 'code']

    def __str__(self):
        return self.name


class ProductStatus(models.TextChoices):
    """产品状态"""
    DRAFT = 'draft', '草稿'
    ACTIVE = 'active', '上架'
    INACTIVE = 'inactive', '下架'
    DISCONTINUED = 'discontinued', '停产'


class Product(TenantAwareModel):
    """
    产品主表
    复用 TenantAwareModel 实现 tenant_id 字段和多租户隔离
    复用 Customer 模型作为供应商
    """
    # 基本信息
    product_name = models.CharField(
        max_length=200,
        verbose_name='产品名称'
    )
    product_short_name = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        verbose_name='产品简称'
    )

    # 分类
    category = models.ForeignKey(
        ProductCategory,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='products',
        verbose_name='产品分类'
    )

    # 标签
    tags = models.JSONField(
        default=list,
        blank=True,
        verbose_name='产品标签',
        help_text='产品标签列表，如：["热销", "新品", "推荐"]'
    )

    # 单位
    unit = models.ForeignKey(
        ProductUnit,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name='单位'
    )

    # 价格信息
    cost_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0'),
        verbose_name='成本价'
    )
    sale_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0'),
        verbose_name='销售价'
    )
    min_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0'),
        verbose_name='最低价'
    )
    max_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0'),
        verbose_name='最高价'
    )

    # 库存信息
    stock_qty = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0'),
        verbose_name='库存数量'
    )
    min_stock_qty = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0'),
        verbose_name='最低库存'
    )
    max_stock_qty = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0'),
        verbose_name='最高库存'
    )

    # 状态
    status = models.CharField(
        max_length=20,
        choices=ProductStatus.choices,
        default=ProductStatus.DRAFT,
        verbose_name='产品状态'
    )

    # 供应商（复用Customer模型）
    supplier = models.ForeignKey(
        'customer_management.Customer',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='supplied_products',
        verbose_name='供应商'
    )

    # 图片与描述
    main_image = models.CharField(
        max_length=500,
        null=True,
        blank=True,
        verbose_name='主图URL'
    )
    images = models.JSONField(
        default=list,
        blank=True,
        verbose_name='产品图片列表'
    )
    description = models.TextField(
        null=True,
        blank=True,
        verbose_name='产品描述'
    )

    # 重量与体积
    weight = models.DecimalField(
        max_digits=10,
        decimal_places=3,
        null=True,
        blank=True,
        verbose_name='重量(kg)'
    )
    volume = models.DecimalField(
        max_digits=10,
        decimal_places=3,
        null=True,
        blank=True,
        verbose_name='体积(m³)'
    )

    # 备注
    remarks = models.TextField(
        null=True,
        blank=True,
        verbose_name='备注'
    )

    # 合并相关
    merged_into = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='merged_products',
        verbose_name='合并到产品',
        help_text='该产品被合并到的目标产品'
    )

    class Meta(TenantAwareModel.Meta):
        db_table = 'product'
        verbose_name = '产品'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['tenant_id', 'product_name']),
            models.Index(fields=['tenant_id', 'category']),
            models.Index(fields=['tenant_id', 'status']),
        ]

    def __str__(self):
        return self.product_name

    @property
    def is_low_stock(self):
        """是否库存不足"""
        return self.stock_qty < self.min_stock_qty

    @property
    def is_overstock(self):
        """是否库存过剩"""
        return self.max_stock_qty > 0 and self.stock_qty > self.max_stock_qty


class ProductSpecification(BaseModel):
    """
    产品规格SKU
    支持尺寸规格：长x宽x厚
    """
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='specifications',
        verbose_name='产品'
    )
    spec_code = models.CharField(
        max_length=50,
        verbose_name='规格编码'
    )
    spec_name = models.CharField(
        max_length=200,
        verbose_name='规格名称',
        help_text='格式如：80*100, 60*80*3（宽*长*厚，单位CM）'
    )

    # 尺寸信息
    length = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name='长度',
        help_text='单位：毫米(MM)'
    )
    width = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name='宽度',
        help_text='单位：毫米(MM)'
    )
    thickness = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name='厚度',
        help_text='单位：毫米(MM)'
    )
    dimension_unit = models.CharField(
        max_length=10,
        default='MM',
        verbose_name='尺寸单位',
        help_text='MM=毫米, CM=厘米'
    )

    # 价格
    unit_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('300'),
        verbose_name='单价',
        help_text='每平方单位价格，默认300'
    )
    sale_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0'),
        verbose_name='销售价',
        help_text='自动计算：长×宽×单价'
    )
    cost_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0'),
        verbose_name='成本价'
    )

    # 库存
    stock_qty = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0'),
        verbose_name='库存数量'
    )

    # 工艺备注
    process_notes = models.TextField(
        null=True,
        blank=True,
        verbose_name='工艺备注'
    )

    # 其他
    barcode = models.CharField(
        max_length=50,
        null=True,
        blank=True,
        verbose_name='条形码'
    )
    image = models.CharField(
        max_length=500,
        null=True,
        blank=True,
        verbose_name='规格图片'
    )
    status = models.CharField(
        max_length=20,
        choices=ProductStatus.choices,
        default=ProductStatus.ACTIVE,
        verbose_name='状态'
    )

    class Meta(BaseModel.Meta):
        db_table = 'product_specification'
        verbose_name = '产品规格'
        verbose_name_plural = verbose_name
        ordering = ['product', 'spec_code']
        unique_together = ['product', 'spec_code']

    def __str__(self):
        return f'{self.product.product_name} - {self.spec_name}'

    def save(self, *args, **kwargs):
        # 判断是否是新建记录
        is_new = self._state.adding
        
        # 计算价格
        if self.length and self.width and self.unit_price:
            self.calculate_price()
        
        # 仅在新建记录或 spec_code 为空时自动生成
        if is_new and not self.spec_code:
            self.spec_code = self._generate_spec_code()
        if is_new and not self.spec_name:
            self.spec_name = self._generate_spec_name()
        
        super().save(*args, **kwargs)
    
    def _generate_spec_code(self):
        """
        自动生成规格编码
        格式：SPEC_产品名称_长_宽_厚_随机数
        确保同一产品的规格编码唯一
        """
        import random
        import time
        
        # 使用产品名称、尺寸信息和时间戳生成唯一编码
        length = int(float(self.length)) if self.length else 0
        width = int(float(self.width)) if self.width else 0
        thickness = int(float(self.thickness)) if self.thickness else 0
        
        # 生成基础编码，使用产品名称的前5个字符
        product_name_part = self.product.product_name[:5].replace(' ', '_')
        base_code = f'SPEC_{product_name_part}_{length}_{width}_{thickness}_{int(time.time())}'
        
        # 检查是否已存在，如果存在则添加随机后缀
        spec_code = base_code
        counter = 0
        while ProductSpecification.objects.filter(
            product=self.product,
            spec_code=spec_code
        ).exists():
            counter += 1
            spec_code = f'{base_code}_{counter}'
        
        return spec_code
    
    def _generate_spec_name(self):
        """
        自动生成规格名称
        格式：宽*长*厚（单位 CM）
        """
        parts = []
        if self.width is not None:
            parts.append(str(int(float(self.width) / 10)))  # 转换为 CM
        if self.length is not None:
            parts.append(str(int(float(self.length) / 10)))  # 转换为 CM
        if self.thickness is not None:
            parts.append(str(int(float(self.thickness) / 10)))  # 转换为 CM
        
        if parts:
            return '*'.join(parts)
        return '默认规格'

    def calculate_price(self):
        """计算价格：价格 = (长度 × 宽度) × 单价"""
        if self.length and self.width:
            length_m = float(self.length) / 1000
            width_m = float(self.width) / 1000
            area = length_m * width_m
            self.sale_price = round(area * float(self.unit_price), 2)
        return self.sale_price

    @classmethod
    def parse_spec_name(cls, spec_name: str) -> dict:
        """
        解析规格名称，自动识别长宽厚
        格式支持：60*80, 600*800*30, 60x80, 60X80
        规则：规格名称中的数字都表示厘米(CM)，自动转换为毫米(MM)
        输入顺序：宽-长-厚
        """
        import re

        result = {
            'width': None,
            'length': None,
            'thickness': None,
            'dimension_unit': 'CM'
        }

        if not spec_name:
            return result

        numbers = re.findall(r'\d+', spec_name)
        if len(numbers) >= 2:
            values = [int(n) for n in numbers]

            result['width'] = values[0] * 10
            result['length'] = values[1] * 10
            if len(values) >= 3:
                result['thickness'] = values[2] * 10

        return result


class PriceType(models.TextChoices):
    """价格类型"""
    COST = 'cost', '成本价'
    SALE = 'sale', '销售价'
    PURCHASE = 'purchase', '采购价'
    WHOLESALE = 'wholesale', '批发价'


class ProductPrice(BaseModel):
    """
    产品价格记录
    """


    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='prices',
        verbose_name='产品'
    )
    specification = models.ForeignKey(
        ProductSpecification,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='prices',
        verbose_name='规格'
    )
    price_type = models.CharField(
        max_length=20,
        choices=PriceType.choices,
        verbose_name='价格类型'
    )
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name='价格'
    )
    effective_date = models.DateField(
        verbose_name='生效日期'
    )
    expiry_date = models.DateField(
        null=True,
        blank=True,
        verbose_name='失效日期'
    )
    remarks = models.TextField(
        null=True,
        blank=True,
        verbose_name='备注'
    )

    class Meta(BaseModel.Meta):
        db_table = 'product_price'
        verbose_name = '产品价格'
        verbose_name_plural = verbose_name
        ordering = ['-effective_date']

    def __str__(self):
        return f'{self.product.product_name} - {self.price_type}'


class StockType(models.TextChoices):
    """库存类型"""
    IN = 'in', '入库'
    OUT = 'out', '出库'
    ADJUST = 'adjust', '调整'
    TRANSFER = 'transfer', '调拨'


class Stock(BaseModel):
    """
    库存记录
    """


    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='stocks',
        verbose_name='产品'
    )
    specification = models.ForeignKey(
        ProductSpecification,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='stocks',
        verbose_name='规格'
    )
    stock_type = models.CharField(
        max_length=20,
        choices=StockType.choices,
        verbose_name='库存类型'
    )
    quantity = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name='数量'
    )
    before_qty = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0'),
        verbose_name='变动前数量'
    )
    after_qty = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0'),
        verbose_name='变动后数量'
    )
    warehouse = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        verbose_name='仓库'
    )
    batch_no = models.CharField(
        max_length=50,
        null=True,
        blank=True,
        verbose_name='批次号'
    )
    related_order = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        verbose_name='关联单号'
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
        db_table = 'product_stock'
        verbose_name = '库存记录'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.product.product_name} - {self.stock_type}'


class ProductImage(BaseModel):
    """
    产品图片
    复用 OssFile 模型管理文件
    """
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='product_images',
        verbose_name='产品'
    )
    image_url = models.CharField(
        max_length=500,
        verbose_name='图片URL'
    )
    sort = models.IntegerField(
        default=0,
        verbose_name='排序'
    )
    is_main = models.BooleanField(
        default=False,
        verbose_name='是否主图'
    )
    description = models.CharField(
        max_length=200,
        null=True,
        blank=True,
        verbose_name='图片描述'
    )

    class Meta(BaseModel.Meta):
        db_table = 'product_image'
        verbose_name = '产品图片'
        verbose_name_plural = verbose_name
        ordering = ['sort', '-id']

    def __str__(self):
        return f'{self.product.product_name} - 图片'


class ProductMergeRecord(TenantAwareModel):
    """
    产品合并记录
    记录产品合并的历史，用于追溯和统计
    """
    # 主产品（合并目标）
    target_product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='merge_records_as_target',
        verbose_name='目标产品'
    )
    # 被合并的产品
    source_product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='merge_records_as_source',
        verbose_name='被合并产品'
    )

    # 合并前的数据快照
    source_product_snapshot = models.JSONField(
        default=dict,
        verbose_name='被合并产品快照',
        help_text='合并前的产品数据快照，用于追溯'
    )
    source_specifications_snapshot = models.JSONField(
        default=list,
        verbose_name='被合并规格快照',
        help_text='合并前的规格数据快照'
    )
    source_images_snapshot = models.JSONField(
        default=list,
        verbose_name='被合并图片快照',
        help_text='合并前的图片数据快照'
    )

    # 合并结果
    merged_specifications_count = models.IntegerField(
        default=0,
        verbose_name='合并规格数量'
    )
    merged_images_count = models.IntegerField(
        default=0,
        verbose_name='合并图片数量'
    )
    updated_references_count = models.IntegerField(
        default=0,
        verbose_name='更新引用数量'
    )

    # 操作信息
    operator = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name='操作人'
    )
    remarks = models.TextField(
        null=True,
        blank=True,
        verbose_name='合并备注'
    )

    class Meta(TenantAwareModel.Meta):
        db_table = 'product_merge_record'
        verbose_name = '产品合并记录'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['tenant_id', 'target_product']),
            models.Index(fields=['tenant_id', 'source_product']),
        ]

    def __str__(self):
        return f'{self.source_product.product_name} -> {self.target_product.product_name}'