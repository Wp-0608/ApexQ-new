"""
WeMirr Platform Django - 模型管理器
提供自定义查询集和管理器
"""
from django.db import models


class SoftDeleteQuerySet(models.QuerySet):
    """
    软删除查询集
    提供软删除相关的查询方法
    """

    def active(self):
        """获取未删除的记录"""
        return self.filter(is_deleted=False)

    def deleted(self):
        """获取已删除的记录"""
        return self.filter(is_deleted=True)

    def with_deleted(self):
        """获取所有记录（包括已删除）"""
        return self

    def hard_delete(self):
        """物理删除"""
        return super().delete()

    def delete(self):
        """软删除"""
        count = self.update(is_deleted=True)
        model_name = self.model.__name__
        return (count, {model_name: count})

    def restore(self):
        """恢复已删除的记录"""
        return self.update(is_deleted=False)


class SoftDeleteManager(models.Manager):
    """
    软删除管理器
    默认只返回未删除的记录
    """

    def get_queryset(self):
        """默认返回未删除的记录"""
        queryset = SoftDeleteQuerySet(self.model, using=self._db)
        # 检查模型是否有 is_deleted 字段
        if hasattr(self.model, 'is_deleted'):
            queryset = queryset.filter(is_deleted=False)
        return queryset

    def with_deleted(self):
        """获取所有记录（包括已删除）"""
        return SoftDeleteQuerySet(self.model, using=self._db)

    def deleted_only(self):
        """仅获取已删除的记录"""
        queryset = SoftDeleteQuerySet(self.model, using=self._db)
        if hasattr(self.model, 'is_deleted'):
            queryset = queryset.filter(is_deleted=True)
        return queryset

    def all(self):
        """获取所有未删除的记录（覆盖默认 all 方法）"""
        return self.get_queryset()


class AllObjectsManager(models.Manager):
    """
    全量数据管理器
    返回所有记录（包括已删除的）
    用于需要访问已删除数据的场景
    """

    def get_queryset(self):
        return models.QuerySet(self.model, using=self._db)


class TenantAwareManager(models.Manager):
    """
    租户感知管理器
    自动过滤当前租户的数据
    """

    def get_queryset(self):
        from apps.core.context import get_current_tenant_id
        queryset = super().get_queryset()
        tenant_id = get_current_tenant_id()
        if tenant_id:
            queryset = queryset.filter(tenant_id=tenant_id)
        return queryset