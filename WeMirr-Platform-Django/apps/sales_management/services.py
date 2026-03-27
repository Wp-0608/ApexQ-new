"""
销售订单服务层
处理销售订单与生产订单之间的协调逻辑
"""
import logging
from decimal import Decimal
from typing import List, Optional, Tuple

from django.db import transaction
from django.utils import timezone
from django.contrib.auth import get_user_model

from apps.sales_management.models import (
    SalesOrder,
    SalesOrderItem,
    SalesOrderItemStatus,
    SalesOrderStatus,
    OrderAuditLog,
)
from apps.production_management.models import (
    ProductionOrder,
    ProductionOrderItem,
    ProductionOrderItemStatus,
    ProductionOrderStatus,
)

User = get_user_model()
logger = logging.getLogger(__name__)


class SalesOrderService:
    """销售订单服务类"""

    @staticmethod
    def check_stock_and_create_production(
        sales_order: SalesOrder,
        items_data: List[dict],
        user,
    ) -> Tuple[Optional[ProductionOrder], List[SalesOrderItem]]:
        """
        检查库存并创建生产订单（明细级别关联）

        :param sales_order: 销售订单对象
        :param items_data: 订单明细数据列表
        :param user: 当前用户
        :return: (生产订单对象或None, 创建的销售订单明细列表)
        """
        from apps.product_management.models import ProductSpecification

        created_items = []
        items_need_production = []

        with transaction.atomic():
            for item_data in items_data:
                quantity = Decimal(str(item_data.get('quantity', 1)))
                specification_id = item_data.get('specification_id')
                stock_qty = Decimal('0')

                # 获取规格库存
                if specification_id:
                    try:
                        spec = ProductSpecification.objects.get(id=specification_id)
                        stock_qty = Decimal(str(spec.stock_qty or 0))
                    except ProductSpecification.DoesNotExist:
                        pass

                # 计算库存缺口
                shortage_qty = max(Decimal('0'), quantity - stock_qty)
                stock_used_qty = min(quantity, stock_qty)

                # 创建销售订单明细
                sales_item = SalesOrderItem.objects.create(
                    sales_order=sales_order,
                    product_id=item_data.get('product_id'),
                    specification_id=specification_id,
                    product_code=item_data.get('product_code', ''),
                    product_name=item_data.get('product_name', ''),
                    spec_name=item_data.get('spec_name', ''),
                    unit=item_data.get('unit', ''),
                    quantity=quantity,
                    unit_price=Decimal(str(item_data.get('unit_price', 0))),
                    discount_rate=Decimal(str(item_data.get('discount_rate', 0))),
                    line_total=Decimal(str(item_data.get('line_total', 0))),
                    status=SalesOrderItemStatus.PENDING,
                    stock_qty=stock_used_qty,
                    production_qty=shortage_qty,
                    stock_source='stock' if shortage_qty == 0 else ('production' if stock_used_qty == 0 else 'mixed'),
                )
                created_items.append(sales_item)

                # 如果库存不足，记录需要生产
                if shortage_qty > 0:
                    items_need_production.append({
                        'sales_item': sales_item,
                        'shortage_qty': shortage_qty,
                        'item_data': item_data,
                    })

            # 创建生产订单（明细级别关联）
            production_order = None
            if items_need_production:
                production_order = SalesOrderService._create_production_order(
                    sales_order=sales_order,
                    items_need_production=items_need_production,
                    user=user,
                )

            # 更新销售订单状态
            if production_order:
                sales_order.status = SalesOrderStatus.PRODUCTION
            else:
                sales_order.status = SalesOrderStatus.CONFIRMED
            sales_order.save(update_fields=['status'])

        return production_order, created_items

    @staticmethod
    def _create_production_order(
        sales_order: SalesOrder,
        items_need_production: List[dict],
        user,
    ) -> ProductionOrder:
        """
        创建生产订单（明细级别关联）

        :param sales_order: 销售订单对象
        :param items_need_production: 需要生产的订单项列表
        :param user: 当前用户
        :return: 创建的生产订单对象
        """
        # 生成生产单号: PO + 日期 + 4位随机数
        import random
        today = timezone.now().strftime('%Y%m%d')
        random_num = str(random.randint(0, 9999)).zfill(4)
        order_no = f'PO{today}{random_num}'

        # 创建生产订单主表
        production_order = ProductionOrder.objects.create(
            order_no=order_no,
            order_date=timezone.now().date(),
            sales_order_id=sales_order.id,  # type: ignore
            status=ProductionOrderStatus.PENDING,
            priority='normal',
            remarks=f'由销售订单 {sales_order.order_no} 自动生成',
            tenant_id=sales_order.tenant_id,  # type: ignore
        )

        # 创建生产订单明细（一对一关联销售订单明细）
        for item_info in items_need_production:
            sales_item = item_info['sales_item']
            shortage_qty = item_info['shortage_qty']
            item_data = item_info['item_data']

            production_item = ProductionOrderItem.objects.create(
                production_order=production_order,
                product_id=item_data.get('product_id'),
                product_code=item_data.get('product_code', ''),
                product_name=item_data.get('product_name', ''),
                specification=item_data.get('specifications', ''),
                unit=item_data.get('unit', ''),
                sales_order_item_id=sales_item.id,
                status=ProductionOrderItemStatus.PENDING,
                planned_qty=shortage_qty,
                original_planned_qty=shortage_qty,
            )

            # 更新销售订单明细的生产关联
            sales_item.production_order_id = production_order.id  # type: ignore
            sales_item.production_order_item_id = production_item.id  # type: ignore
            sales_item.status = SalesOrderItemStatus.PRODUCTION
            sales_item.save(update_fields=['production_order_id', 'production_order_item_id', 'status'])

        logger.info(
            f'创建生产订单 {order_no}，关联销售订单 {sales_order.order_no}，'
            f'包含 {len(items_need_production)} 个明细'
        )

        return production_order

    @staticmethod
    def cancel_sales_order_item(
        sales_item: SalesOrderItem,
        cancel_reason: str,
        user,
    ) -> dict:
        """
        取消销售订单明细

        :param sales_item: 销售订单明细对象
        :param cancel_reason: 取消原因
        :param user: 当前用户
        :return: 处理结果
        """
        result = {
            'success': True,
            'message': '',
            'production_action': None,
            'production_item': None,
        }

        # 检查明细状态
        if sales_item.status == SalesOrderItemStatus.CANCELLED:
            return {'success': False, 'message': '该明细已取消'}

        if sales_item.status == SalesOrderItemStatus.SHIPPED:
            return {'success': False, 'message': '已发货明细无法取消，请走退货流程'}

        with transaction.atomic():
            # 记录原始状态
            old_status = sales_item.status

            # 更新销售订单明细状态
            sales_item.status = SalesOrderItemStatus.CANCELLED
            sales_item.cancel_reason = cancel_reason
            sales_item.cancelled_at = timezone.now()
            sales_item.cancelled_by = user
            sales_item.save()

            # 记录审计日志
            OrderAuditLog.objects.create(
                order=sales_item.sales_order,
                action_type=OrderAuditLog.ActionType.STATUS_CHANGE,
                field_name=f'item_{sales_item.id}_status',  # type: ignore
                old_value=old_status,
                new_value='cancelled',
                operator=user,
                remarks=f'取消原因: {cancel_reason}',
            )

            # 处理关联的生产订单明细
            if sales_item.production_order_item_id:
                production_item = ProductionOrderItem.objects.filter(
                    id=sales_item.production_order_item_id
                ).first()

                if production_item:
                    production_result = SalesOrderService._handle_production_item_cancel(
                        production_item=production_item,
                        cancel_reason=cancel_reason,
                        user=user,
                    )
                    result['production_action'] = production_result['action']
                    result['production_item'] = {
                        'id': production_item.id,  # type: ignore
                        'status': production_item.status,
                        'planned_qty': str(production_item.planned_qty),
                        'completed_qty': str(production_item.completed_qty),
                    }

            # 检查销售订单是否所有明细都已取消
            sales_order = sales_item.sales_order
            all_items = sales_order.items.all()  # type: ignore
            all_cancelled = all(item.status == SalesOrderItemStatus.CANCELLED for item in all_items)

            if all_cancelled:
                sales_order.status = SalesOrderStatus.CANCELLED
                sales_order.total_amount = Decimal('0')
                sales_order.save(update_fields=['status', 'total_amount'])
                logger.info(f'销售订单 {sales_order.order_no} 所有明细已取消，订单状态更新为已取消')
            else:
                # 重新计算订单总金额（排除已取消的明细）
                active_items = all_items.exclude(status=SalesOrderItemStatus.CANCELLED)
                total_amount = sum(
                    (item.line_total or Decimal('0'))
                    for item in active_items
                )
                sales_order.total_amount = Decimal(str(total_amount))
                sales_order.save(update_fields=['total_amount'])
                logger.info(f'销售订单 {sales_order.order_no} 总金额更新为 {total_amount}')

        result['message'] = '取消成功'
        return result

    @staticmethod
    def _handle_production_item_cancel(
        production_item: ProductionOrderItem,
        cancel_reason: str,
        user,
    ) -> dict:
        """
        处理生产订单明细取消

        :param production_item: 生产订单明细对象
        :param cancel_reason: 取消原因
        :param user: 当前用户
        :return: 处理结果
        """
        result = {
            'action': None,
            'message': '',
        }

        # 根据生产状态决定处理方式
        if production_item.status == ProductionOrderItemStatus.PENDING:
            # 生产前取消：直接取消
            production_item.status = ProductionOrderItemStatus.CANCELLED
            production_item.cancelled_qty = production_item.planned_qty
            production_item.planned_qty = Decimal('0')
            production_item.cancel_reason = cancel_reason
            production_item.cancelled_at = timezone.now()
            production_item.cancelled_by = user
            production_item.save()

            result['action'] = 'cancelled'
            result['message'] = '生产订单明细已取消'

        elif production_item.status == ProductionOrderItemStatus.IN_PROGRESS:
            # 生产中取消：部分取消
            completed_qty = production_item.completed_qty or Decimal('0')
            remaining_qty = production_item.planned_qty - completed_qty

            if remaining_qty > 0:
                production_item.status = ProductionOrderItemStatus.PARTIALLY_CANCELLED
                production_item.cancelled_qty = remaining_qty
                production_item.planned_qty = completed_qty
                production_item.cancel_reason = cancel_reason
                production_item.cancelled_at = timezone.now()
                production_item.cancelled_by = user
                production_item.save()

                result['action'] = 'partially_cancelled'
                result['message'] = f'生产中取消，已完成 {completed_qty}，取消剩余 {remaining_qty}'
            else:
                result['action'] = 'no_action'
                result['message'] = '生产已完成，无法取消'

        elif production_item.status == ProductionOrderItemStatus.COMPLETED:
            # 生产后取消：产品已入库，需要处理库存
            result['action'] = 'completed_no_cancel'
            result['message'] = '生产已完成，产品已入库，请通过库存管理处理'

        else:
            result['action'] = 'no_action'
            result['message'] = f'当前状态 {production_item.status} 无法取消'

        # 检查生产订单是否所有明细都已取消
        if result['action'] in ['cancelled', 'partially_cancelled']:
            production_order = production_item.production_order
            all_items = production_order.items.all()  # type: ignore

            all_cancelled = all(
                item.status in [ProductionOrderItemStatus.CANCELLED, ProductionOrderItemStatus.COMPLETED]
                for item in all_items
            )

            if all_cancelled:
                # 检查是否有未完成的
                has_unfinished = any(
                    item.status == ProductionOrderItemStatus.COMPLETED and
                    item.completed_qty < item.original_planned_qty
                    for item in all_items
                )

                if has_unfinished:
                    production_order.status = ProductionOrderStatus.COMPLETED
                else:
                    production_order.status = ProductionOrderStatus.CANCELLED
                production_order.save(update_fields=['status'])

        logger.info(
            f'生产订单明细 {production_item.id} 取消处理: {result["action"]} - {result["message"]}'  # type: ignore
        )

        return result

    @staticmethod
    def sync_production_status_to_sales(
        production_item: ProductionOrderItem,
    ) -> bool:
        """
        同步生产状态到销售订单明细

        :param production_item: 生产订单明细对象
        :return: 是否同步成功
        """
        if not production_item.sales_order_item_id:
            return False

        try:
            sales_item = SalesOrderItem.objects.get(id=production_item.sales_order_item_id)
        except SalesOrderItem.DoesNotExist:
            return False

        old_status = sales_item.status

        # 根据生产状态更新销售订单明细状态
        if production_item.status == ProductionOrderItemStatus.COMPLETED:
            sales_item.status = SalesOrderItemStatus.READY
            sales_item.save(update_fields=['status'])

        elif production_item.status == ProductionOrderItemStatus.CANCELLED:
            sales_item.status = SalesOrderItemStatus.CANCELLED
            sales_item.save(update_fields=['status'])

        elif production_item.status == ProductionOrderItemStatus.PARTIALLY_CANCELLED:
            # 部分取消，更新生产数量
            sales_item.production_qty = production_item.completed_qty
            sales_item.save(update_fields=['production_qty'])

        if old_status != sales_item.status:
            logger.info(
                f'同步生产状态: 销售订单明细 {sales_item.id} 状态从 {old_status} 更新为 {sales_item.status}'  # type: ignore
            )

        # 更新销售订单主状态
        SalesOrderService._update_sales_order_status(sales_item.sales_order)

        return True

    @staticmethod
    def _update_sales_order_status(sales_order: SalesOrder) -> None:
        """
        根据明细状态更新销售订单主状态

        :param sales_order: 销售订单对象
        """
        items = sales_order.items.all()  # type: ignore

        if not items.exists():
            return

        statuses = [item.status for item in items]

        # 所有明细已取消
        if all(s == SalesOrderItemStatus.CANCELLED for s in statuses):
            sales_order.status = SalesOrderStatus.CANCELLED

        # 所有明细已发货
        elif all(s == SalesOrderItemStatus.SHIPPED for s in statuses):
            sales_order.status = SalesOrderStatus.COMPLETED

        # 有生产中的明细
        elif any(s == SalesOrderItemStatus.PRODUCTION for s in statuses):
            sales_order.status = SalesOrderStatus.PRODUCTION

        # 所有明细待发货
        elif all(s == SalesOrderItemStatus.READY for s in statuses):
            sales_order.status = SalesOrderStatus.CONFIRMED

        sales_order.save(update_fields=['status'])


class ProductionOrderService:
    """生产订单服务类"""

    @staticmethod
    def update_production_progress(
        production_item: ProductionOrderItem,
        completed_qty: Decimal,
        qualified_qty: Decimal,
        defective_qty: Decimal,
        user,
    ) -> dict:
        """
        更新生产进度

        :param production_item: 生产订单明细对象
        :param completed_qty: 完成数量
        :param qualified_qty: 合格数量
        :param defective_qty: 次品数量
        :param user: 当前用户
        :return: 更新结果
        """
        result = {
            'success': True,
            'message': '',
            'status_changed': False,
        }

        with transaction.atomic():
            old_status = production_item.status

            # 更新数量
            production_item.completed_qty = completed_qty
            production_item.qualified_qty = qualified_qty
            production_item.defective_qty = defective_qty

            # 更新进度
            if production_item.planned_qty > 0:
                production_item.process_progress = int(
                    (completed_qty / production_item.planned_qty) * 100
                )

            # 更新状态
            if completed_qty >= production_item.planned_qty:
                production_item.status = ProductionOrderItemStatus.COMPLETED
            elif completed_qty > 0:
                production_item.status = ProductionOrderItemStatus.IN_PROGRESS

            production_item.save()

            # 同步到销售订单明细
            SalesOrderService.sync_production_status_to_sales(production_item)

            # 更新生产订单主状态
            ProductionOrderService._update_production_order_status(production_item.production_order)

            result['status_changed'] = old_status != production_item.status
            result['message'] = f'进度更新成功，当前状态: {production_item.get_status_display()}'  # type: ignore

        return result

    @staticmethod
    def _update_production_order_status(production_order: ProductionOrder) -> None:
        """
        根据明细状态更新生产订单主状态

        :param production_order: 生产订单对象
        """
        items = production_order.items.all()  # type: ignore

        if not items.exists():
            return

        statuses = [item.status for item in items]

        # 所有明细已取消
        if all(s == ProductionOrderItemStatus.CANCELLED for s in statuses):
            production_order.status = ProductionOrderStatus.CANCELLED

        # 所有明细已完成
        elif all(s == ProductionOrderItemStatus.COMPLETED for s in statuses):
            production_order.status = ProductionOrderStatus.COMPLETED

        # 有生产中的明细
        elif any(s == ProductionOrderItemStatus.IN_PROGRESS for s in statuses):
            production_order.status = ProductionOrderStatus.IN_PROGRESS

        # 所有明细已确认
        elif all(s == ProductionOrderItemStatus.PENDING for s in statuses):
            production_order.status = ProductionOrderStatus.PENDING

        production_order.save(update_fields=['status'])

    @staticmethod
    def cancel_production_order_item(
        production_item: ProductionOrderItem,
        cancel_reason: str,
        user,
    ) -> dict:
        """
        取消生产订单明细（从生产端发起）

        :param production_item: 生产订单明细对象
        :param cancel_reason: 取消原因
        :param user: 当前用户
        :return: 处理结果
        """
        result = {
            'success': True,
            'message': '',
            'sales_item_updated': False,
        }

        with transaction.atomic():
            # 调用销售订单服务处理取消逻辑
            cancel_result = SalesOrderService._handle_production_item_cancel(
                production_item=production_item,
                cancel_reason=cancel_reason,
                user=user,
            )

            # 同步更新销售订单明细状态
            if production_item.sales_order_item_id:
                try:
                    sales_item = SalesOrderItem.objects.get(id=production_item.sales_order_item_id)
                    sales_item.status = SalesOrderItemStatus.CANCELLED
                    sales_item.cancel_reason = cancel_reason
                    sales_item.cancelled_at = timezone.now()
                    sales_item.cancelled_by = user
                    sales_item.save()

                    # 更新销售订单主状态
                    SalesOrderService._update_sales_order_status(sales_item.sales_order)

                    result['sales_item_updated'] = True
                except SalesOrderItem.DoesNotExist:
                    pass

            result['message'] = cancel_result['message']

        return result

class StatementService:
    """对账单服务类"""

    @staticmethod
    def check_order_available_for_statement(
        order: SalesOrder,
        period_start,
        period_end,
    ) -> bool:
        """
        检查订单是否可用于生成对账单
        """
        # 订单状态必须有效
        if order.status in [SalesOrderStatus.DRAFT, SalesOrderStatus.CANCELLED]:
            return False
        
        # 订单不能已关联其他对账单
        if order.statement_id is not None:
            return False
        
        # 订单日期必须在账期内
        if not (period_start <= order.order_date <= period_end):
            return False
        
        return True

    @staticmethod
    @transaction.atomic
    def generate_statement(
        customer_id: int,
        period_start,
        period_end,
        user,
        tenant_id: int,
        statement_type: str = 'single',
        batch_no: str = '',
    ) -> dict:
        """
        生成对账单
        """
        from .models import Statement, StatementItem, StatementStatus, StatementPaymentStatus
        
        # 查询符合条件的订单（使用 select_for_update 防止并发）
        orders = SalesOrder.objects.select_for_update().filter(
            customer_id=customer_id,
            tenant_id=tenant_id,
            statement_id__isnull=True,
            order_date__range=[period_start, period_end],
            status__in=[SalesOrderStatus.CONFIRMED, SalesOrderStatus.PRODUCTION, 
                       SalesOrderStatus.SHIPPED, SalesOrderStatus.COMPLETED],
            is_deleted=False,
        )
        
        if not orders.exists():
            return {
                'success': False,
                'message': '该时间段内没有可生成对账单的订单',
            }
        
        # 生成对账单号
        import random
        today = timezone.now().strftime('%Y%m%d')
        random_num = str(random.randint(0, 9999)).zfill(4)
        statement_no = f'ST{today}{random_num}'
        
        while Statement.objects.filter(statement_no=statement_no).exists():
            random_num = str(random.randint(0, 9999)).zfill(4)
            statement_no = f'ST{today}{random_num}'
        
        total_amount = sum(order.total_amount for order in orders)
        
        statement = Statement.objects.create(
            statement_no=statement_no,
            customer_id=customer_id,
            statement_date=timezone.now().date(),
            period_start=period_start,
            period_end=period_end,
            statement_type=statement_type,
            batch_no=batch_no,
            total_amount=total_amount,
            paid_amount=Decimal('0'),
            payment_status=StatementPaymentStatus.UNPAID,
            status=StatementStatus.PENDING,
            tenant_id=tenant_id,
            remarks=f'账期：{period_start} 至 {period_end}',
        )
        
        for order in orders:
            order.statement_id = statement.id  # type: ignore
            order.statement_no = statement.statement_no
            order.save(update_fields=['statement_id', 'statement_no'])

            for order_item in order.items.all():  # type: ignore
                # 从关联产品中获取图片 URL
                product_image_url = ''
                if order_item.product and hasattr(order_item.product, 'main_image'):
                    product_image_url = order_item.product.main_image or ''
                
                StatementItem.objects.create(
                    statement=statement,
                    sales_order=order,
                    sales_order_item=order_item,
                    product_code=order_item.product_code,
                    product_name=order_item.product_name,
                    product_image_url=product_image_url,
                    specification=order_item.spec_name or '',
                    unit=order_item.unit or '',
                    quantity=order_item.quantity,
                    unit_price=order_item.unit_price,
                    line_total=order_item.line_total,
                    paid_amount=Decimal('0'),
                    tenant_id=tenant_id,
                )
        
        return {
            'success': True,
            'message': '对账单生成成功',
            'statement': statement,
        }

    @staticmethod
    @transaction.atomic
    def generate_batch_statements(
        period_start,
        period_end,
        user,
        tenant_id: int,
    ) -> dict:
        """
        批量生成对账单
        """
        import random
        
        today = timezone.now().strftime('%Y%m%d')
        batch_no = f'BATCH{today}{str(random.randint(0, 9999)).zfill(4)}'
        
        customers_with_orders = SalesOrder.objects.filter(
            tenant_id=tenant_id,
            statement_id__isnull=True,
            order_date__range=[period_start, period_end],
            status__in=[SalesOrderStatus.CONFIRMED, SalesOrderStatus.PRODUCTION,
                       SalesOrderStatus.SHIPPED, SalesOrderStatus.COMPLETED],
            is_deleted=False,
        ).values_list('customer_id', flat=True).distinct()
        
        if not customers_with_orders.exists():
            return {
                'success': False,
                'message': '该时间段内没有可生成对账单的订单',
            }
        
        results = []
        success_count = 0
        
        for customer_id in customers_with_orders:
            result = StatementService.generate_statement(
                customer_id=customer_id,
                period_start=period_start,
                period_end=period_end,
                user=user,
                tenant_id=tenant_id,
                statement_type='batch',
                batch_no=batch_no,
            )
            results.append(result)
            if result['success']:
                success_count += 1
        
        return {
            'success': True,
            'message': f'批量生成完成，成功 {success_count} 个，失败 {len(customers_with_orders) - success_count} 个',
            'batch_no': batch_no,
            'results': results,
        }

    @staticmethod
    @transaction.atomic
    def make_payment(
        statement_id: int,
        amount: Decimal,
        payment_method: str,
        payment_date,
        user,
        tenant_id: int,
        voucher_no: str = '',
        remarks: str = '',
    ) -> dict:
        """
        对账单付款
        """
        from .models import Statement, StatementPaymentRecord, StatementPaymentStatus
        
        try:
            statement = Statement.objects.select_for_update().get(
                id=statement_id,
                tenant_id=tenant_id,
            )
        except Statement.DoesNotExist:
            return {
                'success': False,
                'message': '对账单不存在',
            }
        
        unpaid_amount = statement.total_amount - statement.paid_amount
        if amount <= 0:
            return {
                'success': False,
                'message': '付款金额必须大于 0',
            }
        if amount > unpaid_amount:
            return {
                'success': False,
                'message': f'付款金额不能超过未付金额 {unpaid_amount}',
            }
        
        today = timezone.now().strftime('%Y%m%d')
        method_map = {
            'cash': 'CASH',
            'bank': 'BANK',
            'alipay': 'ALIPAY',
            'wechat': 'WECHAT',
            'other': 'OTHER',
        }
        method_code = method_map.get(payment_method, 'OTHER')
        prefix = f'SP{today}-{method_code}-'
        
        from django.db.models import Max
        max_no = StatementPaymentRecord.objects.filter(
            payment_no__startswith=prefix
        ).aggregate(max_seq=Max('payment_no')).get('max_seq')
        
        seq = 1
        if max_no:
            try:
                seq = int(max_no[-4:]) + 1
            except (ValueError, IndexError):
                seq = 1
        
        payment_no = f'{prefix}{str(seq).zfill(4)}'
        
        payment_record = StatementPaymentRecord.objects.create(
            statement=statement,
            payment_no=payment_no,
            payment_method=payment_method,
            amount=amount,
            payment_date=payment_date,
            voucher_no=voucher_no,
            operator=user,
            tenant_id=tenant_id,
            remarks=remarks,
        )
        
        statement.paid_amount += amount
        statement.update_payment_status()
        statement.save(update_fields=['paid_amount', 'payment_status'])
        
        StatementService._allocate_payment_to_items(statement, amount)
        
        return {
            'success': True,
            'message': '付款成功',
            'payment_record': payment_record,
            'statement': statement,
        }

    @staticmethod
    def _allocate_payment_to_items(statement, amount: Decimal):
        """将付款分摊到对账单明细"""
        from .models import StatementItem
        
        items = StatementItem.objects.filter(statement=statement).exclude(line_total__lte=0)
        
        if not items.exists():
            return
        
        total_unpaid = sum(item.line_total - item.paid_amount for item in items)
        if total_unpaid <= 0:
            return
        
        remaining_amount = amount
        for i, item in enumerate(items):
            if remaining_amount <= 0:
                break
            
            item_unpaid = item.line_total - item.paid_amount
            
            if i == len(items) - 1:
                allocate = min(remaining_amount, item_unpaid)
            else:
                ratio = item_unpaid / total_unpaid
                allocate = amount * ratio
            
            item.paid_amount += allocate
            item.save(update_fields=['paid_amount'])
            remaining_amount -= allocate
