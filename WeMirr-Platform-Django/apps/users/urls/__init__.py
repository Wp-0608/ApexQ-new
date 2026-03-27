"""
WeMirr Platform Django - URLs Package
"""
from django.urls import path, include

urlpatterns = [
    path('users/', include('apps.users.urls.users')),
    path('auth/', include('apps.users.urls.auth')),
]