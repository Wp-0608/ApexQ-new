"""
生产订单管理模块 - 视图集
"""
import time

from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Count, Sum, Q
from django.utils import timezone
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter

from apps.core.views.base import TenantAwareViewSet, BulkOperationMixin
from apps.core.exceptions import BusinessException
from .models import (
    ProductionOrder,
    ProductionOrderItem,
    ProductionProgressLog,
    QualityCheck,
    MaterialUsage,
    ProductionMaterial,
    ProductionItemMaterial,
)
from .serializers import (
    ProductionOrderListSerializer,
    ProductionOrderDetailSerializer,
    ProductionOrderBriefSerializer,
    ProductionOrderItemSerializer,
    ProductionProgressLogSerializer,
    QualityCheckSerializer,
    MaterialUsageSerializer,
    ProductionMaterialSerializer,
    ProductionMaterialBriefSerializer,
    ProductionItemMaterialSerializer,
)
from .filters import ProductionOrderFilter
from rest_framework.request import Request
from typing import Any

class ProductionOrderViewSet(TenantAwareViewSet, BulkOperationMixin):
    # 类型注解：告诉Pylance self.request的正确类型
    request: Request
    """生产订单管理视图集"""

    queryset = ProductionOrder.objects.select_related(
        'approved_by', 'created_by'
    ).prefetch_related(
        'items',
        'items__product'
    ).all()

    serializer_class = ProductionOrderDetailSerializer
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = ProductionOrderFilter
    search_fields = ['order_no', 'remarks']
    ordering_fields = ['created_at', 'order_date', 'status', 'priority']
    ordering = ['-order_date', '-id']
    
    def get_serializer_class(self):  # type: ignore
        """获取序列化器类"""
        if self.action == 'list':
            return ProductionOrderListSerializer
        elif self.action in ['brief', 'select']:
            return ProductionOrderBriefSerializer
        elif self.action == 'page':
            # page 接口需要返回明细数据，使用 ListSerializer
            return ProductionOrderListSerializer
        return ProductionOrderDetailSerializer

    def perform_create(self, serializer):
        """创建生产订单时处理明细"""
        # 类型断言：确保self.request.data是字典类型
        assert isinstance(self.request.data, dict)
        items_data = self.request.data.pop('items', [])

        # 自动生成订单号: PO + 日期 + 4位随机数
        import random
        today = timezone.now().strftime('%Y%m%d')
        random_num = str(random.randint(0, 9999)).zfill(4)
        order_no = f'PO{today}{random_num}'

        # 确保订单号唯一
        while ProductionOrder.objects.filter(order_no=order_no).exists():
            random_num = str(random.randint(0, 9999)).zfill(4)
            order_no = f'PO{today}{random_num}'

        order = serializer.save(order_no=order_no)
        
        # 创建订单明细
        for item_data in items_data:
            # 类型断言：确保item_data是字典类型
            assert isinstance(item_data, dict)
            ProductionOrderItem.objects.create(
                production_order=order,
                product_id=item_data.get('product_id'),
                product_code=item_data.get('product_code', ''),
                product_name=item_data.get('product_name', ''),
                specification=item_data.get('specification', ''),
                unit=item_data.get('unit', ''),
                planned_qty=item_data.get('planned_qty', 1),
            )

    def perform_update(self, serializer):
        """更新生产订单时处理明细"""
        # 类型断言：确保self.request.data是字典类型
        assert isinstance(self.request.data, dict)
        # 只有明确传递了 items 字段才处理明细
        if 'items' not in self.request.data:
            serializer.save()
            return

        items_data = self.request.data.get('items', [])
        order = serializer.save()

        # 如果 items 为 None 或不是列表，不处理明细
        if items_data is None or not isinstance(items_data, list):
            return

        # 获取现有明细的ID列表
        existing_ids = set(order.items.values_list('id', flat=True))
        updated_ids = set()

        # 更新或创建明细
        for item_data in items_data:
            # 类型断言：确保item_data是字典类型
            assert isinstance(item_data, dict)
            item_id = item_data.get('id')
            
            # 检查是否是有效的数据库 ID（正整数且存在于现有明细中）
            item_id_int = None
            try:
                item_id_int = int(item_id) if item_id else None
                is_valid_id = item_id_int and item_id_int > 0 and item_id_int in existing_ids
            except (ValueError, TypeError):
                is_valid_id = False
            
            if is_valid_id:
                # 更新现有明细 - 只更新 planned_qty，保留原有产品信息
                ProductionOrderItem.objects.filter(id=item_id_int).update(
                    planned_qty=item_data.get('planned_qty', 1),
                )
                updated_ids.add(item_id_int)
            else:
                # 创建新明细
                ProductionOrderItem.objects.create(
                    production_order=order,
                    product_id=item_data.get('product_id'),
                    product_code=item_data.get('product_code', ''),
                    product_name=item_data.get('product_name', ''),
                    specification=item_data.get('specification', ''),
                    unit=item_data.get('unit', ''),
                    planned_qty=item_data.get('planned_qty', 1),
                )

        # 删除不再存在的明细
        # 只有当有更新操作时才删除（避免误删）
        if updated_ids:
            order.items.exclude(id__in=updated_ids).delete()

    @action(detail=False, methods=['post'])
    def page(self, request):
        """分页查询（POST 方式）"""
        queryset = self.get_queryset()

        # 手动处理 POST body 中的过滤参数
        order_no = request.data.get('order_no')
        status = request.data.get('status')
        priority = request.data.get('priority')
        keyword = request.data.get('keyword')

        if order_no:
            queryset = queryset.filter(order_no__icontains=order_no)
        if status:
            queryset = queryset.filter(status=status)
        if priority:
            queryset = queryset.filter(priority=priority)
        if keyword:
            queryset = queryset.filter(
                Q(order_no__icontains=keyword) | Q(remarks__icontains=keyword)
            )

        # 应用排序
        queryset = self.filter_queryset(queryset)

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
    def statistics(self, _request):
        """获取生产统计数据"""
        queryset = self.filter_queryset(self.get_queryset())

        # 计算完成率和合格率
        items = ProductionOrderItem.objects.filter(
            production_order__in=queryset
        )
        total_planned = items.aggregate(total=Sum('planned_qty'))['total'] or 0
        total_completed = items.aggregate(total=Sum('completed_qty'))['total'] or 0
        total_qualified = items.aggregate(total=Sum('qualified_qty'))['total'] or 0

        completion_rate = (total_completed / total_planned * 100) if total_planned > 0 else 0
        qualification_rate = (total_qualified / total_completed * 100) if total_completed > 0 else 0

        data = {
            'total_count': queryset.count(),
            'by_status': list(queryset.values('status').annotate(
                count=Count('id')
            ).order_by('status')),
            'by_priority': list(queryset.values('priority').annotate(
                count=Count('id')
            ).order_by('priority')),
            'completion_rate': round(completion_rate, 2),
            'qualification_rate': round(qualification_rate, 2),
        }

        return Response(data)

    @action(detail=False, methods=['get'])
    def select(self, _request):
        """获取生产订单选择列表"""
        queryset = self.filter_queryset(self.get_queryset())
        queryset = queryset.exclude(status='cancelled')[:100]

        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['get', 'post'])
    def items(self, request, _pk=None):
        """订单明细管理"""
        order = self.get_object()

        if request.method == 'GET':
            items = order.items.all()
            serializer = ProductionOrderItemSerializer(items, many=True)
            return Response({
                'code': status.HTTP_200_OK,
                'message': 'success',
                'data': serializer.data,
                'timestamp': int(time.time() * 1000)
            })

        elif request.method == 'POST':
            serializer = ProductionOrderItemSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            serializer.save(production_order=order)
            return Response({
                'code': status.HTTP_200_OK,
                'message': 'created',
                'data': serializer.data,
                'timestamp': int(time.time() * 1000)
            }, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def approve(self, request, _pk=None):
        """审核通过"""
        order = self.get_object()

        if order.status != 'pending':
            raise BusinessException('只有待审核状态的订单可以审核')

        order.status = 'confirmed'
        order.approved_by = request.user
        order.approved_at = timezone.now()
        order.save(update_fields=['status', 'approved_by', 'approved_at', 'updated_at'])

        return Response({
            'code': status.HTTP_200_OK,
            'message': '审核通过'
        })

    @action(detail=True, methods=['post'])
    def start(self, request, _pk=None):
        """开始生产"""
        order = self.get_object()

        if order.status != 'confirmed':
            raise BusinessException('只有已确认状态的订单可以开始生产')

        order.status = 'in_progress'
        order.actual_start_date = timezone.now().date()
        order.save(update_fields=['status', 'actual_start_date', 'updated_at'])

        return Response({
            'code': status.HTTP_200_OK,
            'message': '生产已开始'
        })

    @action(detail=True, methods=['post'])
    def complete(self, request, _pk=None):
        """完成生产"""
        order = self.get_object()

        if order.status != 'in_progress':
            raise BusinessException('只有生产中状态的订单可以完成')

        order.status = 'completed'
        order.actual_end_date = timezone.now().date()
        order.save(update_fields=['status', 'actual_end_date', 'updated_at'])

        return Response({
            'code': status.HTTP_200_OK,
            'message': '生产已完成'
        })

    @action(detail=True, methods=['post'])
    def submit(self, request, _pk=None):
        """提交审核（草稿 → 待审核）"""
        order = self.get_object()

        if order.status != 'draft':
            raise BusinessException('只有草稿状态的订单可以提交审核')

        # 检查是否有明细
        if not order.items.exists():
            raise BusinessException('订单没有生产明细，请先添加明细')

        order.status = 'pending'
        order.save(update_fields=['status', 'updated_at'])

        return Response({
            'code': status.HTTP_200_OK,
            'message': '已提交审核'
        })

    @action(detail=True, methods=['post'])
    def reject(self, request, _pk=None):
        """驳回订单（待审核 → 草稿）"""
        order = self.get_object()

        if order.status != 'pending':
            raise BusinessException('只有待审核状态的订单可以驳回')

        reject_reason = request.data.get('reject_reason', '')

        order.status = 'draft'
        order.remarks = f"{order.remarks or ''}\n驳回原因: {reject_reason}".strip()
        order.save(update_fields=['status', 'remarks', 'updated_at'])

        return Response({
            'code': status.HTTP_200_OK,
            'message': '订单已驳回'
        })

    @action(detail=True, methods=['post'])
    def cancel_order(self, request, _pk=None):
        """取消订单"""
        order = self.get_object()

        if order.status not in ['confirmed', 'in_progress']:
            raise BusinessException('只有已确认或生产中状态的订单可以取消')

        cancel_reason = request.data.get('cancel_reason', '')

        order.status = 'cancelled'
        order.remarks = f"{order.remarks or ''}\n取消原因: {cancel_reason}".strip()
        order.save(update_fields=['status', 'remarks', 'updated_at'])

        # 同时取消所有明细
        order.items.update(status='cancelled')

        return Response({
            'code': status.HTTP_200_OK,
            'message': '订单已取消'
        })

    @action(detail=True, methods=['get', 'post'])
    def progress_logs(self, request, _pk=None):
        """进度日志管理"""
        order = self.get_object()

        if request.method == 'GET':
            logs = order.progress_logs.all()
            serializer = ProductionProgressLogSerializer(logs, many=True)
            return Response(serializer.data)

        elif request.method == 'POST':
            serializer = ProductionProgressLogSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            serializer.save(production_order=order, operator=request.user)
            return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['get', 'post'])
    def quality_checks(self, request, _pk=None):
        """质量检查管理"""
        order = self.get_object()

        if request.method == 'GET':
            checks = order.quality_checks.all()
            serializer = QualityCheckSerializer(checks, many=True)
            return Response(serializer.data)

        elif request.method == 'POST':
            serializer = QualityCheckSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            serializer.save(production_order=order, inspector=request.user)
            return Response(serializer.data, status=status.HTTP_201_CREATED)


class ProductionOrderItemViewSet(TenantAwareViewSet):
    # 类型注解：告诉Pylance self.request的正确类型
    request: Request
    """生产订单明细视图集"""

    queryset = ProductionOrderItem.objects.select_related(
        'production_order', 'product'
    ).all()
    serializer_class = ProductionOrderItemSerializer
    filterset_fields = ['production_order', 'product', 'status']
    search_fields = ['product_code', 'product_name']
    ordering = ['production_order', 'id']

    @action(detail=True, methods=['post'])
    def start_production(self, request, _pk=None):
        """
        开始生产（将明细状态改为生产中，并设置第一道工序为进行中）

        请求体: {}
        """
        production_item = self.get_object()

        if production_item.status != 'pending':
            return Response(
                {'code': 400, 'message': '只有待生产状态的明细可以开始生产'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # 更新明细状态为生产中
        production_item.status = 'in_progress'
        # 设置工序进度：排版为进行中
        production_item.process_progress_detail = {
            'typeset': 'process',
            'carve': 'wait',
            'polish': 'wait',
            'paint': 'wait',
            'quality': 'wait',
            'packaging': 'wait',
        }
        production_item.save(update_fields=['status', 'process_progress_detail', 'updated_at'])

        return Response({
            'code': 200,
            'message': '已开始生产',
            'data': {
                'status': production_item.status,
                'process_progress_detail': production_item.process_progress_detail,
            }
        })

    @action(detail=True, methods=['post'])
    def update_progress(self, request, _pk=None):
        """
        更新生产进度

        请求体:
        {
            "completed_qty": 50,
            "qualified_qty": 48,
            "defective_qty": 2
        }
        """
        from decimal import Decimal
        from apps.sales_management.services import ProductionOrderService

        production_item = self.get_object()

        completed_qty = Decimal(str(request.data.get('completed_qty', 0)))
        qualified_qty = Decimal(str(request.data.get('qualified_qty', 0)))
        defective_qty = Decimal(str(request.data.get('defective_qty', 0)))

        result = ProductionOrderService.update_production_progress(
            production_item=production_item,
            completed_qty=completed_qty,
            qualified_qty=qualified_qty,
            defective_qty=defective_qty,
            user=request.user,
        )

        if result['success']:
            return Response({
                'code': 200,
                'message': result['message'],
                'data': {
                    'status_changed': result['status_changed'],
                    'current_status': production_item.status,
                }
            })
        else:
            return Response(
                {'code': 400, 'message': result.get('message', '更新失败')},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=True, methods=['patch'])
    def update_process_progress(self, request, _pk=None):
        """
        更新工序进度

        请求体:
        {
            "process_progress": {
                "typeset": "finish",
                "carve": "process",
                "polish": "wait",
                "paint": "wait",
                "quality": "wait",
                "packaging": "wait"
            }
        }
        """
        production_item = self.get_object()
        process_progress = request.data.get('process_progress', {})

        if not isinstance(process_progress, dict):
            return Response(
                {'code': 400, 'message': '工序进度格式错误'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # 验证工序状态值
        valid_statuses = ['wait', 'process', 'finish', 'error']
        valid_steps = ['typeset', 'carve', 'polish', 'paint', 'quality', 'packaging']

        for step, status in process_progress.items():
            if step not in valid_steps:
                return Response(
                    {'code': 400, 'message': f'无效的工序: {step}'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            if status not in valid_statuses:
                return Response(
                    {'code': 400, 'message': f'无效的工序状态: {status}'},
                    status=status.HTTP_400_BAD_REQUEST
                )

        # 更新工序进度
        production_item.process_progress_detail = process_progress

        # 计算整体工序进度百分比
        finished_count = sum(1 for s in process_progress.values() if s == 'finish')
        process_count = sum(1 for s in process_progress.values() if s in ['finish', 'process'])
        total_steps = len(valid_steps)

        # 进度百分比 = (已完成数 + 进行中*0.5) / 总数 * 100
        progress_percent = int(((finished_count + process_count * 0.5) / total_steps) * 100)
        production_item.process_progress = min(progress_percent, 100)

        # 如果所有工序完成，自动更新明细状态为已完成
        status_changed = False
        if finished_count == total_steps:
            if production_item.status != 'completed':
                production_item.status = 'completed'
                production_item.completed_qty = production_item.planned_qty
                production_item.qualified_qty = production_item.planned_qty
                production_item.defective_qty = 0
                status_changed = True

        production_item.save(update_fields=[
            'process_progress_detail', 'process_progress', 'updated_at',
            'status', 'completed_qty', 'qualified_qty', 'defective_qty'
        ])

        return Response({
            'code': 200,
            'message': '工序进度更新成功',
            'data': {
                'process_progress': production_item.process_progress,
                'process_progress_detail': production_item.process_progress_detail,
                'status': production_item.status,
                'status_changed': status_changed,
            }
        })

    @action(detail=True, methods=['post'])
    def cancel(self, request, _pk=None):
        """
        取消生产订单明细（从生产端发起）

        请求体:
        {
            "cancel_reason": "取消原因"
        }
        """
        from apps.sales_management.services import ProductionOrderService

        production_item = self.get_object()
        cancel_reason = request.data.get('cancel_reason', '')

        if not cancel_reason:
            return Response(
                {'code': 400, 'message': '取消原因不能为空'},
                status=status.HTTP_400_BAD_REQUEST
            )

        result = ProductionOrderService.cancel_production_order_item(
            production_item=production_item,
            cancel_reason=cancel_reason,
            user=request.user,
        )

        if result['success']:
            return Response({
                'code': 200,
                'message': result['message'],
                'data': {
                    'sales_item_updated': result['sales_item_updated'],
                }
            })
        else:
            return Response(
                {'code': 400, 'message': result.get('message', '取消失败')},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=True, methods=['get'])
    def sales_info(self, _request, _pk=None):
        """
        获取生产订单明细关联的销售信息

        响应:
        {
            "code": 200,
            "data": {
                "has_sales_item": true,
                "sales_order_id": 123,
                "sales_order_no": "SO20240322001",
                "sales_item": {
                    "status": "production",
                    "quantity": 100,
                    "shipped_qty": 0
                }
            }
        }
        """
        from apps.sales_management.models import SalesOrderItem

        production_item = self.get_object()

        result = {
            'has_sales_item': False,
            'sales_order_id': None,
            'sales_order_no': None,
            'sales_item': None,
        }

        if production_item.sales_order_item_id:
            result['has_sales_item'] = True

            try:
                sales_item = SalesOrderItem.objects.get(id=production_item.sales_order_item_id)
                result['sales_item'] = {
                    'id': sales_item.id,
                    'status': sales_item.status,
                    'status_display': sales_item.get_status_display(),
                    'quantity': str(sales_item.quantity),
                    'shipped_qty': str(sales_item.shipped_qty),
                    'product_name': sales_item.product_name,
                }

                if sales_item.sales_order:
                    result['sales_order_id'] = sales_item.sales_order.id
                    result['sales_order_no'] = sales_item.sales_order.order_no
                    result['sales_order_status'] = sales_item.sales_order.status

            except SalesOrderItem.DoesNotExist:
                pass

        return Response({
            'code': 200,
            'data': result
        })

    @action(detail=False, methods=['get'])
    def product_materials(self, request):
        """
        获取产品使用过的资料（已有资料）
        用于快速选择该产品之前生产时使用过的文件
        """
        product_id = request.query_params.get('product_id')

        if not product_id:
            return Response({'code': 400, 'message': '缺少 product_id 参数'}, status=400)

        # 查询该产品所有生产明细使用过的资料
        materials = ProductionItemMaterial.objects.filter(
            production_item__product_id=product_id
        ).select_related('production_item').order_by('-created_at')

        # 按文件去重，保留最新的记录
        seen_files = set()
        result = []
        for mat in materials:
            oss_id = mat.parameters.get('oss_id') if mat.parameters else None
            file_key = oss_id or mat.file_url
            if file_key and file_key not in seen_files:
                seen_files.add(file_key)
                # 从文件URL提取后缀
                file_suffix = ''
                if mat.file_url:
                    import os
                    _, file_suffix = os.path.splitext(mat.file_url)
                result.append({
                    'oss_id': oss_id,
                    'name': mat.material_name,
                    'file_url': mat.file_url,
                    'file_suffix': file_suffix,
                    'material_type': mat.material_type,
                    'product_name': mat.production_item.product_name,
                    'usage_count': 1,
                    'last_used': mat.created_at,
                })

        return Response({
            'code': 200,
            'data': result[:20]  # 最多返回20条
        })

    @action(detail=False, methods=['get'])
    def all_materials(self, _request):
        """
        获取所有产品使用过的资料（历史模板）
        用于查看所有生产历史中使用过的文件
        """
        # 查询所有生产明细使用过的资料
        materials = ProductionItemMaterial.objects.all().select_related(
            'production_item'
        ).order_by('-created_at')[:100]  # 最近100条

        # 按文件去重并统计使用次数
        file_usage = {}
        for mat in materials:
            oss_id = mat.parameters.get('oss_id') if mat.parameters else None
            file_key = oss_id or mat.file_url
            if file_key:
                if file_key not in file_usage:
                    # 从文件URL提取后缀
                    file_suffix = ''
                    if mat.file_url:
                        import os
                        _, file_suffix = os.path.splitext(mat.file_url)
                    file_usage[file_key] = {
                        'oss_id': oss_id,
                        'name': mat.material_name,
                        'file_url': mat.file_url,
                        'file_suffix': file_suffix,
                        'material_type': mat.material_type,
                        'product_name': mat.production_item.product_name,
                        'usage_count': 0,
                        'last_used': mat.created_at,
                    }
                file_usage[file_key]['usage_count'] += 1

        # 按使用次数排序
        result = sorted(file_usage.values(), key=lambda x: x['usage_count'], reverse=True)

        return Response({
            'code': 200,
            'data': result[:50]  # 最多返回50条
        })

    @action(detail=True, methods=['post'])
    def confirm_and_start(self, request, _pk=None):
        """
        确认资料并开始生产

        请求体:
        {
            "materials": [
                {
                    "oss_id": "xxx",  // OssFile 的 id
                    "name": "设计文件",
                    "file_url": "/media/xxx.pdf",
                    "file_name": "xxx.pdf",
                    "production_remarks": "备注"
                }
            ]
        }
        """
        from apps.system.models import OssFile

        production_item = self.get_object()

        if production_item.status != 'pending':
            return Response(
                {'code': 400, 'message': '只有待生产状态的明细可以开始生产'},
                status=status.HTTP_400_BAD_REQUEST
            )

        materials_data = request.data.get('materials', [])

        # 创建资料关联
        for mat_data in materials_data:
            oss_id = mat_data.get('oss_id')

            # 尝试获取 OssFile 信息
            oss_file = None
            if oss_id:
                try:
                    oss_file = OssFile.objects.get(id=oss_id, is_deleted=False)
                except (OssFile.DoesNotExist, ValueError):
                    pass

            # 创建明细资料关联
            ProductionItemMaterial.objects.create(
                production_item=production_item,
                material_name=mat_data.get('name') or (oss_file.name if oss_file else ''),
                material_type=oss_file.category if oss_file else 'other',
                file_url=mat_data.get('file_url') or (oss_file.path if oss_file else ''),
                parameters={'oss_id': oss_id} if oss_id else {},
                production_remarks=mat_data.get('production_remarks'),
            )

        # 更新明细状态为生产中
        production_item.status = 'in_progress'
        production_item.process_progress_detail = {
            'typeset': 'process',
            'carve': 'wait',
            'polish': 'wait',
            'paint': 'wait',
            'quality': 'wait',
            'packaging': 'wait',
        }
        production_item.save(update_fields=['status', 'process_progress_detail', 'updated_at'])

        return Response({
            'code': 200,
            'message': '已开始生产',
            'data': {
                'status': production_item.status,
            }
        })


class ProductionProgressLogViewSet(TenantAwareViewSet):
    """生产进度日志视图集"""

    queryset = ProductionProgressLog.objects.select_related(
        'production_order', 'order_item', 'operator'
    ).all()
    serializer_class = ProductionProgressLogSerializer
    filterset_fields = ['production_order', 'order_item', 'process_name']
    ordering = ['-created_at']


class QualityCheckViewSet(TenantAwareViewSet):
    """质量检查视图集"""

    queryset = QualityCheck.objects.select_related(
        'production_order', 'order_item', 'inspector'
    ).all()
    serializer_class = QualityCheckSerializer
    filterset_fields = ['production_order', 'order_item', 'check_type', 'result']
    ordering = ['-check_date']


class MaterialUsageViewSet(TenantAwareViewSet):
    """物料使用视图集"""

    queryset = MaterialUsage.objects.select_related(
        'production_order', 'operator'
    ).all()
    serializer_class = MaterialUsageSerializer
    filterset_fields = ['production_order', 'material_code']
    search_fields = ['material_code', 'material_name']
    ordering = ['-usage_date']


class ProductionMaterialViewSet(TenantAwareViewSet):
    # 类型注解：告诉Pylance self.request的正确类型
    request: Request
    """生产资料视图集"""

    queryset = ProductionMaterial.objects.select_related('created_by').all()
    serializer_class = ProductionMaterialSerializer
    filterset_fields = ['material_type', 'product_id', 'is_template']
    search_fields = ['name', 'product_name', 'product_code']
    ordering = ['-created_at']

    def get_serializer_class(self):  # type: ignore
        """获取序列化器类"""
        if self.action == 'list':
            return ProductionMaterialBriefSerializer
        return ProductionMaterialSerializer

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    @action(detail=False, methods=['get'])
    def by_product(self, request):
        """获取指定产品的资料列表"""
        product_id = request.query_params.get('product_id')
        product_name = request.query_params.get('product_name')

        queryset = self.get_queryset()

        if product_id:
            queryset = queryset.filter(product_id=product_id)
        elif product_name:
            queryset = queryset.filter(product_name__icontains=product_name)

        # 同时获取模板资料
        templates = self.get_queryset().filter(is_template=True)
        queryset = queryset | templates

        queryset = queryset.distinct()

        serializer = ProductionMaterialBriefSerializer(queryset, many=True)
        return Response({
            'code': 200,
            'data': serializer.data
        })

    @action(detail=False, methods=['get'])
    def templates(self, _request):
        """获取所有模板资料"""
        queryset = self.get_queryset().filter(is_template=True)
        serializer = ProductionMaterialBriefSerializer(queryset, many=True)
        return Response({
            'code': 200,
            'data': serializer.data
        })


class ProductionItemMaterialViewSet(TenantAwareViewSet):
    """生产明细资料视图集"""

    queryset = ProductionItemMaterial.objects.select_related(
        'production_item', 'material'
    ).all()
    serializer_class = ProductionItemMaterialSerializer
    filterset_fields = ['production_item']