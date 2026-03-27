"""
WeMirr Platform Django - 中间件
"""
import time
import uuid
import json
from django.http import JsonResponse
from django.conf import settings
from django.utils.deprecation import MiddlewareMixin

from apps.core.context import (
    set_current_tenant_id,
    set_current_user_id,
    set_request_id,
    clear_request_context,
)


class ResponseFormattingMiddleware(MiddlewareMixin):
    """
    响应格式化中间件
    统一 API 响应格式，保持与原 Spring Cloud 系统兼容
    
    响应格式:
    {
        "code": 200,
        "message": "success",
        "data": {...},
        "timestamp": 1710662400000
    }
    """
    
    def process_response(self, request, response):
        """
        处理响应，统一格式
        """
        # 仅处理 API 请求
        if not request.path.startswith('/api/'):
            return response
        
        # 跳过已处理的响应
        if hasattr(response, '_formatted'):
            return response
        
        # 处理 DRF 响应
        if hasattr(response, 'data'):
            data = response.data
            
            # 如果已经是标准格式，直接返回
            if isinstance(data, dict) and 'code' in data:
                return response
            
            # 构建标准响应格式
            formatted_data = {
                'code': response.status_code,
                'message': self._get_message(response.status_code),
                'data': data,
                'timestamp': int(time.time() * 1000)
            }
            
            response.data = formatted_data
            response._formatted = True
            
            # 重新渲染响应
            from rest_framework.renderers import JSONRenderer
            response.content = JSONRenderer().render(formatted_data)
            
        return response
    
    def _get_message(self, status_code: int) -> str:
        """
        根据状态码获取消息
        """
        messages = {
            200: 'success',
            201: 'created',
            204: 'no content',
            400: 'bad request',
            401: 'unauthorized',
            403: 'forbidden',
            404: 'not found',
            500: 'internal server error',
        }
        return messages.get(status_code, 'unknown')


class TenantContextMiddleware(MiddlewareMixin):
    """
    租户上下文中间件
    从请求中提取租户信息并设置到上下文
    """
    
    def process_request(self, request):
        """
        处理请求，设置租户上下文
        """
        # 设置请求ID
        request_id = request.headers.get('X-Request-ID', str(uuid.uuid4()))
        set_request_id(request_id)
        
        # 设置用户ID
        if hasattr(request, 'user') and request.user.is_authenticated:
            set_current_user_id(request.user.id)
            
            # 从用户信息中获取租户ID
            if hasattr(request.user, 'tenant_id'):
                set_current_tenant_id(request.user.tenant_id)
        
        # 从请求头获取租户ID（用于跨租户请求）
        tenant_id_header = request.headers.get('X-Tenant-ID')
        if tenant_id_header:
            try:
                set_current_tenant_id(int(tenant_id_header))
            except (ValueError, TypeError):
                pass
        
        # 从域名获取租户（多租户场景）
        host = request.get_host().split(':')[0]
        if host and not host.startswith(('localhost', '127.0.0.1')):
            # TODO: 根据域名查询租户
            pass
    
    def process_response(self, request, response):
        """
        清理上下文
        """
        clear_request_context()
        return response


class RequestLoggingMiddleware(MiddlewareMixin):
    """
    请求日志中间件
    记录请求和响应信息
    """
    
    def process_request(self, request):
        """
        记录请求开始时间
        """
        request._start_time = time.time()
        
        # 记录请求信息
        if settings.DEBUG:
            import logging
            logger = logging.getLogger('apps')
            logger.info(
                f"Request: {request.method} {request.path} "
                f"User: {getattr(request.user, 'username', 'Anonymous')} "
                f"IP: {self._get_client_ip(request)}"
            )
    
    def process_response(self, request, response):
        """
        记录请求耗时
        """
        if hasattr(request, '_start_time'):
            duration = time.time() - request._start_time
            
            if settings.DEBUG:
                import logging
                logger = logging.getLogger('apps')
                logger.info(
                    f"Response: {request.method} {request.path} "
                    f"Status: {response.status_code} "
                    f"Duration: {duration:.3f}s"
                )
        
        return response
    
    def _get_client_ip(self, request) -> str:
        """
        获取客户端IP
        """
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            return x_forwarded_for.split(',')[0].strip()
        return request.META.get('REMOTE_ADDR', 'unknown')


class ExceptionHandlingMiddleware(MiddlewareMixin):
    """
    异常处理中间件
    统一处理未捕获的异常
    """
    
    def process_exception(self, request, exception):
        """
        处理异常
        """
        import logging
        logger = logging.getLogger('apps')
        
        logger.exception(f"Unhandled exception: {str(exception)}")
        
        # 仅处理 API 请求
        if not request.path.startswith('/api/'):
            return None
        
        # 返回标准错误响应
        return JsonResponse({
            'code': 500,
            'message': 'Internal Server Error',
            'data': None,
            'timestamp': int(time.time() * 1000)
        }, status=500)