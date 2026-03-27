"""
WeMirr Platform Django - Pytest 配置
"""
import pytest
import os
import django

# 设置 Django 设置模块
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.testing')

# 初始化 Django
django.setup()


@pytest.fixture(scope='session')
def django_db_setup():
    """
    数据库设置
    """
    from django.conf import settings
    from django.db import connection
    
    # 创建测试数据库
    connection.cursor()


@pytest.fixture
def api_client():
    """
    API 客户端
    """
    from rest_framework.test import APIClient
    return APIClient()


@pytest.fixture
def authenticated_client(api_client, test_user):
    """
    已认证的 API 客户端
    """
    from rest_framework_simplejwt.tokens import RefreshToken
    
    refresh = RefreshToken.for_user(test_user)
    api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
    
    return api_client


@pytest.fixture
def test_user(db):
    """
    测试用户
    """
    from django.contrib.auth import get_user_model
    User = get_user_model()
    
    user = User.objects.create_user(
        username='testuser',
        password='testpass123',
        email='test@example.com',
        phone='13800138000',
        tenant_id=1,
    )
    return user


@pytest.fixture
def test_admin_user(db):
    """
    测试管理员用户
    """
    from django.contrib.auth import get_user_model
    User = get_user_model()
    
    user = User.objects.create_user(
        username='admin',
        password='admin123',
        email='admin@example.com',
        is_staff=True,
        is_superuser=True,
        tenant_id=1,
    )
    return user


@pytest.fixture
def test_tenant(db):
    """
    测试租户
    """
    from apps.tenants.models import Tenant, Domain
    
    tenant = Tenant.objects.create(
        name='测试租户',
        code='test_tenant',
        status=1,
    )
    
    Domain.objects.create(
        domain='test.localhost',
        tenant=tenant,
        is_primary=True,
    )
    
    return tenant


@pytest.fixture
def test_role(db, test_tenant):
    """
    测试角色
    """
    from apps.rbac.models import Role
    
    role = Role.objects.create(
        name='测试角色',
        code='test_role',
        tenant_id=test_tenant.id,
        status=1,
    )
    return role


@pytest.fixture
def test_menu(db):
    """
    测试菜单
    """
    from apps.rbac.models import Menu
    
    menu = Menu.objects.create(
        name='测试菜单',
        code='test_menu',
        menu_type=1,
        path='/test',
        status=1,
    )
    return menu


@pytest.fixture
def test_dept(db, test_tenant):
    """
    测试部门
    """
    from apps.rbac.models import Department
    
    dept = Department.objects.create(
        name='测试部门',
        code='test_dept',
        tenant_id=test_tenant.id,
        status=1,
    )
    return dept


@pytest.fixture
def test_dict_type(db, test_tenant):
    """
    测试字典类型
    """
    from apps.system.models import DictType
    
    dict_type = DictType.objects.create(
        name='测试字典',
        code='test_dict',
        tenant_id=test_tenant.id,
        status=1,
    )
    return dict_type


@pytest.fixture
def test_ai_model(db, test_tenant):
    """
    测试 AI 模型
    """
    from apps.ai.models import AIModel
    
    model = AIModel.objects.create(
        name='测试模型',
        code='test_model',
        model_type='llm',
        provider='openai',
        model_name='gpt-3.5-turbo',
        tenant_id=test_tenant.id,
        status=1,
    )
    return model