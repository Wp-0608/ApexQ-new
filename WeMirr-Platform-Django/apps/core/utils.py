"""
核心工具函数模块
"""
from typing import Optional
from django.conf import settings
from rest_framework.request import Request


def build_absolute_media_url(file_path: str, request: Optional[Request] = None) -> str:
    """
    构建完整的媒体文件URL
    
    Args:
        file_path: 文件相对路径，如 "user/avatars/xxx.png" 或 "/media/user/avatars/xxx.png"
        request: Django REST Framework 请求对象，用于动态获取域名
    
    Returns:
        完整的媒体文件URL，如 "http://localhost:8000/media/user/avatars/xxx.png"
    
    Examples:
        >>> build_absolute_media_url("user/avatars/xxx.png", request)
        "http://localhost:8000/media/user/avatars/xxx.png"
        
        >>> build_absolute_media_url("/media/user/avatars/xxx.png", request)
        "http://localhost:8000/media/user/avatars/xxx.png"
        
        >>> build_absolute_media_url("http://example.com/image.png", request)
        "http://example.com/image.png"
    """
    if not file_path:
        return ''
    
    # 如果已经是完整URL，直接返回
    if file_path.startswith('http://') or file_path.startswith('https://'):
        return file_path
    
    # 标准化路径：移除开头的 /media/ 如果存在
    if file_path.startswith(settings.MEDIA_URL):
        relative_path = file_path[len(settings.MEDIA_URL):]
    elif file_path.startswith('/'):
        relative_path = file_path.lstrip('/')
    else:
        relative_path = file_path
    
    # 构建完整URL
    media_path = f"{settings.MEDIA_URL}{relative_path}"
    
    # 如果有请求对象，动态构建完整URL
    if request is not None:
        return request.build_absolute_uri(media_path)
    
    # 没有请求对象时，尝试从 settings 获取
    # 这允许通过环境变量配置外部访问地址
    backend_url = getattr(settings, 'BACKEND_URL', None)
    if backend_url:
        return f"{backend_url.rstrip('/')}{media_path}"
    
    # 最后的兜底：返回相对路径
    return media_path


def build_file_url(file_field, request: Optional[Request] = None) -> str:
    """
    从 Django FileField/ImageField 构建完整URL
    
    Args:
        file_field: Django FileField 或 ImageField 实例
        request: Django REST Framework 请求对象
    
    Returns:
        完整的文件URL
    
    Examples:
        >>> build_file_url(user.avatar, request)
        "http://localhost:8000/media/user/avatars/xxx.png"
    """
    if not file_field or not file_field.name:
        return ''
    
    return build_absolute_media_url(file_field.name, request)


class FileURLMixin:
    """
    文件URL处理混入类
    可用于 Serializer 或 View 中，提供统一的文件URL处理方法
    """
    
    def _build_file_url(self, file_field, request: Optional[Request] = None) -> str:
        """
        构建文件完整URL
        
        Args:
            file_field: Django FileField 或 ImageField 实例
            request: 请求对象（可选，默认使用 self.request 或 self.context.get('request')）
        
        Returns:
            完整的文件URL
        """
        if request is None:
            # 尝试从不同位置获取 request
            request = getattr(self, 'request', None)
            if request is None and hasattr(self, 'context'):
                request = self.context.get('request')  # type: ignore
        
        return build_file_url(file_field, request)
    
    def _build_media_url(self, file_path: str, request: Optional[Request] = None) -> str:
        """
        构建媒体文件完整URL
        
        Args:
            file_path: 文件相对路径
            request: 请求对象（可选）
        
        Returns:
            完整的媒体文件URL
        """
        if request is None:
            request = getattr(self, 'request', None)
            if request is None and hasattr(self, 'context'):
                request = self.context.get('request')  # type: ignore
        
        return build_absolute_media_url(file_path, request)