"""
WeMirr Platform Django - 用户 URL 配置
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView

from apps.users.views import UserViewSet, UserProfileViewSet, UserSocialViewSet
from apps.users.auth_views import LoginView, LogoutView, RegisterView

router = DefaultRouter()
router.register(r'', UserViewSet, basename='user')
router.register(r'profiles', UserProfileViewSet, basename='user-profile')
router.register(r'socials', UserSocialViewSet, basename='user-social')

urlpatterns = [
    path('', include(router.urls)),
]