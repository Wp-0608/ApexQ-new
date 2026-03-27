"""
WeMirr Platform Django - 分页器
保持与原 Spring Cloud 系统的分页格式兼容
"""
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from collections import OrderedDict
import time


class StandardPagination(PageNumberPagination):
    """
    标准分页器
    兼容原 Spring Cloud 系统的分页参数
    
    请求参数:
    - pageNum: 页码（从1开始）
    - pageSize: 每页数量
    - sortBy: 排序字段
    - sortOrder: 排序方向 (asc/desc)
    
    响应格式:
    {
        "code": 200,
        "message": "success",
        "data": {
            "list": [...],
            "total": 100,
            "pageNum": 1,
            "pageSize": 10,
            "pages": 10
        },
        "timestamp": 1710662400000
    }
    """
    
    # 分页参数名
    page_query_param = 'pageNum'
    page_size_query_param = 'pageSize'
    
    # 默认每页数量
    page_size = 10
    
    # 最大每页数量
    max_page_size = 100
    
    # 排序参数
    ordering_query_param = 'sortBy'
    ordering_direction_param = 'sortOrder'
    
    def paginate_queryset(self, queryset, request, view=None):
        """
        重写分页方法，支持排序参数
        """
        # 处理排序
        ordering = self._get_ordering(request)
        if ordering:
            queryset = queryset.order_by(*ordering)
        
        return super().paginate_queryset(queryset, request, view)
    
    def _get_ordering(self, request):
        """
        获取排序参数
        """
        sort_by = request.query_params.get(self.ordering_query_param)
        sort_order = request.query_params.get(self.ordering_direction_param, 'desc')
        
        if not sort_by:
            return None
        
        # 处理排序方向
        if sort_order.lower() == 'desc':
            return [f'-{sort_by}']
        return [sort_by]
    
    def get_paginated_response(self, data):
        """
        返回分页响应
        """
        return Response({
            'list': data,
            'total': self.page.paginator.count,
            'pageNum': self.page.number,
            'pageSize': self.page.paginator.per_page,
            'pages': self.page.paginator.num_pages,
        })
    
    def get_paginated_response_schema(self, schema):
        """
        OpenAPI schema
        """
        return {
            'type': 'object',
            'properties': {
                'list': schema,
                'total': {
                    'type': 'integer',
                    'example': 100,
                },
                'pageNum': {
                    'type': 'integer',
                    'example': 1,
                },
                'pageSize': {
                    'type': 'integer',
                    'example': 10,
                },
                'pages': {
                    'type': 'integer',
                    'example': 10,
                },
            },
        }


class NoPagination(PageNumberPagination):
    """
    不分页
    用于不需要分页的接口
    """
    
    def paginate_queryset(self, queryset, request, view=None):
        return None


class CursorPagination(PageNumberPagination):
    """
    游标分页
    用于大数据量分页场景
    """
    
    cursor_query_param = 'cursor'
    cursor_query_description = 'The pagination cursor value.'
    page_size = 20
    ordering = '-created_at'