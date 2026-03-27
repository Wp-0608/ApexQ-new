"""
产品管理模块 - 业务服务层
"""
import logging
from typing import List, Dict, Any, Optional
from django.db import transaction
from django.contrib.auth import get_user_model

from .models import (
    Product,
    ProductSpecification,
    ProductImage,
    ProductMergeRecord,
)

User = get_user_model()
logger = logging.getLogger(__name__)


class ProductMergeService:
    """
    产品合并服务
    处理产品合并的核心业务逻辑
    """

    @staticmethod
    def merge_products(
        target_product_id: int,
        source_product_ids: List[int],
        user: Any,
        remarks: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        合并产品

        Args:
            target_product_id: 目标产品ID（主产品）
            source_product_ids: 被合并的产品ID列表
            user: 操作用户
            remarks: 合并备注

        Returns:
            合并结果统计
        """
        with transaction.atomic():
            # 获取目标产品
            try:
                target_product = Product.objects.select_for_update().get(
                    id=target_product_id,
                    is_deleted=False
                )
            except Product.DoesNotExist:
                raise ValueError(f'目标产品不存在: {target_product_id}')

            # 获取被合并的产品
            source_products = Product.objects.select_for_update().filter(
                id__in=source_product_ids,
                is_deleted=False
            )

            if not source_products.exists():
                raise ValueError('没有找到有效的被合并产品')

            # 确保目标产品不在被合并列表中
            if target_product_id in source_product_ids:
                raise ValueError('目标产品不能在被合并产品列表中')

            # 统计结果
            result = {
                'target_product_id': target_product_id,
                'target_product_name': target_product.product_name,
                'merged_products': [],
                'total_merged_specifications': 0,
                'total_merged_images': 0,
                'total_updated_references': 0,
            }

            # 获取目标产品现有的图片URL和规格编码
            target_image_urls = set(
                ProductImage.objects.filter(product=target_product)
                .values_list('image_url', flat=True)
            )
            target_spec_codes = set(
                ProductSpecification.objects.filter(product=target_product)
                .values_list('spec_code', flat=True)
            )

            for source_product in source_products:
                merge_result = ProductMergeService._merge_single_product(
                    target_product=target_product,
                    source_product=source_product,
                    target_image_urls=target_image_urls,
                    target_spec_codes=target_spec_codes,
                    user=user,
                    remarks=remarks
                )
                result['merged_products'].append(merge_result)
                result['total_merged_specifications'] += merge_result['merged_specifications_count']
                result['total_merged_images'] += merge_result['merged_images_count']
                result['total_updated_references'] += merge_result['updated_references_count']

            return result

    @staticmethod
    def _merge_single_product(
        target_product: Product,
        source_product: Product,
        target_image_urls: set,
        target_spec_codes: set,
        user: Any,
        remarks: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        合并单个产品到目标产品

        Args:
            target_product: 目标产品
            source_product: 被合并的产品
            target_image_urls: 目标产品已有的图片URL集合（会被更新）
            target_spec_codes: 目标产品已有的规格编码集合（会被更新）
            user: 操作用户
            remarks: 合并备注

        Returns:
            单个产品的合并结果
        """
        # 保存快照
        source_product_snapshot = {
            'id': source_product.id,  # type: ignore
            'product_name': source_product.product_name,
            'product_short_name': source_product.product_short_name,
            'category_id': source_product.category_id,  # type: ignore
            'status': source_product.status,
            'stock_qty': str(source_product.stock_qty),
            'cost_price': str(source_product.cost_price),
            'sale_price': str(source_product.sale_price),
            'main_image': source_product.main_image,
            'images': source_product.images,
        }

        # 获取规格快照并转换 Decimal 为字符串
        specs_data = ProductSpecification.objects.filter(product=source_product).values(
            'id', 'spec_code', 'spec_name', 'length', 'width', 'thickness',
            'unit_price', 'sale_price', 'cost_price', 'stock_qty', 'barcode', 'status'
        )
        source_specifications_snapshot = []
        for spec in specs_data:
            source_specifications_snapshot.append({
                'id': spec['id'],
                'spec_code': spec['spec_code'],
                'spec_name': spec['spec_name'],
                'length': str(spec['length']) if spec['length'] else None,
                'width': str(spec['width']) if spec['width'] else None,
                'thickness': str(spec['thickness']) if spec['thickness'] else None,
                'unit_price': str(spec['unit_price']) if spec['unit_price'] else '0',
                'sale_price': str(spec['sale_price']) if spec['sale_price'] else '0',
                'cost_price': str(spec['cost_price']) if spec['cost_price'] else '0',
                'stock_qty': str(spec['stock_qty']) if spec['stock_qty'] else '0',
                'barcode': spec['barcode'],
                'status': spec['status'],
            })

        source_images_snapshot = list(
            ProductImage.objects.filter(product=source_product)
            .values('id', 'image_url', 'sort', 'is_main', 'description')
        )

        # 1. 合并图片（去重）
        merged_images_count = 0
        source_images = ProductImage.objects.filter(product=source_product)
        max_sort = ProductImage.objects.filter(product=target_product).count()

        for img in source_images:
            if img.image_url not in target_image_urls:
                # 创建新图片
                ProductImage.objects.create(
                    product=target_product,
                    image_url=img.image_url,
                    sort=max_sort + img.sort,
                    is_main=False,  # 被合并的图片不设为主图
                    description=img.description,
                    created_by=user,
                    updated_by=user,
                )
                target_image_urls.add(img.image_url)
                merged_images_count += 1

        # 更新目标产品的 images JSONField
        target_images_list = list(target_image_urls)
        target_product.images = target_images_list
        target_product.save(update_fields=['images'])

        # 2. 合并规格（去重）
        merged_specifications_count = 0
        source_specifications = ProductSpecification.objects.filter(product=source_product)

        for spec in source_specifications:
            if spec.spec_code not in target_spec_codes:
                # 创建新规格
                ProductSpecification.objects.create(
                    product=target_product,
                    spec_code=spec.spec_code,
                    spec_name=spec.spec_name,
                    length=spec.length,
                    width=spec.width,
                    thickness=spec.thickness,
                    dimension_unit=spec.dimension_unit,
                    unit_price=spec.unit_price,
                    sale_price=spec.sale_price,
                    cost_price=spec.cost_price,
                    stock_qty=spec.stock_qty,
                    barcode=spec.barcode,
                    image=spec.image,
                    status=spec.status,
                    process_notes=spec.process_notes,
                    created_by=user,
                    updated_by=user,
                )
                target_spec_codes.add(spec.spec_code)
                merged_specifications_count += 1

        # 3. 更新引用关系
        updated_references_count = ProductMergeService._update_references(
            target_product=target_product,
            source_product=source_product
        )

        # 4. 软删除被合并的产品
        source_product.is_deleted = True
        source_product.merged_into = target_product  # type: ignore
        source_product.save(update_fields=['is_deleted', 'merged_into', 'updated_at'])

        # 5. 创建合并记录
        ProductMergeRecord.objects.create(
            tenant_id=source_product.tenant_id,
            target_product=target_product,
            source_product=source_product,
            source_product_snapshot=source_product_snapshot,
            source_specifications_snapshot=source_specifications_snapshot,
            source_images_snapshot=source_images_snapshot,
            merged_specifications_count=merged_specifications_count,
            merged_images_count=merged_images_count,
            updated_references_count=updated_references_count,
            operator=user,
            remarks=remarks,
            created_by=user,
            updated_by=user,
        )

        logger.info(
            f'产品合并完成: {source_product.product_name}(ID:{source_product.id}) '  # type: ignore
            f'-> {target_product.product_name}(ID:{target_product.id})'  # type: ignore
        )

        return {
            'source_product_id': source_product.id,  # type: ignore
            'source_product_name': source_product.product_name,
            'merged_specifications_count': merged_specifications_count,
            'merged_images_count': merged_images_count,
            'updated_references_count': updated_references_count,
        }

    @staticmethod
    def _update_references(target_product: Product, source_product: Product) -> int:
        """
        更新引用关系

        将所有引用源产品的地方更新为目标产品

        Args:
            target_product: 目标产品
            source_product: 被合并的产品

        Returns:
            更新的引用数量
        """
        updated_count = 0

        # 1. 更新销售订单明细 (sales_management.SalesOrderItem)
        try:
            from apps.sales_management.models import SalesOrderItem
            count = SalesOrderItem.objects.filter(product=source_product).update(
                product=target_product
            )
            updated_count += count
            logger.info(f'更新销售订单明细引用: {count} 条')
        except ImportError:
            logger.warning('销售管理模块未安装，跳过销售订单明细更新')
        except Exception as e:
            logger.error(f'更新销售订单明细引用失败: {e}')

        # 3. 更新生产订单明细 (production_management.ProductionOrderItem)
        try:
            from apps.production_management.models import ProductionOrderItem
            count = ProductionOrderItem.objects.filter(product=source_product).update(
                product=target_product
            )
            updated_count += count
            logger.info(f'更新生产订单明细引用: {count} 条')
        except ImportError:
            logger.warning('生产管理模块未安装，跳过生产订单明细更新')
        except Exception as e:
            logger.error(f'更新生产订单明细引用失败: {e}')

        # 4. 更新库存记录 (product_management.Stock)
        try:
            from .models import Stock
            count = Stock.objects.filter(product=source_product).update(
                product=target_product
            )
            updated_count += count
            logger.info(f'更新库存记录引用: {count} 条')
        except Exception as e:
            logger.error(f'更新库存记录引用失败: {e}')

        # 5. 更新价格记录 (product_management.ProductPrice)
        try:
            from .models import ProductPrice
            count = ProductPrice.objects.filter(product=source_product).update(
                product=target_product
            )
            updated_count += count
            logger.info(f'更新价格记录引用: {count} 条')
        except Exception as e:
            logger.error(f'更新价格记录引用失败: {e}')

        return updated_count

    @staticmethod
    def get_merge_preview(
        target_product_id: int,
        source_product_ids: List[int]
    ) -> Dict[str, Any]:
        """
        获取合并预览

        在实际合并前预览合并结果，包括：
        - 将要合并的图片数量（去重后）
        - 将要合并的规格数量（去重后）
        - 将要更新的引用数量

        Args:
            target_product_id: 目标产品ID
            source_product_ids: 被合并的产品ID列表

        Returns:
            预览数据
        """
        try:
            target_product = Product.objects.get(
                id=target_product_id,
                is_deleted=False
            )
        except Product.DoesNotExist:
            raise ValueError(f'目标产品不存在: {target_product_id}')

        source_products = Product.objects.filter(
            id__in=source_product_ids,
            is_deleted=False
        )

        if not source_products.exists():
            raise ValueError('没有找到有效的被合并产品')

        # 目标产品现有的图片URL和规格编码
        target_image_urls = set(
            ProductImage.objects.filter(product=target_product)
            .values_list('image_url', flat=True)
        )
        target_spec_codes = set(
            ProductSpecification.objects.filter(product=target_product)
            .values_list('spec_code', flat=True)
        )

        preview = {
            'target_product': {
                'id': target_product.id,  # type: ignore
                'product_name': target_product.product_name,
                'category_id': target_product.category_id,  # type: ignore
                'category_name': target_product.category.name if target_product.category else None,
                'existing_images_count': len(target_image_urls),
                'existing_specifications_count': len(target_spec_codes),
            },
            'source_products': [],
            'total_new_images': 0,
            'total_new_specifications': 0,
            'total_references_to_update': 0,
        }

        for source_product in source_products:
            # 计算新增图片数量
            source_image_urls = set(
                ProductImage.objects.filter(product=source_product)
                .values_list('image_url', flat=True)
            )
            new_images_count = len(source_image_urls - target_image_urls)

            # 计算新增规格数量
            source_spec_codes = set(
                ProductSpecification.objects.filter(product=source_product)
                .values_list('spec_code', flat=True)
            )
            new_specifications_count = len(source_spec_codes - target_spec_codes)

            # 计算引用数量
            references_count = ProductMergeService._count_references(source_product)

            source_info = {
                'id': source_product.id,  # type: ignore
                'product_name': source_product.product_name,
                'category_id': source_product.category_id,  # type: ignore
                'category_name': source_product.category.name if source_product.category else None,
                'images_count': len(source_image_urls),
                'new_images_count': new_images_count,
                'specifications_count': len(source_spec_codes),
                'new_specifications_count': new_specifications_count,
                'references_count': references_count,
            }
            preview['source_products'].append(source_info)

            # 更新统计
            preview['total_new_images'] += new_images_count
            preview['total_new_specifications'] += new_specifications_count
            preview['total_references_to_update'] += references_count

            # 更新已处理的集合
            target_image_urls.update(source_image_urls)
            target_spec_codes.update(source_spec_codes)

        return preview

    @staticmethod
    def _count_references(product: Product) -> int:
        """
        统计产品的引用数量

        Args:
            product: 产品实例

        Returns:
            引用数量
        """
        count = 0

        # 销售订单明细
        try:
            from apps.sales_management.models import SalesOrderItem
            count += SalesOrderItem.objects.filter(product=product).count()
        except ImportError:
            pass

        # 生产订单明细
        try:
            from apps.production_management.models import ProductionOrderItem
            count += ProductionOrderItem.objects.filter(product=product).count()
        except ImportError:
            pass

        # 库存记录
        try:
            from .models import Stock
            count += Stock.objects.filter(product=product).count()
        except Exception:
            pass

        # 价格记录
        try:
            from .models import ProductPrice
            count += ProductPrice.objects.filter(product=product).count()
        except Exception:
            pass

        return count

    @staticmethod
    def get_merge_history(product_id: Optional[int] = None, limit: int = 20) -> List[Dict[str, Any]]:
        """
        获取合并历史记录

        Args:
            product_id: 产品ID，如果提供则只返回该产品相关的合并记录
            limit: 返回记录数量限制

        Returns:
            合并历史记录列表
        """
        queryset = ProductMergeRecord.objects.select_related(
            'target_product', 'source_product', 'operator'
        ).order_by('-created_at')

        if product_id:
            queryset = queryset.filter(
                target_product_id=product_id
            ) | queryset.filter(
                source_product_id=product_id
            )

        records = queryset[:limit]

        return [
            {
                'id': record.id,  # type: ignore
                'target_product_id': record.target_product_id,  # type: ignore
                'target_product_name': record.target_product.product_name,
                'source_product_id': record.source_product_id,  # type: ignore
                'source_product_name': record.source_product.product_name,
                'merged_specifications_count': record.merged_specifications_count,
                'merged_images_count': record.merged_images_count,
                'updated_references_count': record.updated_references_count,
                'operator_name': record.operator.username if record.operator else None,
                'created_at': record.created_at.isoformat(),
                'remarks': record.remarks,
            }
            for record in records
        ]