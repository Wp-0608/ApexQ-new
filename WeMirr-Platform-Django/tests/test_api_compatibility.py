"""
WeMirr Platform Django - API 兼容性测试
验证 Django 后端 API 与原 Spring Cloud 系统的兼容性
"""
import pytest
from rest_framework import status
import time


@pytest.mark.django_db
class TestResponseFormat:
    """API 响应格式兼容性测试"""
    
    def test_success_response_format(self, authenticated_client):
        """测试成功响应格式"""
        url = '/api/users/me/'
        response = authenticated_client.get(url)
        
        # 验证响应结构
        assert 'code' in response.data
        assert 'message' in response.data
        assert 'data' in response.data
        assert 'timestamp' in response.data
        
        # 验证字段类型
        assert isinstance(response.data['code'], int)
        assert isinstance(response.data['message'], str)
        assert isinstance(response.data['data'], dict)
        assert isinstance(response.data['timestamp'], int)
    
    def test_error_response_format(self, api_client):
        """测试错误响应格式"""
        url = '/api/users/me/'
        response = api_client.get(url)
        
        # 未授权应该返回 401
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        
        # 验证错误响应结构
        assert 'code' in response.data
        assert 'message' in response.data
    
    def test_pagination_format(self, authenticated_client):
        """测试分页响应格式"""
        url = '/api/users/?pageNum=1&pageSize=10'
        response = authenticated_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        
        # 验证分页字段
        data = response.data['data']
        assert 'list' in data
        assert 'total' in data
        assert 'pageNum' in data
        assert 'pageSize' in data
        assert 'pages' in data


@pytest.mark.django_db
class TestPaginationParameters:
    """分页参数兼容性测试"""
    
    def test_default_pagination(self, authenticated_client):
        """测试默认分页参数"""
        url = '/api/users/'
        response = authenticated_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
    
    def test_custom_page_size(self, authenticated_client):
        """测试自定义分页大小"""
        url = '/api/users/?pageNum=1&pageSize=20'
        response = authenticated_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['data']['pageSize'] == 20
    
    def test_sort_parameters(self, authenticated_client):
        """测试排序参数"""
        url = '/api/users/?sortBy=created_at&sortOrder=desc'
        response = authenticated_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK


@pytest.mark.django_db
class TestAuthCompatibility:
    """认证兼容性测试"""
    
    def test_login_endpoint(self, api_client, test_user):
        """测试登录端点"""
        url = '/api/auth/login'
        response = api_client.post(url, {
            'username': 'testuser',
            'password': 'testpass123'
        })
        
        assert response.status_code == status.HTTP_200_OK
        
        # 验证返回 token
        data = response.data['data']
        assert 'accessToken' in data
        assert 'refresh' in data
        assert 'expires_in' in data
        assert 'user' in data
    
    def test_logout_endpoint(self, authenticated_client):
        """测试登出端点"""
        url = '/api/auth/logout'
        response = authenticated_client.post(url)
        
        assert response.status_code == status.HTTP_200_OK
    
    def test_token_refresh_endpoint(self, api_client, test_user):
        """测试 Token 刷新端点"""
        from rest_framework_simplejwt.tokens import RefreshToken
        
        refresh = RefreshToken.for_user(test_user)
        
        url = '/api/auth/refresh'
        response = api_client.post(url, {
            'refresh': str(refresh)
        })
        
        assert response.status_code == status.HTTP_200_OK
    
    def test_bearer_token_auth(self, api_client, test_user):
        """测试 Bearer Token 认证"""
        from rest_framework_simplejwt.tokens import RefreshToken
        
        refresh = RefreshToken.for_user(test_user)
        api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
        
        url = '/api/users/me/'
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK


@pytest.mark.django_db
class TestUserAPICompatibility:
    """用户 API 兼容性测试"""
    
    def test_get_current_user(self, authenticated_client, test_user):
        """测试获取当前用户"""
        url = '/api/users/me/'
        response = authenticated_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        
        data = response.data['data']
        assert data['username'] == test_user.username
        assert 'id' in data
        assert 'email' in data
        assert 'phone' in data
    
    def test_list_users(self, authenticated_client):
        """测试获取用户列表"""
        url = '/api/users/'
        response = authenticated_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        
        data = response.data['data']
        assert 'list' in data
        assert isinstance(data['list'], list)
    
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
    
    def test_update_user(self, authenticated_client, test_user):
        """测试更新用户"""
        url = f'/api/users/{test_user.id}/'
        data = {
            'nickname': '新昵称'
        }
        response = authenticated_client.patch(url, data)
        
        assert response.status_code == status.HTTP_200_OK
    
    def test_delete_user(self, authenticated_client):
        """测试删除用户"""
        from django.contrib.auth import get_user_model
        User = get_user_model()
        
        user = User.objects.create_user(
            username='delete_me',
            password='pass123',
            tenant_id=1
        )
        
        url = f'/api/users/{user.id}/'
        response = authenticated_client.delete(url)
        
        assert response.status_code == status.HTTP_204_NO_CONTENT


@pytest.mark.django_db
class TestRBACAPICompatibility:
    """RBAC API 兼容性测试"""
    
    def test_menu_tree_endpoint(self, authenticated_client):
        """测试菜单树端点"""
        url = '/api/rbac/menus/tree/'
        response = authenticated_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
    
    def test_role_list_endpoint(self, authenticated_client):
        """测试角色列表端点"""
        url = '/api/rbac/roles/'
        response = authenticated_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
    
    def test_dept_tree_endpoint(self, authenticated_client):
        """测试部门树端点"""
        url = '/api/rbac/depts/tree/'
        response = authenticated_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK


@pytest.mark.django_db
class TestSystemAPICompatibility:
    """系统管理 API 兼容性测试"""
    
    def test_dict_by_code_endpoint(self, api_client, test_dict_type):
        """测试字典查询端点"""
        from apps.system.models import DictData
        
        DictData.objects.create(
            dict_type=test_dict_type,
            label='选项1',
            value='1',
            tenant_id=test_dict_type.tenant_id,
            status=1
        )
        
        url = f'/api/system/dict-data/by_code/?code={test_dict_type.code}'
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK


@pytest.mark.django_db
class TestTimestampFormat:
    """时间戳格式测试"""
    
    def test_timestamp_is_milliseconds(self, authenticated_client):
        """测试时间戳为毫秒级"""
        url = '/api/users/me/'
        response = authenticated_client.get(url)
        
        timestamp = response.data['timestamp']
        
        # 毫秒级时间戳应该是 13 位数字
        assert isinstance(timestamp, int)
        assert len(str(timestamp)) == 13
        
        # 验证时间戳合理性（应该是当前时间附近）
        current_time = int(time.time() * 1000)
        assert abs(current_time - timestamp) < 5000  # 5秒内


@pytest.mark.django_db
class TestHTTPMethods:
    """HTTP 方法兼容性测试"""
    
    def test_get_method(self, authenticated_client):
        """测试 GET 方法"""
        url = '/api/users/'
        response = authenticated_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
    
    def test_post_method(self, authenticated_client):
        """测试 POST 方法"""
        url = '/api/users/'
        data = {
            'username': 'post_test',
            'password': 'pass123',
            'password_confirm': 'pass123'
        }
        response = authenticated_client.post(url, data)
        
        assert response.status_code in [status.HTTP_201_CREATED, status.HTTP_400_BAD_REQUEST]
    
    def test_put_method(self, authenticated_client, test_user):
        """测试 PUT 方法"""
        url = f'/api/users/{test_user.id}/'
        data = {
            'username': test_user.username,
            'nickname': 'PUT测试'
        }
        response = authenticated_client.put(url, data)
        
        assert response.status_code == status.HTTP_200_OK
    
    def test_patch_method(self, authenticated_client, test_user):
        """测试 PATCH 方法"""
        url = f'/api/users/{test_user.id}/'
        data = {'nickname': 'PATCH测试'}
        response = authenticated_client.patch(url, data)
        
        assert response.status_code == status.HTTP_200_OK
    
    def test_delete_method(self, authenticated_client):
        """测试 DELETE 方法"""
        from django.contrib.auth import get_user_model
        User = get_user_model()
        
        user = User.objects.create_user(
            username='delete_test',
            password='pass123',
            tenant_id=1
        )
        
        url = f'/api/users/{user.id}/'
        response = authenticated_client.delete(url)
        
        assert response.status_code == status.HTTP_204_NO_CONTENT