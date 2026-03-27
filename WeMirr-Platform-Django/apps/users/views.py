"""
WeMirr Platform Django - 用户视图
"""
from rest_framework import viewsets, status, generics
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import get_user_model
from django.utils import timezone

from apps.core.views import BaseViewSet, TenantAwareViewSet
from apps.core.exceptions import BusinessException
from apps.users.models import UserProfile, UserSocial
from apps.users.serializers import (
    UserSerializer,
    UserCreateSerializer,
    UserUpdateSerializer,
    UserBriefSerializer,
    UserProfileSerializer,
    ChangePasswordSerializer,
    UserSocialSerializer,
    LoginSerializer,
    TokenSerializer,
)

User = get_user_model()


class UserViewSet(TenantAwareViewSet):
    """
    用户管理视图集
    """
    
    queryset = User.objects.all()
    serializer_class = UserSerializer
    filterset_fields = ['username', 'nickname', 'phone', 'email', 'is_active', 'dept_id']
    search_fields = ['username', 'nickname', 'real_name', 'phone', 'email']
    
    def get_serializer_class(self):  # type: ignore
        """根据动作选择序列化器"""
        if self.action == 'create':
            return UserCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return UserUpdateSerializer
        elif self.action == 'brief':
            return UserBriefSerializer
        return UserSerializer
    
    @action(detail=False, methods=['get'])
    def me(self, request):
        """获取当前用户信息"""
        serializer = self.get_serializer(request.user)
        return Response({
            'code': status.HTTP_200_OK,
            'message': 'success',
            'data': serializer.data
        })
    
    @action(detail=False, methods=['put'])
    def update_me(self, request):
        """更新当前用户信息"""
        serializer = UserUpdateSerializer(
            request.user,
            data=request.data,
            partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        
        return Response({
            'code': status.HTTP_200_OK,
            'message': '更新成功',
            'data': UserSerializer(request.user).data
        })
    
    @action(detail=False, methods=['post'])
    def change_password(self, request):
        """修改密码"""
        serializer = ChangePasswordSerializer(
            data=request.data,
            context={'request': request}
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        
        return Response({
            'code': status.HTTP_200_OK,
            'message': '密码修改成功',
            'data': None
        })
    
    @action(detail=True, methods=['post'])
    def reset_password(self, request, pk=None):
        """重置用户密码（管理员操作）"""
        user = self.get_object()
        new_password = request.data.get('new_password')
        
        if not new_password:
            raise BusinessException('请提供新密码')
        
        user.set_password(new_password)
        user.save()
        
        return Response({
            'code': status.HTTP_200_OK,
            'message': '密码重置成功',
            'data': None
        })
    
    @action(detail=False, methods=['get'])
    def brief(self, request):
        """获取用户简要信息列表"""
        queryset = self.filter_queryset(self.get_queryset())
        serializer = self.get_serializer(queryset, many=True)
        
        return Response({
            'code': status.HTTP_200_OK,
            'message': 'success',
            'data': serializer.data
        })
    
    @action(detail=True, methods=['get'])
    def profile(self, request, pk=None):
        """获取用户详情"""
        user = self.get_object()
        profile, _ = UserProfile.objects.get_or_create(user=user)
        
        return Response({
            'code': status.HTTP_200_OK,
            'message': 'success',
            'data': UserProfileSerializer(profile).data
        })
    
    @action(detail=True, methods=['put'])
    def update_profile(self, request, pk=None):
        """更新用户详情"""
        user = self.get_object()
        profile, _ = UserProfile.objects.get_or_create(user=user)
        
        serializer = UserProfileSerializer(
            profile,
            data=request.data,
            partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        
        return Response({
            'code': status.HTTP_200_OK,
            'message': '更新成功',
            'data': serializer.data
        })


class UserProfileViewSet(viewsets.ModelViewSet):
    """
    用户详情视图集
    """
    
    queryset = UserProfile.objects.all()
    serializer_class = UserProfileSerializer


class UserSocialViewSet(viewsets.ReadOnlyModelViewSet):
    """
    用户社交账号视图集
    """
    
    queryset = UserSocial.objects.all()
    serializer_class = UserSocialSerializer
    
    def get_queryset(self):
        """只返回当前用户的社交账号"""
        return super().get_queryset().filter(user=self.request.user)