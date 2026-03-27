"""
WeMirr Platform Django - 用户认证测试
"""
import pytest
from django.urls import reverse
from rest_framework import status
from django.contrib.auth import get_user_model

User = get_user_model()


@pytest.mark.django_db
class TestUserModel:
    """用户模型测试"""
    
    def test_create_user(self):
        """测试创建用户"""
        user = User.objects.create_user(
            username='testuser',
            password='testpass123',
            email='test@example.com'
        )
        
        assert user.username == 'testuser'
        assert user.email == 'test@example.com'
        assert user.check_password('testpass123')
        assert user.is_active is True
        assert user.is_staff is False
        assert user.is_superuser is False
    
    def test_create_superuser(self):
        """测试创建超级用户"""
        user = User.objects.create_superuser(
            username='admin',
            password='admin123',
            email='admin@example.com'
        )
        
        assert user.username == 'admin'
        assert user.is_staff is True
        assert user.is_superuser is True
    
    def test_user_str(self):
        """测试用户字符串表示"""
        user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
        assert str(user) == 'testuser'
    
    def test_display_name(self):
        """测试显示名称"""
        user = User.objects.create_user(
            username='testuser',
            password='testpass123',
            nickname='测试用户'
        )
        assert user.display_name == '测试用户'
        
        user_no_nickname = User.objects.create_user(
            username='testuser2',
            password='testpass123'
        )
        assert user_no_nickname.display_name == 'testuser2'


@pytest.mark.django_db
class TestAuthAPI:
    """认证 API 测试"""
    
    def test_login_success(self, api_client, test_user):
        """测试登录成功"""
        url = reverse('login')
        response = api_client.post(url, {
            'username': 'testuser',
            'password': 'testpass123'
        })
        
        assert response.status_code == status.HTTP_200_OK
        assert 'accessToken' in response.data['data']
        assert 'refresh' in response.data['data']
        assert 'user' in response.data['data']
    
    def test_login_wrong_password(self, api_client, test_user):
        """测试登录失败 - 密码错误"""
        url = reverse('login')
        response = api_client.post(url, {
            'username': 'testuser',
            'password': 'wrongpassword'
        })
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
    
    def test_login_user_not_found(self, api_client):
        """测试登录失败 - 用户不存在"""
        url = reverse('login')
        response = api_client.post(url, {
            'username': 'nonexistent',
            'password': 'password123'
        })
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
    
    def test_logout(self, authenticated_client):
        """测试登出"""
        url = reverse('logout')
        response = authenticated_client.post(url)
        
        assert response.status_code == status.HTTP_200_OK
    
    def test_get_current_user(self, authenticated_client, test_user):
        """测试获取当前用户信息"""
        url = '/api/users/me/'
        response = authenticated_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['data']['username'] == test_user.username
    
    def test_unauthorized_access(self, api_client):
        """测试未授权访问"""
        url = '/api/users/me/'
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestUserAPI:
    """用户 API 测试"""
    
    def test_list_users(self, authenticated_client, test_user):
        """测试获取用户列表"""
        url = '/api/users/'
        response = authenticated_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
    
    def test_create_user(self, authenticated_client):
        """测试创建用户"""
        url = '/api/users/'
        data = {
            'username': 'newuser',
            'password': 'newpass123',
            'password_confirm': 'newpass123',
            'email': 'newuser@example.com'
        }
        response = authenticated_client.post(url, data)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert User.objects.filter(username='newuser').exists()
    
    def test_create_user_password_mismatch(self, authenticated_client):
        """测试创建用户 - 密码不匹配"""
        url = '/api/users/'
        data = {
            'username': 'newuser',
            'password': 'newpass123',
            'password_confirm': 'different',
            'email': 'newuser@example.com'
        }
        response = authenticated_client.post(url, data)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
    
    def test_update_user(self, authenticated_client, test_user):
        """测试更新用户"""
        url = f'/api/users/{test_user.id}/'
        data = {
            'nickname': '新昵称'
        }
        response = authenticated_client.patch(url, data)
        
        assert response.status_code == status.HTTP_200_OK
        test_user.refresh_from_db()
        assert test_user.nickname == '新昵称'
    
    def test_delete_user(self, authenticated_client, test_user):
        """测试删除用户（逻辑删除）"""
        # 创建另一个用户用于删除
        user_to_delete = User.objects.create_user(
            username='delete_me',
            password='pass123',
            tenant_id=1
        )
        
        url = f'/api/users/{user_to_delete.id}/'
        response = authenticated_client.delete(url)
        
        assert response.status_code == status.HTTP_204_NO_CONTENT
        user_to_delete.refresh_from_db()
        assert user_to_delete.is_deleted is True