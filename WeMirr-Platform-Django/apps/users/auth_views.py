"""
WeMirr Platform Django - 认证视图
JWT 登录、注册、登出等
"""
import time
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import get_user_model, authenticate
from django.utils import timezone

from apps.core.exceptions import BusinessException
from apps.users.serializers import (
    LoginSerializer,
    UserSerializer,
    UserCreateSerializer,
)

User = get_user_model()


class LoginView(APIView):
    """
    登录视图
    """
    
    permission_classes = [AllowAny]
    
    def post(self, request):
        """用户登录"""
        serializer = LoginSerializer(
            data=request.data,
            context={'request': request}
        )
        serializer.is_valid(raise_exception=True)
        
        user = serializer.validated_data['user']  # type: ignore
        
        # 生成 Token
        refresh = RefreshToken.for_user(user)  # type: ignore
        
        # 更新登录信息
        ip = self._get_client_ip(request)
        user.update_login_info(ip)
        
        return Response({
            'code': status.HTTP_200_OK,
            'message': '登录成功',
            'data': {
                'accessToken': str(refresh.access_token),
                'refresh': str(refresh),
                'expires_in': int(refresh.access_token.lifetime.total_seconds()),  # type: ignore
                'user': UserSerializer(user).data,
            },
            'timestamp': int(time.time() * 1000)
        })
    
    def _get_client_ip(self, request) -> str:
        """获取客户端IP"""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            return x_forwarded_for.split(',')[0].strip()
        return request.META.get('REMOTE_ADDR', 'unknown')


class LogoutView(APIView):
    """
    登出视图
    """
    
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        """用户登出"""
        try:
            # 将 refresh token 加入黑名单
            refresh_token = request.data.get('refresh')
            if refresh_token:
                token = RefreshToken(refresh_token)
                token.blacklist()
        except Exception:
            pass
        
        return Response({
            'code': status.HTTP_200_OK,
            'message': '登出成功',
            'data': None,
            'timestamp': int(time.time() * 1000)
        })


class RegisterView(APIView):
    """
    注册视图
    """
    
    permission_classes = [AllowAny]
    
    def post(self, request):
        """用户注册"""
        serializer = UserCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        user = serializer.save()
        
        # 生成 Token
        refresh = RefreshToken.for_user(user)  # type: ignore
        
        return Response({
            'code': status.HTTP_200_OK,
            'message': '注册成功',
            'data': {
                'accessToken': str(refresh.access_token),
                'refresh': str(refresh),
                'expires_in': int(refresh.access_token.lifetime.total_seconds()),  # type: ignore
                'user': UserSerializer(user).data,
            },
            'timestamp': int(time.time() * 1000)
        }, status=status.HTTP_201_CREATED)


class CaptchaView(APIView):
    """
    验证码视图
    """
    
    permission_classes = [AllowAny]
    
    def get(self, request):
        """获取图形验证码"""
        # TODO: 实现图形验证码生成
        import uuid
        captcha_key = str(uuid.uuid4())
        
        return Response({
            'code': status.HTTP_200_OK,
            'message': 'success',
            'data': {
                'captcha_key': captcha_key,
                'captcha_image': 'data:image/png;base64,...',  # Base64 图片
            },
            'timestamp': int(time.time() * 1000)
        })


class SendSmsCodeView(APIView):
    """
    发送短信验证码视图
    """
    
    permission_classes = [AllowAny]
    
    def post(self, request):
        """发送短信验证码"""
        phone = request.data.get('phone')
        
        if not phone:
            raise BusinessException('请提供手机号')
        
        # TODO: 实现短信验证码发送
        # 1. 验证手机号格式
        # 2. 检查发送频率限制
        # 3. 生成验证码
        # 4. 发送短信
        # 5. 存储验证码到 Redis
        
        return Response({
            'code': status.HTTP_200_OK,
            'message': '验证码已发送',
            'data': None,
            'timestamp': int(time.time() * 1000)
        })


class ResetPasswordView(APIView):
    """
    重置密码视图
    """
    
    permission_classes = [AllowAny]
    
    def post(self, request):
        """重置密码"""
        phone = request.data.get('phone')
        code = request.data.get('code')
        new_password = request.data.get('new_password')
        
        if not all([phone, code, new_password]):
            raise BusinessException('请提供完整信息')
        
        # TODO: 验证短信验证码
        # TODO: 重置密码
        
        return Response({
            'code': status.HTTP_200_OK,
            'message': '密码重置成功',
            'data': None,
            'timestamp': int(time.time() * 1000)
        })