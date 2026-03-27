"""
WeMirr Platform Django - 认证 URL 配置
"""
from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from apps.users.auth_views import (
    LoginView,
    LogoutView,
    RegisterView,
    CaptchaView,
    SendSmsCodeView,
    ResetPasswordView,
)

urlpatterns = [
    # 登录登出
    path('login', LoginView.as_view(), name='login'),
    path('logout', LogoutView.as_view(), name='logout'),
    
    # 注册
    path('register', RegisterView.as_view(), name='register'),
    
    # Token 刷新
    path('refresh', TokenRefreshView.as_view(), name='token_refresh'),
    
    # 验证码
    path('captcha', CaptchaView.as_view(), name='captcha'),
    path('sms-code', SendSmsCodeView.as_view(), name='send_sms_code'),
    
    # 密码重置
    path('reset-password', ResetPasswordView.as_view(), name='reset_password'),
]