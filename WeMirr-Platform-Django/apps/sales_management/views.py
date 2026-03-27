"""
销售订单管理模块 - 视图集
复用现有系统 TenantAwareViewSet 和 BulkOperationMixin
"""
import random
import time

from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Count, Sum
from django.utils import timezone
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter

from apps.core.views.base import TenantAwareViewSet, BulkOperationMixin
from apps.core.exceptions import BusinessException
from .models import (
    SalesOrder,
    SalesOrderItem,
    DeliveryRecord,
    DeliveryItem,
    Statement,
    PaymentRecord,
    PaymentReminder,
)
from .serializers import (
    SalesOrderListSerializer,
    SalesOrderDetailSerializer,
    SalesOrderBriefSerializer,
    SalesOrderItemSerializer,
    DeliveryRecordSerializer,
    StatementSerializer,
    PaymentRecordSerializer,
    PaymentReminderSerializer,
    StatementGenerateSerializer,
    StatementPaymentSerializer,
)
from .filters import SalesOrderFilter


def create_production_order_for_sales_order(sales_order, items_need_production, tenant_id):
    """
    为销售订单创建生产订单
    :param sales_order: 销售订单对象
    :param items_need_production: 需要生产的订单项列表 [(item_data, shortage_qty, sales_item), ...]
    :param tenant_id: 租户ID
    :return: 创建的生产订单对象
    """
    from apps.production_management.models import ProductionOrder, ProductionOrderItem
    from decimal import Decimal

    # 生成生产单号: PO + 日期 + 4位随机数
    today = timezone.now().strftime('%Y%m%d')
    random_num = str(random.randint(0, 9999)).zfill(4)
    order_no = f'PO{today}{random_num}'

    # 确保生产单号唯一
    while ProductionOrder.objects.filter(order_no=order_no).exists():
        random_num = str(random.randint(0, 9999)).zfill(4)
        order_no = f'PO{today}{random_num}'

    # 创建生产订单
    production_order = ProductionOrder.objects.create(
        order_no=order_no,
        order_date=timezone.now().date(),
        sales_order_id=sales_order.id,
        status='pending',  # 待审核
        priority='normal',
        remarks=f'由销售订单 {sales_order.order_no} 自动生成',
        tenant_id=tenant_id
    )

    # 创建生产订单明细（关联销售订单明细）
    for item_info in items_need_production:
        item_data = item_info[0]
        shortage_qty = item_info[1]
        sales_item = item_info[2] if len(item_info) > 2 else None

        # 优先从 sales_item 获取产品信息（已保存的快照）
        if sales_item:
            product_id = sales_item.product_id
            product_code = sales_item.product_code
            product_name = sales_item.product_name
            specification = sales_item.spec_name or ''
            unit = sales_item.unit or ''
        else:
            # 后备方案：从 item_data 获取
            product_id = item_data.get('product_id')
            product_code = item_data.get('product_code', '')
            product_name = item_data.get('product_name', '')
            specification = item_data.get('specifications', '') or item_data.get('spec_name', '')
            unit = item_data.get('unit', '')

        production_item = ProductionOrderItem.objects.create(
            production_order=production_order,
            product_id=product_id,
            product_code=product_code,
            product_name=product_name,
            specification=specification,
            unit=unit,
            sales_order_item_id=sales_item.id if sales_item else None,
            status='pending',
            planned_qty=Decimal(str(shortage_qty)),
            original_planned_qty=Decimal(str(shortage_qty)),
            completed_qty=Decimal('0'),
        )

        # 更新销售订单明细的生产关联
        if sales_item:
            sales_item.production_order_id = production_order.id  # type: ignore
            sales_item.production_order_item_id = production_item.id  # type: ignore
            sales_item.status = 'production'
            sales_item.save(update_fields=['production_order_id', 'production_order_item_id', 'status'])

    return production_order


class SalesOrderViewSet(TenantAwareViewSet, BulkOperationMixin):
    """销售订单管理视图集"""

    queryset = SalesOrder.objects.select_related(
        'customer', 'sales_person', 'approved_by', 'created_by'
    ).prefetch_related(
        'items__product'
    ).all()

    serializer_class = SalesOrderDetailSerializer
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = SalesOrderFilter
    search_fields = ['order_no', 'customer__customer_name', 'remarks']
    ordering_fields = ['created_at', 'order_date', 'total_amount', 'status']
    ordering = ['-order_date', '-id']

    def _generate_payment_no(self, payment_method: str) -> str:
        """
        自动生成付款单号
        格式：FK + 日期(YYYYMMDD) + 付款方式缩写 + 4位序号
        例如：FK20260324-BANK-0001
        """
        from django.db.models import Max

        # 付款方式缩写映射
        method_map = {
            'cash': 'CASH',
            'bank': 'BANK',
            'alipay': 'ALIPAY',
            'wechat': 'WECHAT',
            'other': 'OTHER',
        }
        method_code = method_map.get(payment_method, 'OTHER')

        # 获取当前日期
        today = timezone.now().strftime('%Y%m%d')
        prefix = f'FK{today}-{method_code}-'

        # 查询当天该付款方式的最大序号
        max_no = PaymentRecord.objects.filter(
            payment_no__startswith=prefix
        ).aggregate(max_seq=Max('payment_no')).get('max_seq')

        if max_no:
            # 提取序号并+1
            try:
                seq = int(max_no[-4:]) + 1
            except (ValueError, IndexError):
                seq = 1
        else:
            seq = 1

        return f'{prefix}{str(seq).zfill(4)}'

    def perform_create(self, serializer):
        """创建时自动生成订单号并处理订单项，库存不足时自动创建生产订单"""
        from apps.product_management.models import ProductSpecification
        from decimal import Decimal

        # 生成订单号: SO + 日期 + 4位随机数
        today = timezone.now().strftime('%Y%m%d')
        random_num = str(random.randint(0, 9999)).zfill(4)
        order_no = f'SO{today}{random_num}'

        # 确保订单号唯一
        while SalesOrder.objects.filter(order_no=order_no).exists():
            random_num = str(random.randint(0, 9999)).zfill(4)
            order_no = f'SO{today}{random_num}'

        # 设置创建人
        user = self.request.user if self.request.user.is_authenticated else None

        # 获取订单项数据
        items_data = self.request.data.pop('items_write', [])  # type: ignore

        # 保存订单
        order = serializer.save(order_no=order_no, created_by=user)

        # 检查库存并记录需要生产的订单项
        items_need_production = []
        production_order = None
        total_amount = Decimal('0')

        for item_data in items_data:
            quantity = Decimal(str(item_data.get('quantity', 1)))
            unit_price = Decimal(str(item_data.get('unit_price', 0)))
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

            # 计算小计
            line_total = quantity * unit_price
            total_amount += line_total

            # 创建销售订单项
            sales_item = SalesOrderItem.objects.create(
                sales_order=order,
                product_id=item_data.get('product_id'),
                product_name=item_data.get('product_name', ''),
                product_code=item_data.get('product_code', ''),
                unit=item_data.get('unit', ''),
                quantity=quantity,
                unit_price=unit_price,
                line_total=line_total,
                spec_name=item_data.get('specifications', ''),
                specification_id=specification_id,
                remarks=item_data.get('remarks', '')
            )

            # 如果库存不足，记录需要生产（包含销售订单项对象）
            if shortage_qty > 0:
                items_need_production.append((item_data, shortage_qty, sales_item))

        # 更新订单总金额
        order.total_amount = total_amount

        # 处理定金：将定金加到已付金额
        deposit_amount = Decimal(str(self.request.data.get('deposit_amount', 0)))  # type: ignore
        if deposit_amount > 0:
            order.paid_amount = deposit_amount

        order.save(update_fields=['total_amount', 'paid_amount'])

        # 如果有需要生产的订单项，创建生产订单
        if items_need_production:
            create_production_order_for_sales_order(
                order,
                items_need_production,
                order.tenant_id
            )
            # 更新订单状态为生产中
            order.status = 'production'
            order.save(update_fields=['status'])

    def perform_update(self, serializer):
        """更新时处理订单项"""
        order = serializer.save()

        # 获取订单项数据
        items_data = self.request.data.get('items_write', [])  # type: ignore

        if items_data:
            # 删除旧的订单项
            order.items.all().delete()

            # 创建新的订单项
            for item_data in items_data:
                SalesOrderItem.objects.create(
                    sales_order=order,
                    product_id=item_data.get('product_id'),
                    product_name=item_data.get('product_name', ''),
                    product_code=item_data.get('product_code', ''),
                    quantity=item_data.get('quantity', 1),
                    unit_price=item_data.get('unit_price', 0),
                    spec_name=item_data.get('specifications', ''),
                    specification_id=item_data.get('specification_id'),
                    remarks=item_data.get('remarks', '')
                )

    def get_serializer_class(self):  # type: ignore
        """根据动作选择序列化器"""
        if self.action == 'list':
            return SalesOrderListSerializer
        elif self.action in ['brief', 'select', 'page']:
            return SalesOrderBriefSerializer
        return SalesOrderDetailSerializer

    @action(detail=False, methods=['post'])
    def page(self, request):
        """分页查询（POST 方式）"""
        queryset = self.filter_queryset(self.get_queryset())

        page = request.data.get('page', 1)
        page_size = request.data.get('pageSize', request.data.get('size', 20))

        start = (int(page) - 1) * int(page_size)
        end = start + int(page_size)

        total = queryset.count()
        items = queryset[start:end]

        serializer = self.get_serializer(items, many=True)

        return Response({
            'current': int(page),
            'size': int(page_size),
            'total': total,
            'records': serializer.data,
        })

    @action(detail=False, methods=['get'])
    def statistics(self, request):
        """获取销售统计数据"""
        queryset = self.filter_queryset(self.get_queryset())

        data = {
            'total_count': queryset.count(),
            'by_status': list(queryset.values('status').annotate(
                count=Count('id'),
                total_amount=Sum('total_amount')
            ).order_by('status')),
            'total_amount': queryset.aggregate(
                total=Sum('total_amount')
            )['total'] or 0,
            'total_paid': queryset.aggregate(
                total=Sum('paid_amount')
            )['total'] or 0,
            'total_unpaid': queryset.aggregate(
                total=Sum('total_amount') - Sum('paid_amount')
            )['total'] or 0,
        }

        return Response(data)

    @action(detail=False, methods=['get'])
    def select(self, request):
        """获取销售订单选择列表"""
        queryset = self.filter_queryset(self.get_queryset())
        queryset = queryset.exclude(status='cancelled')[:100]

        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def by_customer(self, request):
        """根据客户ID获取订单列表（用于付款记录选择）"""
        from django.db.models import F
        customer_id = request.query_params.get('customer_id')
        if not customer_id:
            return Response({
                'code': status.HTTP_400_BAD_REQUEST,
                'message': '缺少customer_id参数'
            }, status=status.HTTP_400_BAD_REQUEST)

        queryset = self.filter_queryset(self.get_queryset()).filter(
            customer_id=customer_id,
            status__in=['confirmed', 'production', 'shipped', 'completed']
        ).select_related('customer').order_by('-order_date')

        # 返回订单信息，包含付款相关数据
        data = []
        for order in queryset:
            unpaid_amount = order.total_amount - order.paid_amount
            data.append({
                'id': order.id,
                'order_no': order.order_no,
                'order_date': order.order_date,
                'status': order.status,
                'status_display': order.get_status_display(),
                'total_amount': str(order.total_amount),
                'paid_amount': str(order.paid_amount),
                'unpaid_amount': str(unpaid_amount),
                'payment_status': order.payment_status,
                'payment_status_display': order.get_payment_status_display(),
            })

        return Response(data)

    @action(detail=False, methods=['get'])
    def unpaid_customers(self, request):
        """获取有未付款订单的客户列表（用于付款记录选择客户）"""
        from django.db.models import Sum, F, Q
        from apps.customer_management.models import Customer
        
        # 查询有未付款订单的客户
        # 未付款条件：payment_status in ['unpaid', 'partial'] 且订单状态有效 且未删除
        customers_with_unpaid = SalesOrder.objects.filter(
            is_deleted=False,
            status__in=['confirmed', 'production', 'shipped', 'completed'],
            payment_status__in=['unpaid', 'partial']
        ).values_list('customer_id', flat=True).distinct()
        
        # 获取客户信息
        customers = Customer.objects.filter(
            id__in=customers_with_unpaid,
            status='active'
        ).values('id', 'customer_name', 'phone').order_by('customer_name')
        
        # 为每个客户添加未付款金额汇总
        data = []
        for customer in customers:
            # 计算该客户的未付款总额（过滤已删除订单）
            unpaid_orders = SalesOrder.objects.filter(
                customer_id=customer['id'],
                is_deleted=False,
                status__in=['confirmed', 'production', 'shipped', 'completed'],
                payment_status__in=['unpaid', 'partial']
            ).aggregate(
                total_amount=Sum('total_amount'),
                paid_amount=Sum('paid_amount')
            )
            
            total = unpaid_orders['total_amount'] or 0
            paid = unpaid_orders['paid_amount'] or 0
            unpaid = total - paid

            # 只返回未付款金额大于0的客户
            if unpaid <= 0:
                continue

            data.append({
                'id': customer['id'],
                'customer_name': customer['customer_name'],
                'phone': customer['phone'],
                'unpaid_amount': str(unpaid),
                'unpaid_order_count': SalesOrder.objects.filter(
                    customer_id=customer['id'],
                    is_deleted=False,
                    status__in=['confirmed', 'production', 'shipped', 'completed'],
                    payment_status__in=['unpaid', 'partial']
                ).count()
            })
        
        return Response(data)

    @action(detail=True, methods=['get', 'post'])
    def items(self, request, pk=None):
        """订单明细管理"""
        order = self.get_object()

        if request.method == 'GET':
            items = order.items.all()
            serializer = SalesOrderItemSerializer(items, many=True)
            return Response({
                'code': status.HTTP_200_OK,
                'message': 'success',
                'data': serializer.data,
                'timestamp': int(time.time() * 1000)
            })

        elif request.method == 'POST':
            serializer = SalesOrderItemSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            serializer.save(sales_order=order)
            return Response({
                'code': status.HTTP_200_OK,
                'message': 'created',
                'data': serializer.data,
                'timestamp': int(time.time() * 1000)
            }, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def submit(self, request, pk=None):
        """提交订单"""
        order = self.get_object()

        if order.status != 'draft':
            raise BusinessException('只有草稿状态的订单可以提交')

        order.status = 'pending'
        order.save(update_fields=['status', 'updated_at'])

        return Response({
            'code': status.HTTP_200_OK,
            'message': '订单已提交'
        })

    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        """审批订单"""
        order = self.get_object()

        if order.status != 'pending':
            raise BusinessException('只有待审核状态的订单可以审批')

        order.status = 'confirmed'
        order.approved_by = request.user
        order.approved_at = timezone.now()
        order.save(update_fields=['status', 'approved_by', 'approved_at', 'updated_at'])

        return Response({
            'code': status.HTTP_200_OK,
            'message': '审批完成'
        })

    @action(detail=True, methods=['get', 'post'])
    def deliveries(self, request, pk=None):
        """发货记录管理"""
        order = self.get_object()

        if request.method == 'GET':
            deliveries = order.deliveries.all()
            serializer = DeliveryRecordSerializer(deliveries, many=True)
            return Response({
                'code': status.HTTP_200_OK,
                'message': 'success',
                'data': serializer.data,
                'timestamp': int(time.time() * 1000)
            })

        elif request.method == 'POST':
            serializer = DeliveryRecordSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            serializer.save(sales_order=order, operator=request.user)
            return Response({
                'code': status.HTTP_200_OK,
                'message': 'created',
                'data': serializer.data,
                'timestamp': int(time.time() * 1000)
            }, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['get', 'post'])
    def payments(self, request, pk=None):
        """付款记录管理"""
        order = self.get_object()

        if request.method == 'GET':
            payments = order.payments.all()
            serializer = PaymentRecordSerializer(payments, many=True)
            return Response({
                'code': status.HTTP_200_OK,
                'message': 'success',
                'data': serializer.data,
                'timestamp': int(time.time() * 1000)
            })

        elif request.method == 'POST':
            serializer = PaymentRecordSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)

            # 生成付款单号
            payment_method = serializer.validated_data.get('payment_method', 'other')
            payment_no = self._generate_payment_no(payment_method)

            payment = serializer.save(
                sales_order=order,
                operator=request.user,
                payment_no=payment_no
            )

            # 更新已付金额和付款状态
            order.paid_amount += payment.amount
            if order.paid_amount >= order.total_amount:
                order.payment_status = 'paid'
            elif order.paid_amount > 0:
                order.payment_status = 'partial'
            order.save(update_fields=['paid_amount', 'payment_status', 'updated_at'])

            return Response({
                'code': status.HTTP_200_OK,
                'message': 'created',
                'data': serializer.data,
                'timestamp': int(time.time() * 1000)
            }, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post', 'patch'])
    def update_status(self, request, pk=None):
        """更新订单状态"""
        order = self.get_object()
        new_status = request.data.get('status')
        remarks = request.data.get('remarks', '')

        if not new_status:
            return Response(
                {'code': 400, 'message': '状态不能为空'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # 验证状态转换
        valid_transitions = {
            'draft': ['pending'],
            'pending': ['confirmed', 'cancelled'],
            'confirmed': ['production', 'cancelled'],
            'production': ['shipped', 'cancelled'],
            'shipped': ['completed'],
            'completed': [],
            'cancelled': [],
        }

        if new_status not in valid_transitions.get(order.status, []):
            # 允许管理员任意转换状态
            if not request.user.is_staff:
                return Response(
                    {'code': 400, 'message': f'不能从 {order.get_status_display()} 转换到 {new_status}'},
                    status=status.HTTP_400_BAD_REQUEST
                )

        old_status = order.status
        order.status = new_status
        order.save(update_fields=['status', 'updated_at'])

        # 记录状态变更日志
        from .models import OrderAuditLog
        OrderAuditLog.objects.create(
            order=order,
            action_type='status_change',
            field_name='status',
            old_value=old_status,
            new_value=new_status,
            operator=request.user if request.user.is_authenticated else None,
            remarks=remarks
        )

        return Response({
            'code': 200,
            'message': '状态更新成功',
            'data': {'status': new_status}
        })

    @action(detail=False, methods=['get'])
    def recent_activities(self, request):
        """获取最近活动记录"""
        limit = int(request.query_params.get('limit', 10))
        
        # 获取最近的订单操作日志
        from .models import OrderAuditLog
        activities = OrderAuditLog.objects.select_related(
            'order', 'operator'
        ).order_by('-created_at')[:limit]

        data = []
        for activity in activities:
            icon_map = {
                'create': 'mdi:plus-circle',
                'update': 'mdi:pencil',
                'status_change': 'mdi:swap-horizontal',
                'delete': 'mdi:delete',
            }
            color_map = {
                'create': 'green',
                'update': 'blue',
                'status_change': 'orange',
                'delete': 'red',
            }

            data.append({
                'id': activity.id,  # type: ignore
                'title': f'订单 {activity.order.order_no}',
                'description': activity.get_action_type_display(),  # type: ignore
                'activity_date': activity.created_at,
                'icon': icon_map.get(activity.action_type, 'mdi:information'),
                'color': color_map.get(activity.action_type, 'blue'),
                'operator': activity.operator.username if activity.operator else '系统',
            })

        return Response({'code': 2000, 'data': data})

    @action(detail=True, methods=['get'])
    def audit_logs(self, request, pk=None):
        """获取订单操作日志"""
        order = self.get_object()
        
        from .models import OrderAuditLog
        logs = OrderAuditLog.objects.filter(
            order=order
        ).select_related('operator').order_by('-created_at')

        data = []
        for log in logs:
            data.append({
                'id': log.id,
                'action_type': log.action_type,
                'field_name': log.field_name,
                'old_value': log.old_value,
                'new_value': log.new_value,
                'operator': log.operator.id if log.operator else None,
                'operator_name': log.operator.username if log.operator else '系统',
                'ip_address': log.ip_address,
                'remarks': log.remarks,
                'created_at': log.created_at,
            })

        return Response(data)


class SalesOrderItemViewSet(TenantAwareViewSet):
    """销售订单明细视图集"""

    queryset = SalesOrderItem.objects.select_related(
        'sales_order', 'product', 'specification'
    ).all()
    serializer_class = SalesOrderItemSerializer
    filterset_fields = ['sales_order', 'product', 'specification', 'status']
    search_fields = ['product_code', 'product_name']
    ordering = ['sales_order', 'id']

    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        """
        取消销售订单明细

        请求体:
        {
            "cancel_reason": "客户退单原因"
        }

        响应:
        {
            "code": 200,
            "message": "取消成功",
            "data": {
                "production_action": "cancelled|partially_cancelled|completed_no_cancel|no_action",
                "production_item": {...}
            }
        }
        """
        from .services import SalesOrderService

        sales_item = self.get_object()
        cancel_reason = request.data.get('cancel_reason', '')

        if not cancel_reason:
            return Response(
                {'code': 400, 'message': '取消原因不能为空'},
                status=status.HTTP_400_BAD_REQUEST
            )

        result = SalesOrderService.cancel_sales_order_item(
            sales_item=sales_item,
            cancel_reason=cancel_reason,
            user=request.user,
        )

        if result['success']:
            return Response({
                'code': 200,
                'message': result['message'],
                'data': {
                    'production_action': result.get('production_action'),
                    'production_item': result.get('production_item'),
                }
            })
        else:
            return Response(
                {'code': 400, 'message': result['message']},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=True, methods=['get'])
    def production_status(self, request, pk=None):
        """
        获取销售订单明细关联的生产状态

        响应:
        {
            "code": 200,
            "data": {
                "has_production": true,
                "production_order_id": 123,
                "production_order_no": "PO20240322001",
                "production_item": {
                    "status": "in_progress",
                    "planned_qty": 100,
                    "completed_qty": 50,
                    "process_progress": 50
                }
            }
        }
        """
        from apps.production_management.models import ProductionOrder, ProductionOrderItem

        sales_item = self.get_object()

        result = {
            'has_production': False,
            'production_order_id': None,
            'production_order_no': None,
            'production_item': None,
        }

        if sales_item.production_order_id:
            result['has_production'] = True
            result['production_order_id'] = sales_item.production_order_id

            try:
                production_order = ProductionOrder.objects.get(id=sales_item.production_order_id)
                result['production_order_no'] = production_order.order_no
                result['production_order_status'] = production_order.status
            except ProductionOrder.DoesNotExist:
                pass

        if sales_item.production_order_item_id:
            try:
                production_item = ProductionOrderItem.objects.get(id=sales_item.production_order_item_id)
                result['production_item'] = {
                    'id': production_item.id,
                    'status': production_item.status,
                    'status_display': production_item.get_status_display(),
                    'planned_qty': str(production_item.planned_qty),
                    'original_planned_qty': str(production_item.original_planned_qty),
                    'completed_qty': str(production_item.completed_qty),
                    'cancelled_qty': str(production_item.cancelled_qty),
                    'process_progress': production_item.process_progress,
                }
            except ProductionOrderItem.DoesNotExist:
                pass

        return Response({
            'code': 200,
            'data': result
        })

    @action(detail=False, methods=['post'])
    def batch_cancel(self, request):
        """
        批量取消销售订单明细

        请求体:
        {
            "item_ids": [1, 2, 3],
            "cancel_reason": "客户退单原因"
        }
        """
        from .services import SalesOrderService

        item_ids = request.data.get('item_ids', [])
        cancel_reason = request.data.get('cancel_reason', '')

        if not item_ids:
            return Response(
                {'code': 400, 'message': '请选择要取消的明细'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if not cancel_reason:
            return Response(
                {'code': 400, 'message': '取消原因不能为空'},
                status=status.HTTP_400_BAD_REQUEST
            )

        results = []
        success_count = 0
        fail_count = 0

        for item_id in item_ids:
            try:
                sales_item = SalesOrderItem.objects.get(id=item_id)
                result = SalesOrderService.cancel_sales_order_item(
                    sales_item=sales_item,
                    cancel_reason=cancel_reason,
                    user=request.user,
                )

                results.append({
                    'item_id': item_id,
                    'success': result['success'],
                    'message': result['message'],
                })

                if result['success']:
                    success_count += 1
                else:
                    fail_count += 1

            except SalesOrderItem.DoesNotExist:
                results.append({
                    'item_id': item_id,
                    'success': False,
                    'message': '明细不存在',
                })
                fail_count += 1

        return Response({
            'code': 200,
            'message': f'成功取消 {success_count} 条，失败 {fail_count} 条',
            'data': {
                'success_count': success_count,
                'fail_count': fail_count,
                'results': results,
            }
        })


class DeliveryRecordViewSet(TenantAwareViewSet):
    """发货记录视图集"""

    queryset = DeliveryRecord.objects.select_related(
        'sales_order', 'operator'
    ).all()
    serializer_class = DeliveryRecordSerializer
    filterset_fields = ['sales_order']
    search_fields = ['delivery_no', 'tracking_no']
    ordering = ['-delivery_date']


class StatementViewSet(TenantAwareViewSet):
    """对账单视图集"""

    queryset = Statement.objects.select_related(
        'customer', 'confirmed_by'
    ).all()
    serializer_class = StatementSerializer
    filterset_fields = ['customer', 'status', 'payment_status', 'statement_type']
    search_fields = ['statement_no', 'customer__customer_name']
    ordering = ['-statement_date']

    def get_serializer_class(self):  # type: ignore
        """根据动作选择序列化器"""
        if self.action == 'generate':
            return StatementGenerateSerializer
        elif self.action == 'payment':
            return StatementPaymentSerializer
        return StatementSerializer

    def destroy(self, request, *args, **kwargs):
        """
        删除对账单时，还原关联订单的 statement_id 和 statement_no
        """
        from apps.sales_management.models import SalesOrder
        
        instance = self.get_object()
        statement_id = instance.id
        statement_no = instance.statement_no
        
        # 还原关联订单的状态
        SalesOrder.objects.filter(
            statement_id=statement_id
        ).update(
            statement_id=None,
            statement_no=None
        )
        
        return super().destroy(request, *args, **kwargs)

    @action(detail=False, methods=['post'])
    def generate(self, request):
        """
        生成对账单（单个客户或批量）
        
        请求体:
        {
            "customer_id": 1,  // 单客户时必需
            "period_start": "2024-01-01",
            "period_end": "2024-01-31",
            "is_batch": false  // 是否批量生成
        }
        """
        from .services import StatementService
        from .serializers import StatementGenerateSerializer
        
        serializer = StatementGenerateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        customer_id = serializer.validated_data.get('customer_id')  # type: ignore
        period_start = serializer.validated_data['period_start']  # type: ignore
        period_end = serializer.validated_data['period_end']  # type: ignore
        is_batch = serializer.validated_data.get('is_batch', False)  # type: ignore
        
        tenant_id = request.tenant_id if hasattr(request, 'tenant_id') else getattr(request.user, 'tenant_id', 0)
        
        if is_batch:
            # 批量生成
            result = StatementService.generate_batch_statements(
                period_start=period_start,
                period_end=period_end,
                user=request.user,
                tenant_id=tenant_id,
            )
        else:
            # 单个客户生成
            if not customer_id:
                return Response({
                    'code': 400,
                    'message': '单客户生成时必须指定 customer_id'
                }, status=400)
            
            result = StatementService.generate_statement(
                customer_id=customer_id,
                period_start=period_start,
                period_end=period_end,
                user=request.user,
                tenant_id=tenant_id,
            )
        
        if result['success']:
            statement = result.get('statement')
            return Response({
                'code': 200,
                'message': result['message'],
                'data': {
                    'statement_id': statement.id if statement else None,
                    'statement_no': statement.statement_no if statement else None,
                    'batch_no': result.get('batch_no'),
                }
            })
        else:
            return Response({
                'code': 400,
                'message': result['message']
            }, status=400)

    @action(detail=True, methods=['get'])
    def items(self, request, pk=None):
        """获取对账单明细列表"""
        statement = self.get_object()
        
        # 分页参数
        page = int(request.query_params.get('page', 1))
        page_size = int(request.query_params.get('pageSize', 20))
        
        # 查询明细
        from .models import StatementItem
        queryset = StatementItem.objects.filter(
            statement=statement,
            tenant_id=statement.tenant_id
        ).select_related('sales_order', 'sales_order_item')
        
        total = queryset.count()
        items = queryset[(page-1)*page_size:page*page_size]
        
        data = []
        for item in items:
            data.append({
                'id': item.id,
                'order_no': item.sales_order.order_no if item.sales_order else '',
                'order_date': item.sales_order.order_date if item.sales_order else '',
                'product_code': item.product_code,
                'product_name': item.product_name,
                'product_image_url': item.product_image_url,
                'specification': item.specification,
                'unit': item.unit,
                'quantity': str(item.quantity),
                'unit_price': str(item.unit_price),
                'line_total': str(item.line_total),
                'paid_amount': str(item.paid_amount),
                'unpaid_amount': str(item.line_total - item.paid_amount),
            })
        
        return Response({
            'code': 200,
            'data': {
                'items': data,
                'total': total,
                'current': page,
                'size': page_size,
            }
        })

    @action(detail=True, methods=['get'])
    def preview(self, request, pk=None):
        """预览对账单数据"""
        statement = self.get_object()
        
        from .models import StatementItem
        
        # 统计信息
        total_items = StatementItem.objects.filter(statement=statement).count()
        total_amount = statement.total_amount
        paid_amount = statement.paid_amount
        unpaid_amount = total_amount - paid_amount
        
        # 订单列表
        from .models import SalesOrder
        orders = SalesOrder.objects.filter(
            statement_id=statement.id,
            tenant_id=statement.tenant_id
        ).values('id', 'order_no', 'order_date', 'total_amount', 'paid_amount')
        
        return Response({
            'code': 200,
            'data': {
                'statement': {
                    'id': statement.id,
                    'statement_no': statement.statement_no,
                    'customer_id': statement.customer_id,
                    'customer_name': statement.customer.customer_name if statement.customer else '',
                    'statement_date': statement.statement_date,
                    'period_start': statement.period_start,
                    'period_end': statement.period_end,
                    'total_amount': str(total_amount),
                    'paid_amount': str(paid_amount),
                    'unpaid_amount': str(unpaid_amount),
                    'payment_status': statement.payment_status,
                    'status': statement.status,
                },
                'summary': {
                    'total_orders': orders.count(),
                    'total_items': total_items,
                    'total_amount': str(total_amount),
                    'paid_amount': str(paid_amount),
                    'unpaid_amount': str(unpaid_amount),
                },
                'orders': list(orders),
            }
        })

    @action(detail=True, methods=['post'])
    def payment(self, request, pk=None):
        """
        对账单统一付款
        
        请求体:
        {
            "amount": 1000.00,
            "payment_method": "bank",
            "payment_date": "2024-01-15 10:00:00",
            "voucher_no": "V20240115001",
            "remarks": "付款备注"
        }
        """
        from .services import StatementService
        from .serializers import StatementPaymentSerializer
        
        statement = self.get_object()
        
        serializer = StatementPaymentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        tenant_id = request.tenant_id if hasattr(request, 'tenant_id') else getattr(request.user, 'tenant_id', None)
        
        result = StatementService.make_payment(
            statement_id=statement.id,
            amount=serializer.validated_data['amount'],
            payment_method=serializer.validated_data['payment_method'],
            payment_date=serializer.validated_data['payment_date'],
            user=request.user,
            tenant_id=tenant_id,
            voucher_no=serializer.validated_data.get('voucher_no'),
            remarks=serializer.validated_data.get('remarks'),
        )
        
        if result['success']:
            return Response({
                'code': 200,
                'message': result['message'],
                'data': {
                    'payment_no': result['payment_record'].payment_no,
                    'amount': str(result['payment_record'].amount),
                    'statement_payment_status': result['statement'].payment_status,
                    'statement_paid_amount': str(result['statement'].paid_amount),
                    'statement_unpaid_amount': str(result['statement'].unpaid_amount),
                }
            })
        else:
            return Response({
                'code': 400,
                'message': result['message']
            }, status=400)

    @action(detail=True, methods=['get'])
    def payment_records(self, request, pk=None):
        """获取对账单付款记录"""
        statement = self.get_object()
        
        from .models import StatementPaymentRecord
        
        queryset = StatementPaymentRecord.objects.filter(
            statement=statement,
            tenant_id=statement.tenant_id
        ).select_related('operator').order_by('-payment_date')
        
        data = []
        for record in queryset:
            data.append({
                'id': record.id,
                'payment_no': record.payment_no,
                'payment_method': record.payment_method,
                'payment_method_display': record.get_payment_method_display(),  # type: ignore
                'amount': str(record.amount),
                'payment_date': record.payment_date,
                'voucher_no': record.voucher_no,
                'operator': record.operator.username if record.operator else '',
                'remarks': record.remarks,
                'created_at': record.created_at,
            })
        
        return Response({
            'code': 200,
            'data': {
                'items': data,
                'total': len(data),
            }
        })

    @action(detail=True, methods=['post'])
    def confirm(self, request, pk=None):
        """确认对账单"""
        statement = self.get_object()

        if statement.status != 'pending':
            raise BusinessException('只有待确认状态的对账单可以确认')

        statement.status = 'confirmed'
        statement.confirmed_by = request.user
        statement.confirmed_at = timezone.now()
        statement.save(update_fields=['status', 'confirmed_by', 'confirmed_at', 'updated_at'])

        return Response({
            'code': status.HTTP_200_OK,
            'message': '对账单已确认'
        })

    @action(detail=True, methods=['post', 'patch'])
    def update_status(self, request, pk=None):
        """更新对账单状态"""
        statement = self.get_object()
        new_status = request.data.get('status')
        remarks = request.data.get('remarks', '')

        if not new_status:
            return Response(
                {'code': 400, 'message': '状态不能为空'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # 验证状态转换
        valid_transitions = {
            'pending': ['confirmed', 'settled'],
            'confirmed': ['settled'],
            'settled': [],
        }

        if new_status not in valid_transitions.get(statement.status, []):
            # 允许管理员任意转换状态
            if not request.user.is_staff:
                return Response(
                    {'code': 400, 'message': f'不能从 {statement.get_status_display()} 转换到 {new_status}'},
                    status=status.HTTP_400_BAD_REQUEST
                )

        old_status = statement.status
        statement.status = new_status
        
        # 如果确认对账单，记录确认人和确认时间
        if new_status == 'confirmed' and old_status == 'pending':
            statement.confirmed_by = request.user
            statement.confirmed_at = timezone.now()
        
        # 如果结算完成，检查付款状态
        if new_status == 'settled':
            if statement.payment_status != 'paid':
                statement.payment_status = 'paid'
        
        statement.save(update_fields=['status', 'confirmed_by', 'confirmed_at', 'payment_status', 'updated_at'])

        # 记录状态变更日志
        from .models import StatementAuditLog
        StatementAuditLog.objects.create(
            statement=statement,
            action_type='status_change',
            field_name='status',
            old_value=old_status,
            new_value=new_status,
            operator=request.user if request.user.is_authenticated else None,
            remarks=remarks
        )

        return Response({
            'code': 200,
            'message': '状态更新成功',
            'data': {'status': new_status}
        })

    @action(detail=False, methods=['get'])
    def available_customers(self, request):
        """获取可生成对账单的客户列表（有未对账订单的客户）"""
        from django.db.models import Q
        from apps.customer_management.models import Customer

        period_start = request.query_params.get('period_start')
        period_end = request.query_params.get('period_end')

        if not period_start or not period_end:
            return Response({
                'code': 400,
                'message': '请提供 period_start 和 period_end 参数'
            }, status=400)

        tenant_id = request.tenant_id if hasattr(request, 'tenant_id') else getattr(request.user, 'tenant_id', None)

        # 查询有未对账订单的客户（statement_id 为空）
        customers_with_unpaid_orders = SalesOrder.objects.filter(
            tenant_id=tenant_id,
            statement_id__isnull=True,
            order_date__range=[period_start, period_end],
            status__in=['confirmed', 'production', 'shipped', 'completed'],
            is_deleted=False,
        ).values_list('customer_id', flat=True).distinct()

        customers = Customer.objects.filter(
            id__in=customers_with_unpaid_orders,
            status='active'
        ).values('id', 'customer_name', 'phone')

        # 为每个客户统计订单信息
        data = []
        for customer in customers:
            orders = SalesOrder.objects.filter(
                customer_id=customer['id'],
                statement_id__isnull=True,
                order_date__range=[period_start, period_end],
                status__in=['confirmed', 'production', 'shipped', 'completed'],
                is_deleted=False,
            )

            data.append({
                'id': customer['id'],
                'customer_name': customer['customer_name'],
                'phone': customer['phone'],
                'order_count': orders.count(),
                'total_amount': str(sum(o.total_amount for o in orders)),
            })

        return Response({
            'code': 200,
            'data': {
                'items': data,
                'total': len(data),
            }
        })


class PaymentRecordViewSet(TenantAwareViewSet):
    """付款记录视图集（录入即生效）"""

    queryset = PaymentRecord.objects.select_related(
        'sales_order', 'operator'
    ).all()
    serializer_class = PaymentRecordSerializer
    filterset_fields = ['sales_order', 'payment_method', 'payment_type']
    search_fields = ['payment_no', 'voucher_no']
    ordering = ['-payment_date']

    def _generate_payment_no(self, payment_method: str) -> str:
        """
        自动生成付款单号
        格式：FK + 日期(YYYYMMDD) + 付款方式缩写 + 4位序号
        例如：FK20260324-BANK-0001
        """
        from django.db.models import Max
        
        # 付款方式缩写映射
        method_map = {
            'cash': 'CASH',
            'bank': 'BANK',
            'alipay': 'ALIPAY',
            'wechat': 'WECHAT',
            'other': 'OTHER',
        }
        method_code = method_map.get(payment_method, 'OTHER')
        
        # 获取当前日期
        today = timezone.now().strftime('%Y%m%d')
        prefix = f'FK{today}-{method_code}-'
        
        # 查询当天该付款方式的最大序号
        max_no = PaymentRecord.objects.filter(
            payment_no__startswith=prefix
        ).aggregate(max_seq=Max('payment_no')).get('max_seq')
        
        if max_no:
            # 提取序号并+1
            try:
                seq = int(max_no[-4:]) + 1
            except (ValueError, IndexError):
                seq = 1
        else:
            seq = 1
        
        return f'{prefix}{str(seq).zfill(4)}'

    def perform_create(self, serializer):
        """创建付款记录时自动生成付款单号并更新订单金额"""
        # 自动生成付款单号
        payment_method = serializer.validated_data.get('payment_method', 'other')
        payment_no = self._generate_payment_no(payment_method)
        
        payment = serializer.save(
            operator=self.request.user,
            payment_no=payment_no
        )

        # 更新订单已付金额
        order = payment.sales_order
        order.paid_amount += payment.amount

        # 更新付款状态
        if order.paid_amount >= order.total_amount:
            order.payment_status = 'paid'
        elif order.paid_amount > 0:
            order.payment_status = 'partial'

        order.save(update_fields=['paid_amount', 'payment_status', 'updated_at'])

    def perform_destroy(self, instance):
        """删除付款记录时扣减订单已付金额"""
        order = instance.sales_order
        order.paid_amount -= instance.amount

        # 更新付款状态
        if order.paid_amount <= 0:
            order.payment_status = 'unpaid'
            order.paid_amount = 0
        elif order.paid_amount < order.total_amount:
            order.payment_status = 'partial'

        order.save(update_fields=['paid_amount', 'payment_status', 'updated_at'])
        instance.delete()


class ReceivablesViewSet(TenantAwareViewSet):
    """应收款台账视图集"""

    queryset = SalesOrder.objects.none()  # 不使用默认 queryset
    serializer_class = SalesOrderListSerializer

    def list(self, request):
        """应收款台账列表（按客户汇总）"""
        from django.db.models import Sum, Count, F, Q
        from decimal import Decimal
        from calendar import monthrange
        from apps.core.context import get_current_tenant_id

        # 获取租户ID
        tenant_id = get_current_tenant_id()
        if not tenant_id and hasattr(request, 'user') and request.user.is_authenticated:
            tenant_id = getattr(request.user, 'tenant_id', None)

        # 查询有效订单（非草稿、非取消、非删除）
        queryset = SalesOrder.objects.filter(
            tenant_id=tenant_id,
            is_deleted=False,
            status__in=['confirmed', 'production', 'shipped', 'completed']
        ).select_related('customer', 'sales_person')

        # 筛选
        customer_id = request.query_params.get('customer')
        payment_status = request.query_params.get('payment_status')
        settlement_month = request.query_params.get('settlement_month')
        search = request.query_params.get('search')

        if customer_id:
            queryset = queryset.filter(customer_id=customer_id)
        if payment_status:
            queryset = queryset.filter(payment_status=payment_status)
        if settlement_month:
            queryset = queryset.filter(settlement_month=settlement_month)
        if search:
            queryset = queryset.filter(
                Q(order_no__icontains=search) |
                Q(customer__customer_name__icontains=search)
            )

        # 按客户分组汇总
        today = timezone.now().date()
        customer_data = queryset.values(
            'customer_id',
            'customer__customer_name',
            'customer__phone',
        ).annotate(
            total_amount=Sum('total_amount'),
            paid_amount=Sum('paid_amount'),
            deposit_amount=Sum('deposit_amount'),
            order_count=Count('id'),
        ).order_by('-total_amount')

        # 计算每个客户的逾期金额
        items = []
        for item in customer_data:
            if item['customer_id'] is None:
                continue

            # 查询该客户的逾期订单
            customer_orders = queryset.filter(customer_id=item['customer_id'])
            overdue_amount = Decimal('0')
            overdue_count = 0

            for order in customer_orders:
                if order.settlement_month and order.payment_status != 'paid':
                    try:
                        year, month = map(int, order.settlement_month.split('-'))
                        last_day = monthrange(year, month)[1]
                        due_date = today.__class__(year, month, last_day)
                        if today > due_date:
                            overdue_amount += order.unpaid_amount
                            overdue_count += 1
                    except (ValueError, TypeError):
                        pass

            # 计算未付金额
            unpaid_amount = (item['total_amount'] or Decimal('0')) - (item['paid_amount'] or Decimal('0'))

            # 判断付款状态
            if item['paid_amount'] and item['paid_amount'] >= item['total_amount']:
                payment_status = 'paid'
            elif item['paid_amount'] and item['paid_amount'] > 0:
                payment_status = 'partial'
            else:
                payment_status = 'unpaid'

            items.append({
                'customer_id': item['customer_id'],
                'customer_name': item['customer__customer_name'] or '',
                'customer_phone': item['customer__phone'] or '',
                'order_count': item['order_count'],
                'total_amount': str(item['total_amount'] or Decimal('0')),
                'paid_amount': str(item['paid_amount'] or Decimal('0')),
                'unpaid_amount': str(unpaid_amount),
                'deposit_amount': str(item['deposit_amount'] or Decimal('0')),
                'payment_status': payment_status,
                'overdue_amount': str(overdue_amount),
                'overdue_count': overdue_count,
                'is_overdue': overdue_count > 0,
            })

        # 分页
        page = int(request.query_params.get('page', 1))
        page_size = int(request.query_params.get('pageSize', 20))

        total = len(items)
        start = (page - 1) * page_size
        end = start + page_size
        paginated_items = items[start:end]

        # 汇总
        summary = {
            'total_receivable': float(sum(Decimal(i['total_amount']) for i in items)),
            'total_paid': float(sum(Decimal(i['paid_amount']) for i in items)),
            'total_unpaid': float(sum(Decimal(i['unpaid_amount']) for i in items)),
            'overdue_amount': float(sum(Decimal(i['overdue_amount']) for i in items)),
            'overdue_count': sum(i['overdue_count'] for i in items),
            'customer_count': total,
        }

        return Response({
            'code': 200,
            'data': {
                'items': paginated_items,
                'total': total,
                'current': page,
                'size': page_size,
                'summary': summary,
            }
        })

    @action(detail=False, methods=['get'])
    def orders(self, request):
        """获取某客户的订单明细"""
        from django.db.models import Sum
        from calendar import monthrange
        from apps.core.context import get_current_tenant_id

        customer_id = request.query_params.get('customer_id')
        if not customer_id:
            return Response({'code': 400, 'message': '缺少客户ID'}, status=400)

        # 获取租户ID
        tenant_id = get_current_tenant_id()
        if not tenant_id and hasattr(request, 'user') and request.user.is_authenticated:
            tenant_id = getattr(request.user, 'tenant_id', None)

        # 查询该客户的订单（排除已删除）
        queryset = SalesOrder.objects.filter(
            tenant_id=tenant_id,
            customer_id=customer_id,
            is_deleted=False,
            status__in=['confirmed', 'production', 'shipped', 'completed']
        ).select_related('customer', 'sales_person').order_by('-created_at')

        today = timezone.now().date()
        items = []
        for order in queryset:
            overdue_days = 0
            if order.settlement_month and order.payment_status != 'paid':
                try:
                    year, month = map(int, order.settlement_month.split('-'))
                    last_day = monthrange(year, month)[1]
                    due_date = today.__class__(year, month, last_day)
                    overdue_days = max(0, (today - due_date).days)
                except (ValueError, TypeError):
                    pass

            items.append({
                'id': order.id,  # type: ignore
                'order_no': order.order_no,
                'order_date': order.order_date,
                'total_amount': str(order.total_amount),
                'paid_amount': str(order.paid_amount),
                'unpaid_amount': str(order.unpaid_amount),
                'deposit_amount': str(order.deposit_amount),
                'payment_status': order.payment_status,
                'settlement_month': order.settlement_month,
                'overdue_days': overdue_days,
                'is_overdue': overdue_days > 0,
                'sales_person': order.sales_person.username if order.sales_person else '',
                'status': order.status,
            })

        return Response({
            'code': 200,
            'data': {
                'items': items,
                'total': len(items),
            }
        })

    @action(detail=False, methods=['get'])
    def export(self, request):
        """导出应收款台账为Excel（按客户汇总）"""
        from django.http import HttpResponse
        from openpyxl import Workbook
        from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
        from openpyxl.utils import get_column_letter
        from django.db.models import Sum, Count, Q
        from calendar import monthrange
        from apps.core.context import get_current_tenant_id
        from decimal import Decimal

        # 获取租户ID
        tenant_id = get_current_tenant_id()
        if not tenant_id and hasattr(request, 'user') and request.user.is_authenticated:
            tenant_id = getattr(request.user, 'tenant_id', None)

        # 查询有效订单（非草稿、非取消、非删除）
        queryset = SalesOrder.objects.filter(
            tenant_id=tenant_id,
            is_deleted=False,
            status__in=['confirmed', 'production', 'shipped', 'completed']
        ).select_related('customer', 'sales_person')

        # 筛选
        customer_id = request.query_params.get('customer')
        payment_status = request.query_params.get('payment_status')
        settlement_month = request.query_params.get('settlement_month')
        search = request.query_params.get('search')

        if customer_id:
            queryset = queryset.filter(customer_id=customer_id)
        if payment_status:
            queryset = queryset.filter(payment_status=payment_status)
        if settlement_month:
            queryset = queryset.filter(settlement_month=settlement_month)
        if search:
            queryset = queryset.filter(
                Q(order_no__icontains=search) |
                Q(customer__customer_name__icontains=search)
            )

        # 按客户分组汇总
        today = timezone.now().date()
        customer_data = queryset.values(
            'customer_id',
            'customer__customer_name',
            'customer__phone',
        ).annotate(
            total_amount=Sum('total_amount'),
            paid_amount=Sum('paid_amount'),
            deposit_amount=Sum('deposit_amount'),
            order_count=Count('id'),
        ).order_by('-total_amount')

        # 创建工作簿
        wb = Workbook()
        ws = wb.active
        ws.title = '应收款台账'  # type: ignore

        # 样式定义
        header_fill = PatternFill(start_color='4472C4', end_color='4472C4', fill_type='solid')
        header_font_white = Font(bold=True, size=12, color='FFFFFF')
        center_align = Alignment(horizontal='center', vertical='center')
        right_align = Alignment(horizontal='right', vertical='center')
        thin_border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )

        # 标题行
        headers = ['序号', '客户名称', '联系电话', '订单数', '应收总额', '已收金额', '未收金额', '定金', '付款状态', '逾期金额', '逾期订单']
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)  # type: ignore
            cell.font = header_font_white  # type: ignore
            cell.fill = header_fill  # type: ignore
            cell.alignment = center_align  # type: ignore
            cell.border = thin_border  # type: ignore

        # 付款状态映射
        payment_status_map = {
            'unpaid': '未付款',
            'partial': '部分付款',
            'paid': '已付清',
        }

        # 数据行
        row_num = 2
        for item in customer_data:
            if item['customer_id'] is None:
                continue

            # 计算逾期金额
            customer_orders = queryset.filter(customer_id=item['customer_id'])
            overdue_amount = Decimal('0')
            overdue_count = 0

            for order in customer_orders:
                if order.settlement_month and order.payment_status != 'paid':
                    try:
                        year, month = map(int, order.settlement_month.split('-'))
                        last_day = monthrange(year, month)[1]
                        due_date = today.__class__(year, month, last_day)
                        if today > due_date:
                            overdue_amount += order.unpaid_amount
                            overdue_count += 1
                    except (ValueError, TypeError):
                        pass

            # 计算未付金额
            unpaid_amount = (item['total_amount'] or Decimal('0')) - (item['paid_amount'] or Decimal('0'))

            # 判断付款状态
            if item['paid_amount'] and item['paid_amount'] >= item['total_amount']:
                pay_status = 'paid'
            elif item['paid_amount'] and item['paid_amount'] > 0:
                pay_status = 'partial'
            else:
                pay_status = 'unpaid'

            row_data = [
                row_num - 1,
                item['customer__customer_name'] or '',
                item['customer__phone'] or '',
                item['order_count'],
                float(item['total_amount'] or 0),
                float(item['paid_amount'] or 0),
                float(unpaid_amount),
                float(item['deposit_amount'] or 0),
                payment_status_map.get(pay_status, pay_status),
                float(overdue_amount),
                overdue_count,
            ]

            for col, value in enumerate(row_data, 1):
                cell = ws.cell(row=row_num, column=col, value=value)  # type: ignore
                cell.border = thin_border  # type: ignore
                if col in [5, 6, 7, 8, 10]:
                    cell.alignment = right_align  # type: ignore
                    cell.number_format = '#,##0.00'  # type: ignore
                elif col in [1, 4, 11]:
                    cell.alignment = center_align  # type: ignore
                else:
                    cell.alignment = Alignment(vertical='center')  # type: ignore

            row_num += 1

        # 汇总行
        summary_row = row_num
        summary_fill = PatternFill(start_color='F2F2F2', end_color='F2F2F2', fill_type='solid')
        summary_data = [
            '合计',
            '',
            '',
            sum(item['order_count'] for item in customer_data if item['customer_id']),
            float(sum(item['total_amount'] or 0 for item in customer_data)),
            float(sum(item['paid_amount'] or 0 for item in customer_data)),
            float(sum((item['total_amount'] or 0) - (item['paid_amount'] or 0) for item in customer_data)),
            float(sum(item['deposit_amount'] or 0 for item in customer_data)),
            '',
            '',
            '',
        ]

        for col, value in enumerate(summary_data, 1):
            cell = ws.cell(row=summary_row, column=col, value=value)  # type: ignore
            cell.font = Font(bold=True)  # type: ignore
            cell.fill = summary_fill  # type: ignore
            cell.border = thin_border  # type: ignore
            if col in [5, 6, 7, 8, 10]:
                cell.alignment = right_align  # type: ignore
                cell.number_format = '#,##0.00'  # type: ignore

        # 设置列宽
        column_widths = [6, 20, 15, 8, 14, 14, 14, 12, 10, 14, 10]
        for col, width in enumerate(column_widths, 1):
            ws.column_dimensions[get_column_letter(col)].width = width  # type: ignore

        # 生成响应
        response = HttpResponse(
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = f'attachment; filename=receivables_{timezone.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
        wb.save(response)

        return response


class PaymentReminderViewSet(TenantAwareViewSet):
    """催款管理视图集"""

    queryset = PaymentReminder.objects.select_related(
        'sales_order', 'customer', 'operator'
    ).all()
    serializer_class = PaymentReminderSerializer
    filterset_fields = ['reminder_type', 'reminder_method', 'response_status']
    search_fields = ['sales_order__order_no']
    ordering = ['-created_at']

    @action(detail=False, methods=['get'])
    def pending(self, request):
        """待处理催款列表"""
        queryset = self.get_queryset().filter(
            response_status='none'
        ).order_by('-overdue_days', '-created_at')

        page = self.paginate_queryset(queryset)
        serializer = self.get_serializer(page, many=True)

        return self.get_paginated_response(serializer.data)

    @action(detail=True, methods=['post'])
    def send(self, request, pk=None):
        """发送催款通知"""
        reminder = self.get_object()

        method = request.data.get('method', 'sms')
        content = request.data.get('content', reminder.content)

        # 更新催款方式
        reminder.reminder_method = method
        reminder.content = content
        reminder.sent_at = timezone.now()
        reminder.operator = request.user
        reminder.save()

        # TODO: 实际发送短信/邮件
        # if method == 'sms':
        #     send_sms.delay(reminder.id)

        return Response({
            'code': 200,
            'message': '催款通知已发送'
        })

    @action(detail=True, methods=['post'])
    def record_response(self, request, pk=None):
        """记录客户回复"""
        reminder = self.get_object()

        response_status = request.data.get('response_status')
        response_remark = request.data.get('response_remark', '')

        if not response_status:
            return Response(
                {'code': 400, 'message': '请选择回复状态'},
                status=status.HTTP_400_BAD_REQUEST
            )

        reminder.response_status = response_status
        reminder.response_remark = response_remark
        reminder.save()

        return Response({
            'code': 200,
            'message': '已记录客户回复'
        })

    @action(detail=False, methods=['post'])
    def manual_remind(self, request):
        """手动发起催款"""
        order_ids = request.data.get('order_ids', [])
        method = request.data.get('method', 'phone')
        content = request.data.get('content', '')

        if not order_ids:
            return Response({'code': 400, 'message': '请选择订单'}, status=400)

        # 获取租户ID
        from apps.core.context import get_current_tenant_id
        tenant_id = get_current_tenant_id()
        if not tenant_id and hasattr(request, 'user') and request.user.is_authenticated:
            tenant_id = getattr(request.user, 'tenant_id', None)

        orders = SalesOrder.objects.filter(
            id__in=order_ids,
            tenant_id=tenant_id
        )
        created_count = 0
        today = timezone.now().date()

        for order in orders:
            # 计算逾期天数
            overdue_days = 0
            if order.settlement_month and order.payment_status != 'paid':
                try:
                    from calendar import monthrange
                    year, month = map(int, order.settlement_month.split('-'))
                    last_day = monthrange(year, month)[1]
                    due_date = today.__class__(year, month, last_day)
                    overdue_days = max(0, (today - due_date).days)
                except (ValueError, TypeError):
                    pass

            PaymentReminder.objects.create(
                sales_order=order,
                customer=order.customer,
                reminder_type='manual',
                reminder_method=method,
                amount_due=order.unpaid_amount,
                overdue_days=overdue_days,
                content=content or f'您的订单{order.order_no}有{order.unpaid_amount}元未付款，请及时处理。',
                operator=request.user,
                tenant_id=order.tenant_id
            )
            created_count += 1

        return Response({
            'code': 200,
            'message': f'已创建{created_count}条催款记录'
        })