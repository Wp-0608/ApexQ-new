"""
WeMirr Platform Django - 请求上下文管理
用于存储和获取当前请求的租户、用户等信息
"""
import threading
from typing import Optional

# 线程本地存储
_request_context = threading.local()


class RequestContext:
    """
    请求上下文类
    存储当前请求的相关信息
    """
    
    def __init__(self):
        self._tenant_id: Optional[int] = None
        self._user_id: Optional[int] = None
        self._request_id: Optional[str] = None
    
    @property
    def tenant_id(self) -> Optional[int]:
        return self._tenant_id
    
    @tenant_id.setter
    def tenant_id(self, value: int):
        self._tenant_id = value
    
    @property
    def user_id(self) -> Optional[int]:
        return self._user_id
    
    @user_id.setter
    def user_id(self, value: int):
        self._user_id = value
    
    @property
    def request_id(self) -> Optional[str]:
        return self._request_id
    
    @request_id.setter
    def request_id(self, value: str):
        self._request_id = value


def get_request_context() -> RequestContext:
    """
    获取当前请求上下文
    """
    if not hasattr(_request_context, 'data'):
        _request_context.data = RequestContext()
    return _request_context.data


def clear_request_context():
    """
    清除当前请求上下文
    """
    if hasattr(_request_context, 'data'):
        del _request_context.data


def get_current_tenant_id() -> Optional[int]:
    """
    获取当前租户ID
    """
    return get_request_context().tenant_id


def set_current_tenant_id(tenant_id: int):
    """
    设置当前租户ID
    """
    get_request_context().tenant_id = tenant_id


def get_current_user_id() -> Optional[int]:
    """
    获取当前用户ID
    """
    return get_request_context().user_id


def set_current_user_id(user_id: int):
    """
    设置当前用户ID
    """
    get_request_context().user_id = user_id


def get_request_id() -> Optional[str]:
    """
    获取请求ID
    """
    return get_request_context().request_id


def set_request_id(request_id: str):
    """
    设置请求ID
    """
    get_request_context().request_id = request_id