"""
产品管理模块 - 视图集
复用现有系统 TenantAwareViewSet 和 BulkOperationMixin
"""
import os
import time
import uuid
from datetime import datetime

from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Q, Count, Sum, F
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter

from apps.core.views.base import TenantAwareViewSet, BulkOperationMixin
from apps.core.exceptions import BusinessException
from .models import (
    ProductCategory,
    ProductUnit,
    Product,
    ProductSpecification,
    ProductPrice,
    Stock,
    ProductImage,
)
from .serializers import (
    ProductCategorySerializer,
    ProductCategoryTreeSerializer,
    ProductUnitSerializer,
    ProductListSerializer,
    ProductDetailSerializer,
    ProductBriefSerializer,
    ProductSpecificationSerializer,
    ProductPriceSerializer,
    StockSerializer,
    StockCreateSerializer,
    ProductImageSerializer,
)
from .filters import ProductFilter, StockFilter


def generate_product_name_from_image(image_name, category=None):
    """
    根据图片名称和分类生成产品名称
    """
    # 移除扩展名
    name = os.path.splitext(image_name)[0]

    # 移除常见前缀/后缀
    name = name.replace('_', ' ').replace('-', ' ')

    # 如果有分类，添加分类名称前缀
    if category and category.name:
        # 如果名称不以分类名称开头，添加分类名称
        if not name.startswith(category.name):
            name = f'{category.name} - {name}'

    return name[:200]  # 限制长度


class ProductCategoryViewSet(TenantAwareViewSet):
    """产品分类视图集"""

    queryset = ProductCategory.objects.select_related(
        'parent', 'created_by'
    ).all()
    serializer_class = ProductCategorySerializer
    filterset_fields = ['parent', 'code']
    search_fields = ['name', 'code']
    ordering = ['sort', '-id']

    @action(detail=False, methods=['get'])
    def tree(self, request):
        """获取分类树"""
        queryset = self.filter_queryset(self.get_queryset())
        # 获取顶级分类
        root_categories = queryset.filter(parent__isnull=True)

        def build_tree(categories):
            result = []
            for cat in categories:
                children = queryset.filter(parent=cat)
                data = {
                    'id': cat.id,
                    'name': cat.name,
                    'code': cat.code,
                    'parent_id': cat.parent_id,
                    'sort': cat.sort,
                    'children': build_tree(children) if children.exists() else []
                }
                result.append(data)
            return result

        tree_data = build_tree(root_categories)
        return Response(tree_data)


class ProductUnitViewSet(TenantAwareViewSet):
    """产品单位视图集"""

    queryset = ProductUnit.objects.all()
    serializer_class = ProductUnitSerializer
    pagination_class = None
    search_fields = ['name', 'code']
    ordering = ['-is_base', 'code']


class ProductViewSet(TenantAwareViewSet, BulkOperationMixin):
    """产品管理视图集"""

    queryset = Product.objects.select_related(
        'category', 'unit', 'supplier', 'created_by', 'updated_by'
    ).prefetch_related('specifications', 'product_images').all()

    serializer_class = ProductDetailSerializer
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = ProductFilter
    search_fields = [
        'product_name', 'product_short_name',
    ]
    ordering_fields = [
        'created_at', 'product_name',
        'sale_price', 'cost_price', 'stock_qty'
    ]
    ordering = ['-created_at']

    def get_serializer_class(self):  # type: ignore
        """根据动作选择序列化器"""
        if self.action in ['list', 'page']:
            return ProductListSerializer
        elif self.action in ['brief', 'select']:
            return ProductBriefSerializer
        return ProductDetailSerializer

    def create(self, request, *args, **kwargs):
        """创建产品（同时创建规格和图片）"""
        data = request.data.copy()
        specifications_data = data.pop('specifications', [])
        images_data = data.pop('images', [])

        # 获取分类
        category_id = data.get('category')
        category = None
        if category_id:
            try:
                category = ProductCategory.objects.get(id=category_id)
            except ProductCategory.DoesNotExist:
                pass

        # 自动生成产品名称（如果为空，根据第一张图片名称和分类生成）
        if not data.get('product_name') and images_data:
            first_image = images_data[0]
            image_name = first_image.get('originalFilename') or first_image.get('filename', '')
            if image_name:
                data['product_name'] = generate_product_name_from_image(image_name, category)

        # 如果仍然没有产品名称，使用默认名称
        if not data.get('product_name'):
            data['product_name'] = f'产品-{datetime.now().strftime("%Y%m%d%H%M%S")}'

        # 创建产品
        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)

        product = serializer.instance

        # 创建规格
        if specifications_data:
            for spec_data in specifications_data:
                ProductSpecification.objects.create(
                    product=product,
                    **spec_data
                )

        # 创建图片（默认第一张为主图）
        if images_data:
            for idx, img_data in enumerate(images_data):
                # 第一张图片默认为主图
                is_main = img_data.get('is_main', idx == 0)
                ProductImage.objects.create(
                    product=product,
                    image_url=img_data.get('url', ''),
                    is_main=is_main,
                    sort=idx,
                    description=img_data.get('originalFilename', '')
                )

            # 更新主图URL（使用第一张图片）
            main_img = images_data[0]
            product.main_image = main_img.get('url', '')
            product.save(update_fields=['main_image'])

        headers = self.get_success_headers(serializer.data)
        return Response({
            'code': status.HTTP_200_OK,
            'message': '创建成功',
            'data': serializer.data
        })

    def update(self, request, *args, **kwargs):
        """更新产品（同时更新规格和图片）"""
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        data = request.data.copy()
        specifications_data = data.pop('specifications', None)
        images_data = data.pop('images', None)

        # 更新产品
        serializer = self.get_serializer(instance, data=data, partial=partial)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)

        product = serializer.instance

        # 更新规格（支持增量更新和全量替换）
        if specifications_data is not None:
            # 收集所有传入的规格 ID
            incoming_spec_ids = [
                spec.get('id') for spec in specifications_data if spec.get('id')
            ]
            
            # 删除不在传入列表中的旧规格（如果没有传 ID，则删除所有）
            if incoming_spec_ids:
                product.specifications.exclude(id__in=incoming_spec_ids).delete()
            else:
                product.specifications.all().delete()
            
            # 创建或更新规格
            for spec_data in specifications_data:
                spec_id = spec_data.get('id')
                if spec_id:
                    # 更新现有规格
                    try:
                        spec = product.specifications.get(id=spec_id)
                        for key, value in spec_data.items():
                            # 跳过 id 和空值的 spec_code/spec_name（保持原有值）
                            if key == 'id':
                                continue
                            if key in ['spec_code', 'spec_name'] and (value is None or value == ''):
                                continue
                            setattr(spec, key, value)
                        spec.save()
                    except ProductSpecification.DoesNotExist:
                        # 如果规格不存在或不属于该产品，跳过
                        continue
                else:
                    # 创建新规格
                    ProductSpecification.objects.create(
                        product=product,
                        **spec_data
                    )

        # 更新图片（删除旧的，创建新的）
        if images_data is not None:
            product.product_images.all().delete()
            for idx, img_data in enumerate(images_data):
                ProductImage.objects.create(
                    product=product,
                    image_url=img_data.get('url', ''),
                    is_main=img_data.get('is_main', idx == 0),
                    sort=idx
                )

            # 更新主图URL
            main_img = next((img for img in images_data if img.get('is_main')), images_data[0] if images_data else None)
            if main_img:
                product.main_image = main_img.get('url', '')
                product.save(update_fields=['main_image'])

        return Response({
            'code': status.HTTP_200_OK,
            'message': '更新成功',
            'data': serializer.data
        })

    @action(detail=False, methods=['post'])
    def page(self, request):
        """分页查询（POST 方式）"""
        queryset = self.get_queryset()

        # 手动处理 POST body 中的过滤参数
        data = request.data

        # 产品名称模糊搜索
        product_name = data.get('product_name')
        if product_name:
            queryset = queryset.filter(product_name__icontains=product_name)

        # 状态过滤
        status_filter = data.get('status')
        if status_filter:
            queryset = queryset.filter(status=status_filter)

        # 分类过滤
        category = data.get('category')
        if category:
            queryset = queryset.filter(category_id=category)

        # 条形码搜索
        barcode = data.get('barcode')
        if barcode:
            queryset = queryset.filter(barcode__icontains=barcode)

        # 关键词搜索
        keyword = data.get('keyword')
        if keyword:
            queryset = queryset.filter(
                Q(product_name__icontains=keyword) |
                Q(product_short_name__icontains=keyword)
            )

        # 价格范围
        sale_price_min = data.get('sale_price_min')
        if sale_price_min is not None:
            queryset = queryset.filter(sale_price__gte=sale_price_min)
        sale_price_max = data.get('sale_price_max')
        if sale_price_max is not None:
            queryset = queryset.filter(sale_price__lte=sale_price_max)

        # 库存范围
        stock_qty_min = data.get('stock_qty_min')
        if stock_qty_min is not None:
            queryset = queryset.filter(stock_qty__gte=stock_qty_min)
        stock_qty_max = data.get('stock_qty_max')
        if stock_qty_max is not None:
            queryset = queryset.filter(stock_qty__lte=stock_qty_max)

        # 排序
        ordering = data.get('ordering', '-created_at')
        if ordering:
            queryset = queryset.order_by(ordering)

        page = data.get('page', data.get('current', 1))
        page_size = data.get('pageSize', data.get('size', 20))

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
        """获取产品统计数据"""
        queryset = self.filter_queryset(self.get_queryset())
        
        total_products = queryset.count()
        active_products = queryset.filter(status='active').count()
        inactive_products = queryset.filter(status='inactive').count()
        draft_products = queryset.filter(status='draft').count()
        
        low_stock_products = queryset.filter(
            stock_qty__lt=F('min_stock_qty'),
            min_stock_qty__gt=0
        ).count()
        
        out_of_stock_products = queryset.filter(stock_qty=0).count()
        
        total_categories = ProductCategory.objects.filter(
            tenant_id=request.user.tenant_id,
            is_deleted=False
        ).count()
        
        total_stock = queryset.aggregate(
            total=Sum('stock_qty')
        )['total'] or 0
        
        total_value = queryset.aggregate(
            total=Sum(F('stock_qty') * F('cost_price'))
        )['total'] or 0

        data = {
            'total_products': total_products,
            'active_products': active_products,
            'inactive_products': inactive_products,
            'draft_products': draft_products,
            'low_stock_products': low_stock_products,
            'out_of_stock_products': out_of_stock_products,
            'total_categories': total_categories,
            'total_stock': total_stock,
            'total_value': total_value,
            'by_status': list(queryset.values('status').annotate(
                count=Count('id')
            ).order_by('status')),
            'by_category': list(queryset.values('category__name').annotate(
                count=Count('id'),
                total_stock=Sum('stock_qty')
            ).order_by('category')[:10]),
        }

        return Response(data)

    @action(detail=False, methods=['get'])
    def select(self, request):
        """获取产品选择列表（用于下拉框）"""
        queryset = self.filter_queryset(self.get_queryset())
        queryset = queryset.filter(status='active')[:100]

        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def popular_specs(self, request):
        """获取常用规格列表（重复量最大的前10条）"""
        # 按规格名称分组统计，获取最常用的规格
        popular_specs = ProductSpecification.objects.filter(
            is_deleted=False
        ).values(
            'spec_name', 'width', 'length', 'thickness'
        ).annotate(
            count=Count('id')
        ).order_by('-count')[:10]

        # 格式化返回数据
        result = []
        for spec in popular_specs:
            if spec['spec_name']:  # 只返回有名称的规格
                result.append({
                    'spec_name': spec['spec_name'],
                    'width': spec['width'],
                    'length': spec['length'],
                    'thickness': spec['thickness'],
                    'count': spec['count'],
                })

        return Response({
            'code': status.HTTP_200_OK,
            'message': '获取成功',
            'data': result
        })

    @action(detail=True, methods=['get', 'post'])
    def specifications(self, request, pk=None):
        """产品规格管理"""
        product = self.get_object()

        if request.method == 'GET':
            specs = product.specifications.all()
            serializer = ProductSpecificationSerializer(specs, many=True)
            return Response({
                'code': status.HTTP_200_OK,
                'message': 'success',
                'data': serializer.data,
                'timestamp': int(time.time() * 1000)
            })

        elif request.method == 'POST':
            serializer = ProductSpecificationSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            serializer.save(product=product)
            return Response({
                'code': status.HTTP_200_OK,
                'message': 'created',
                'data': serializer.data,
                'timestamp': int(time.time() * 1000)
            }, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['get', 'post'])
    def images(self, request, pk=None):
        """产品图片管理"""
        product = self.get_object()

        if request.method == 'GET':
            images = product.product_images.all()
            serializer = ProductImageSerializer(images, many=True)
            return Response({
                'code': status.HTTP_200_OK,
                'message': 'success',
                'data': serializer.data,
                'timestamp': int(time.time() * 1000)
            })

        elif request.method == 'POST':
            serializer = ProductImageSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            serializer.save(product=product)
            return Response({
                'code': status.HTTP_200_OK,
                'message': 'created',
                'data': serializer.data,
                'timestamp': int(time.time() * 1000)
            }, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def update_stock(self, request, pk=None):
        """更新库存"""
        product = self.get_object()
        quantity = request.data.get('quantity', 0)
        stock_type = request.data.get('stock_type', 'in')

        before_qty = product.stock_qty

        if stock_type == 'in':
            product.stock_qty += quantity
        elif stock_type == 'out':
            if product.stock_qty < quantity:
                raise BusinessException('库存不足')
            product.stock_qty -= quantity
        elif stock_type == 'adjust':
            product.stock_qty = quantity

        product.save(update_fields=['stock_qty', 'updated_at'])

        # 创建库存记录
        Stock.objects.create(
            product=product,
            stock_type=stock_type,
            quantity=abs(quantity),
            before_qty=before_qty,
            after_qty=product.stock_qty,
            operator=request.user,
            remarks=request.data.get('remarks', '')
        )

        return Response({
            'code': status.HTTP_200_OK,
            'message': '库存更新成功',
            'data': {
                'stock_qty': product.stock_qty
            }
        })

    @action(detail=False, methods=['post'])
    def merge_preview(self, request):
        """合并预览"""
        from .services import ProductMergeService

        target_product_id = request.data.get('target_product_id')
        source_product_ids = request.data.get('source_product_ids', [])

        if not target_product_id:
            return Response({
                'code': 400,
                'message': '请指定目标产品',
                'data': None,
            }, status=400)

        if not source_product_ids:
            return Response({
                'code': 400,
                'message': '请选择要合并的产品',
                'data': None,
            }, status=400)

        try:
            preview = ProductMergeService.get_merge_preview(
                target_product_id=target_product_id,
                source_product_ids=source_product_ids
            )
            return Response({
                'code': 200,
                'message': '获取预览成功',
                'data': preview,
            })
        except ValueError as e:
            return Response({
                'code': 400,
                'message': str(e),
                'data': None,
            }, status=400)
        except Exception as e:
            return Response({
                'code': 500,
                'message': f'获取预览失败: {str(e)}',
                'data': None,
            }, status=500)

    @action(detail=False, methods=['post'])
    def merge(self, request):
        """合并产品"""
        from .services import ProductMergeService

        target_product_id = request.data.get('target_product_id')
        source_product_ids = request.data.get('source_product_ids', [])
        remarks = request.data.get('remarks', '')

        if not target_product_id:
            return Response({
                'code': 400,
                'message': '请指定目标产品',
                'data': None,
            }, status=400)

        if not source_product_ids:
            return Response({
                'code': 400,
                'message': '请选择要合并的产品',
                'data': None,
            }, status=400)

        try:
            result = ProductMergeService.merge_products(
                target_product_id=target_product_id,
                source_product_ids=source_product_ids,
                user=request.user,
                remarks=remarks
            )
            return Response({
                'code': 200,
                'message': f'成功合并 {len(result["merged_products"])} 个产品',
                'data': result,
            })
        except ValueError as e:
            return Response({
                'code': 400,
                'message': str(e),
                'data': None,
            }, status=400)
        except Exception as e:
            return Response({
                'code': 500,
                'message': f'合并失败: {str(e)}',
                'data': None,
            }, status=500)

    @action(detail=False, methods=['get'])
    def merge_history(self, request):
        """获取合并历史"""
        from .services import ProductMergeService

        product_id = request.query_params.get('product_id')
        limit = int(request.query_params.get('limit', 20))

        try:
            history = ProductMergeService.get_merge_history(
                product_id=product_id,
                limit=limit
            )
            return Response({
                'code': 200,
                'message': '获取成功',
                'data': history,
            })
        except Exception as e:
            return Response({
                'code': 500,
                'message': f'获取合并历史失败: {str(e)}',
                'data': None,
            }, status=500)

    @action(detail=False, methods=['post'])
    def ai_search(self, request):
        """AI图片搜索产品"""
        import tempfile
        import logging
        import sys
        from apps.ai.image_features import get_extractor
        from apps.ai.similarity_matcher import get_matcher
        from apps.system.models import OssFile
        from .models import ProductImage

        logger = logging.getLogger(__name__)
        
        # 直接输出到文件
        def debug_print(msg):
            with open('debug_ai_search.txt', 'a', encoding='utf-8') as f:
                f.write(f"[DEBUG] {msg}\n")
            print(f"[DEBUG] {msg}", file=sys.stderr)

        image_file = request.FILES.get('image')
        if not image_file:
            return Response({
                'code': 400,
                'message': '请上传图片文件',
                'data': None,
            }, status=400)

        min_similarity = float(request.data.get('min_similarity', 0.3))
        max_results = int(request.data.get('max_results', 12))

        debug_print(f'AI搜索开始: min_similarity={min_similarity}, max_results={max_results}')

        with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(image_file.name)[1]) as temp_file:
            for chunk in image_file.chunks():
                temp_file.write(chunk)
            temp_path = temp_file.name

        try:
            extractor = get_extractor()
            if not extractor.is_available():
                return Response({
                    'code': 503,
                    'message': 'AI 模型不可用，请检查 CLIP 模型是否正确安装',
                    'data': None,
                }, status=503)

            query_features = extractor.extract_all_features(temp_path)
            debug_print(f'查询图片特征提取完成: {query_features is not None}')

            if not query_features or not query_features.get('feature_vector'):
                return Response({
                    'code': 400,
                    'message': '无法提取图片特征',
                    'data': None,
                }, status=400)

            # 优化：先获取所有产品图片，再匹配OssFile
            product_images = ProductImage.objects.select_related('product').all()
            debug_print(f'产品图片数量: {product_images.count()}')

            # 构建产品图片到OssFile的映射
            product_image_map = {}
            debug_print('ProductImage列表:')
            for product_image in product_images:
                image_url = product_image.image_url
                # 从URL中提取文件名
                filename = image_url.split('/')[-1]
                # 处理可能的URL参数
                if '?' in filename:
                    filename = filename.split('?')[0]
                product_image_map[filename] = product_image
                debug_print(f'  - URL: {image_url}')
                debug_print(f'  - 提取的文件名: {filename}')

            # 构建需要查询的OssFile文件名列表
            filenames = list(product_image_map.keys())
            debug_print(f'需要查询的文件名数量: {len(filenames)}')
            debug_print(f'需要查询的文件名: {filenames}')

            # 只查询与产品相关的OssFile
            queryset = OssFile.objects.filter(
                feature_vector__isnull=False,
                is_deleted=False,
                category='IMAGE'
            )

            debug_print(f'查询到的OssFile数量: {queryset.count()}')

            # 更精确的过滤
            oss_files = []
            debug_print(f'ProductImage文件名: {list(product_image_map.keys())}')
            
            # 打印所有OssFile的路径
            debug_print('所有OssFile:')
            for oss_file in queryset:
                debug_print(f'  - ID: {oss_file.id}')  # type: ignore
                debug_print(f'  - Path: {oss_file.path}')
                oss_filename = oss_file.path.split('/')[-1]
                # 处理可能的URL参数
                if '?' in oss_filename:
                    oss_filename = oss_filename.split('?')[0]
                debug_print(f'  提取的文件名: {oss_filename}')
                debug_print(f'  是否在product_image_map中: {oss_filename in product_image_map}')
                if oss_filename in product_image_map:
                    debug_print(f'  匹配成功: {oss_filename}')
                    oss_files.append((oss_file, product_image_map[oss_filename]))
                else:
                    debug_print(f'  匹配失败: {oss_filename}')

            total_images = len(oss_files)
            debug_print(f'与产品相关的图片数量: {total_images}')
            
            # 添加调试信息到响应
            debug_info = {
                'total_images': total_images,
                'matched_images': len(oss_files),
                'products_found': 0
            }

            matcher = get_matcher()
            scored_products = []

            for oss_file, product_image in oss_files:
                try:
                    file_features = {
                        'id': oss_file.id,
                        'feature_vector': oss_file.feature_vector,
                        'dominant_colors': oss_file.dominant_colors,
                        'shape_features': oss_file.shape_features,
                        'texture_features': oss_file.texture_features
                    }

                    weights = {
                        'clip': 0.5,
                        'color': 0.2,
                        'shape': 0.15,
                        'texture': 0.15
                    }

                    similarity_result = matcher.overall_similarity(
                        query_features,
                        file_features,
                        weights=weights
                    )

                    similarity = similarity_result['overall']
                    if similarity >= min_similarity:
                        product = product_image.product
                        scored_products.append({
                            'product_id': product.id,
                            'product_name': product.product_name,
                            'status': product.status,
                            'stock_qty': product.stock_qty,
                            'main_image_url': product_image.image_url,
                            'matched_image_url': oss_file.path,
                            'similarity': similarity,
                        })
                except Exception as e:
                    debug_print(f'计算相似度失败 oss_file={oss_file.id}: {e}')  # type: ignore
                    continue

            debug_print(f'找到 {len(scored_products)} 个相似产品 (阈值={min_similarity})')

            # 按相似度排序并去重
            scored_products.sort(key=lambda x: x['similarity'], reverse=True)

            # 去重，保留相似度最高的产品
            seen_products = set()
            product_results = []
            for item in scored_products:
                if item['product_id'] not in seen_products:
                    seen_products.add(item['product_id'])
                    product_results.append(item)
                    debug_print(f'匹配产品: {item["product_name"]} (similarity={item["similarity"]:.3f})')
                    if len(product_results) >= max_results:
                        break

            debug_print(f'AI搜索完成: 返回 {len(product_results)} 个产品')

            return Response({
                'code': 200,
                'message': f'找到 {len(product_results)} 个相似产品',
                'data': product_results,
                'debug': {
                    'total_images': total_images,
                    'matched_images': len(scored_products),
                    'products_found': len(product_results),
                }
            })

        except Exception as e:
            debug_print(f'AI搜索产品失败: {e}')
            return Response({
                'code': 500,
                'message': f'搜索失败: {str(e)}',
                'data': None,
            }, status=500)
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)


class ProductSpecificationViewSet(TenantAwareViewSet):
    """产品规格视图集"""

    queryset = ProductSpecification.objects.select_related(
        'product', 'created_by'
    ).all()
    serializer_class = ProductSpecificationSerializer
    filterset_fields = ['product', 'status']
    search_fields = ['spec_code', 'spec_name', 'barcode']
    ordering = ['product', 'spec_code']


class ProductPriceViewSet(TenantAwareViewSet):
    """产品价格视图集"""

    queryset = ProductPrice.objects.select_related(
        'product', 'specification', 'created_by'
    ).all()
    serializer_class = ProductPriceSerializer
    filterset_fields = ['product', 'specification', 'price_type']
    search_fields = ['product__product_name']
    ordering = ['-effective_date']


class StockViewSet(TenantAwareViewSet):
    """库存记录视图集"""

    queryset = Stock.objects.select_related(
        'product', 'specification', 'operator'
    ).all()
    serializer_class = StockSerializer
    filterset_class = StockFilter
    search_fields = ['product__product_name', 'batch_no']
    ordering = ['-created_at']

    def get_serializer_class(self):  # type: ignore
        if self.action == 'create':
            return StockCreateSerializer
        return StockSerializer

    def perform_create(self, serializer):
        """创建库存记录并更新产品库存"""
        stock = serializer.save(operator=self.request.user)

        # 更新产品库存
        product = stock.product
        before_qty = product.stock_qty

        if stock.stock_type == 'in':
            product.stock_qty += stock.quantity
        elif stock.stock_type == 'out':
            product.stock_qty -= stock.quantity
        elif stock.stock_type == 'adjust':
            product.stock_qty = stock.quantity

        product.save(update_fields=['stock_qty', 'updated_at'])

        # 更新库存记录的前后数量
        stock.before_qty = before_qty
        stock.after_qty = product.stock_qty
        stock.save(update_fields=['before_qty', 'after_qty'])


class ProductImageViewSet(TenantAwareViewSet):
    """产品图片视图集"""

    queryset = ProductImage.objects.select_related(
        'product', 'created_by'
    ).all()
    serializer_class = ProductImageSerializer
    filterset_fields = ['product', 'is_main']
    ordering = ['sort', '-id']

    @action(detail=True, methods=['post'])
    def set_main(self, request, pk=None):
        """设置为主图"""
        image = self.get_object()

        # 取消其他主图
        ProductImage.objects.filter(
            product=image.product,
            is_main=True
        ).update(is_main=False)

        # 设置当前为主图
        image.is_main = True
        image.save(update_fields=['is_main', 'updated_at'])

        # 更新产品主图
        image.product.main_image = image.image_url
        image.product.save(update_fields=['main_image', 'updated_at'])

        return Response({
            'code': status.HTTP_200_OK,
            'message': '设置成功'
        })