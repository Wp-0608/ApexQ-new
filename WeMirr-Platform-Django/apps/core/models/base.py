"""
WeMirr Platform Django - 基础模型
提供所有模型的公共字段和方法
"""
from django.db import models
from django.utils import timezone
from django.conf import settings

from .managers import SoftDeleteManager, AllObjectsManager


class BaseModel(models.Model):
    """
    基础模型类
    提供公共字段：创建时间、更新时间、创建人、更新人、逻辑删除标记
    默认使用软删除管理器，自动过滤已删除的记录
    """
    # 默认管理器 - 自动过滤软删除数据
    objects = SoftDeleteManager()
    # 全量管理器 - 包含所有数据（含已删除）
    all_objects = AllObjectsManager()

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='创建时间',
        help_text='记录创建时间'
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name='更新时间',
        help_text='记录最后更新时间'
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='%(class)s_created_by',
        verbose_name='创建人',
        help_text='记录创建人'
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='%(class)s_updated_by',
        verbose_name='更新人',
        help_text='记录最后更新人'
    )
    is_deleted = models.BooleanField(
        default=False,
        verbose_name='是否删除',
        help_text='逻辑删除标记'
    )

    class Meta:
        abstract = True

    def delete(self, using=None, keep_parents=False):
        """
        重写删除方法，实现逻辑删除
        """
        self.is_deleted = True
        self.save(using=using, update_fields=['is_deleted', 'updated_at'])
        return (1, {self.__class__.__name__: 1})

    def hard_delete(self, using=None, keep_parents=False):
        """
        物理删除
        """
        super().delete(using=using, keep_parents=keep_parents)

    @classmethod
    def get_active_queryset(cls):
        """
        获取未删除的记录
        """
        return cls.objects.filter(is_deleted=False)


class TenantAwareModel(BaseModel):
    """
    租户感知模型
    自动关联当前租户
    """
    tenant_id = models.BigIntegerField(
        verbose_name='租户ID',
        help_text='所属租户ID',
        db_index=True
    )
    
    class Meta(BaseModel.Meta):
        abstract = True
    
    def save(self, *args, **kwargs):
        """
        保存时自动设置租户ID
        """
        from apps.core.context import get_current_tenant_id
        if not self.tenant_id:
            self.tenant_id = get_current_tenant_id()
        super().save(*args, **kwargs)


class TimestampModel(models.Model):
    """
    仅时间戳模型
    只包含创建时间和更新时间
    """
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        abstract = True


class SingletonModel(models.Model):
    """
    单例模型
    确保表中只有一条记录
    """
    class Meta:
        abstract = True
    
    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)
    
    def delete(self, *args, **kwargs):
        return (0, {self.__class__.__name__: 0})
    
    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj