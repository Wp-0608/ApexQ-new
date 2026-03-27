"""
WeMirr Platform Django - 异常处理
统一异常处理，保持与原系统兼容
"""
from rest_framework.views import exception_handler
from rest_framework.exceptions import (
    APIException,
    ValidationError,
    AuthenticationFailed,
    NotAuthenticated,
    PermissionDenied,
    NotFound,
    Throttled,
)
from rest_framework.response import Response
from rest_framework import status
import time
import logging

logger = logging.getLogger('apps')


class BusinessException(APIException):
    """
    业务异常
    用于业务逻辑中的错误处理
    """
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = '业务处理失败'
    default_code = 'business_error'
    
    def __init__(self, message=None, code=None, data=None):
        self.detail = {
            'code': code or self.default_code,
            'message': message or self.default_detail,
            'data': data,
        }


class TenantNotFoundError(APIException):
    """租户不存在异常"""
    status_code = status.HTTP_404_NOT_FOUND
    default_detail = '租户不存在'
    default_code = 'tenant_not_found'


class TenantDisabledError(APIException):
    """租户已禁用异常"""
    status_code = status.HTTP_403_FORBIDDEN
    default_detail = '租户已被禁用'
    default_code = 'tenant_disabled'


class PermissionDeniedError(APIException):
    """权限不足异常"""
    status_code = status.HTTP_403_FORBIDDEN
    default_detail = '权限不足'
    default_code = 'permission_denied'


class DataNotFoundError(APIException):
    """数据不存在异常"""
    status_code = status.HTTP_404_NOT_FOUND
    default_detail = '数据不存在'
    default_code = 'data_not_found'


class DuplicateError(APIException):
    """数据重复异常"""
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = '数据已存在'
    default_code = 'duplicate_error'


def custom_exception_handler(exc, context):
    """
    自定义异常处理器
    统一异常响应格式
    
    响应格式:
    {
        "code": 400,
        "message": "错误信息",
        "data": null,
        "timestamp": 1710662400000
    }
    """
    # 调用 DRF 默认异常处理器
    response = exception_handler(exc, context)
    
    # 记录异常日志
    logger.error(
        f"Exception: {type(exc).__name__} - {str(exc)}",
        exc_info=True,
        extra={
            'view': str(context.get('view', '')),
            'request': str(context.get('request', '')),
        }
    )
    
    if response is not None:
        # 处理自定义业务异常
        if isinstance(exc, BusinessException):
            response.data = {
                'code': response.status_code,
                'message': exc.detail.get('message', str(exc)),
                'data': exc.detail.get('data'),
                'timestamp': int(time.time() * 1000)
            }
            return response
        
        # 处理验证错误
        if isinstance(exc, ValidationError):
            message = '参数验证失败'
            if isinstance(exc.detail, dict):
                # 提取第一个错误信息
                for field, errors in exc.detail.items():
                    if isinstance(errors, list):
                        message = errors[0]
                    else:
                        message = str(errors)
                    break
            elif isinstance(exc.detail, list):
                message = exc.detail[0] if exc.detail else message
            
            response.data = {
                'code': status.HTTP_400_BAD_REQUEST,
                'message': message,
                'data': exc.detail,
                'timestamp': int(time.time() * 1000)
            }
            return response
        
        # 处理认证错误
        if isinstance(exc, (NotAuthenticated, AuthenticationFailed)):
            response.data = {
                'code': status.HTTP_401_UNAUTHORIZED,
                'message': '认证失败，请重新登录',
                'data': None,
                'timestamp': int(time.time() * 1000)
            }
            return response
        
        # 处理权限错误
        if isinstance(exc, PermissionDenied):
            response.data = {
                'code': status.HTTP_403_FORBIDDEN,
                'message': '权限不足，无法访问',
                'data': None,
                'timestamp': int(time.time() * 1000)
            }
            return response
        
        # 处理404错误
        if isinstance(exc, NotFound):
            response.data = {
                'code': status.HTTP_404_NOT_FOUND,
                'message': '请求的资源不存在',
                'data': None,
                'timestamp': int(time.time() * 1000)
            }
            return response
        
        # 处理限流错误
        if isinstance(exc, Throttled):
            response.data = {
                'code': status.HTTP_429_TOO_MANY_REQUESTS,
                'message': f'请求过于频繁，请 {exc.wait} 秒后重试',
                'data': None,
                'timestamp': int(time.time() * 1000)
            }
            return response
        
        # 处理其他 DRF 异常
        if isinstance(response.data, dict):
            message = response.data.get('detail', '请求处理失败')
        elif isinstance(response.data, list):
            message = response.data[0] if response.data else '请求处理失败'
        else:
            message = str(response.data)
        
        response.data = {
            'code': response.status_code,
            'message': message,
            'data': None,
            'timestamp': int(time.time() * 1000)
        }
    
    else:
        # 处理非 DRF 异常
        import traceback
        logger.error(f"Non-DRF Exception: {type(exc).__name__} - {str(exc)}")
        logger.error(traceback.format_exc())
        
        response = Response(
            {
                'code': status.HTTP_500_INTERNAL_SERVER_ERROR,
                'message': f'服务器内部错误: {str(exc)}',
                'data': None,
                'timestamp': int(time.time() * 1000)
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
    
    return response