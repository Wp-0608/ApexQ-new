"""
WeMirr Platform Django - RBAC 权限测试
"""
import pytest
from django.urls import reverse
from rest_framework import status
from django.contrib.auth import get_user_model

from apps.rbac.models import Menu, Role, Department, UserRole, RoleMenu

User = get_user_model()


@pytest.mark.django_db
class TestMenuModel:
    """菜单模型测试"""
    
    def test_create_menu(self):
        """测试创建菜单"""
        menu = Menu.objects.create(
            name='系统管理',
            code='system',
            menu_type=0,
            path='/system',
            status=1
        )
        
        assert menu.name == '系统管理'
        assert menu.code == 'system'
        assert menu.is_directory is True
    
    def test_menu_hierarchy(self):
        """测试菜单层级"""
        parent = Menu.objects.create(
            name='系统管理',
            code='system',
            menu_type=0,
            status=1
        )
        
        child = Menu.objects.create(
            name='用户管理',
            code='system:user',
            menu_type=1,
            path='/system/user',
            parent=parent,
            status=1
        )
        
        assert child.parent == parent
        assert child in parent.children.all()
    
    def test_menu_str(self):
        """测试菜单字符串表示"""
        menu = Menu.objects.create(
            name='测试菜单',
            code='test',
            menu_type=1,
            status=1
        )
        assert str(menu) == '测试菜单'


@pytest.mark.django_db
class TestRoleModel:
    """角色模型测试"""
    
    def test_create_role(self, test_tenant):
        """测试创建角色"""
        role = Role.objects.create(
            name='管理员',
            code='admin',
            tenant_id=test_tenant.id,
            status=1
        )
        
        assert role.name == '管理员'
        assert role.code == 'admin'
    
    def test_role_unique_code_per_tenant(self, test_tenant):
        """测试同一租户下角色编码唯一"""
        Role.objects.create(
            name='管理员',
            code='admin',
            tenant_id=test_tenant.id,
            status=1
        )
        
        with pytest.raises(Exception):  # 应该抛出唯一约束错误
            Role.objects.create(
                name='管理员2',
                code='admin',  # 相同编码
                tenant_id=test_tenant.id,
                status=1
            )


@pytest.mark.django_db
class TestDepartmentModel:
    """部门模型测试"""
    
    def test_create_department(self, test_tenant):
        """测试创建部门"""
        dept = Department.objects.create(
            name='技术部',
            code='tech',
            tenant_id=test_tenant.id,
            status=1
        )
        
        assert dept.name == '技术部'
        assert dept.code == 'tech'
    
    def test_department_hierarchy(self, test_tenant):
        """测试部门层级"""
        parent = Department.objects.create(
            name='技术中心',
            code='tech_center',
            tenant_id=test_tenant.id,
            status=1
        )
        
        child = Department.objects.create(
            name='前端组',
            code='frontend',
            parent=parent,
            tenant_id=test_tenant.id,
            status=1
        )
        
        assert child.parent == parent


@pytest.mark.django_db
class TestRBACAPI:
    """RBAC API 测试"""
    
    def test_list_menus(self, authenticated_client):
        """测试获取菜单列表"""
        # 创建测试菜单
        Menu.objects.create(name='菜单1', code='menu1', menu_type=1, status=1)
        Menu.objects.create(name='菜单2', code='menu2', menu_type=1, status=1)
        
        url = '/api/rbac/menus/'
        response = authenticated_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
    
    def test_get_menu_tree(self, authenticated_client):
        """测试获取菜单树"""
        parent = Menu.objects.create(
            name='父菜单',
            code='parent',
            menu_type=0,
            status=1
        )
        Menu.objects.create(
            name='子菜单',
            code='child',
            menu_type=1,
            parent=parent,
            status=1
        )
        
        url = '/api/rbac/menus/tree/'
        response = authenticated_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['data']) > 0
    
    def test_list_roles(self, authenticated_client, test_tenant):
        """测试获取角色列表"""
        Role.objects.create(
            name='角色1',
            code='role1',
            tenant_id=test_tenant.id,
            status=1
        )
        
        url = '/api/rbac/roles/'
        response = authenticated_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
    
    def test_create_role(self, authenticated_client, test_tenant):
        """测试创建角色"""
        url = '/api/rbac/roles/'
        data = {
            'name': '新角色',
            'code': 'new_role',
            'tenant_id': test_tenant.id,
            'status': 1
        }
        response = authenticated_client.post(url, data)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert Role.objects.filter(code='new_role').exists()
    
    def test_assign_menus_to_role(self, authenticated_client, test_role):
        """测试分配菜单给角色"""
        menu1 = Menu.objects.create(name='菜单1', code='m1', menu_type=1, status=1)
        menu2 = Menu.objects.create(name='菜单2', code='m2', menu_type=1, status=1)
        
        url = f'/api/rbac/roles/{test_role.id}/assign_menus/'
        data = {
            'menu_ids': [menu1.id, menu2.id]
        }
        response = authenticated_client.post(url, data)
        
        assert response.status_code == status.HTTP_200_OK
        assert RoleMenu.objects.filter(role=test_role).count() == 2
    
    def test_list_departments(self, authenticated_client, test_tenant):
        """测试获取部门列表"""
        Department.objects.create(
            name='部门1',
            code='dept1',
            tenant_id=test_tenant.id,
            status=1
        )
        
        url = '/api/rbac/depts/'
        response = authenticated_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
    
    def test_get_department_tree(self, authenticated_client, test_tenant):
        """测试获取部门树"""
        parent = Department.objects.create(
            name='父部门',
            code='parent_dept',
            tenant_id=test_tenant.id,
            status=1
        )
        Department.objects.create(
            name='子部门',
            code='child_dept',
            parent=parent,
            tenant_id=test_tenant.id,
            status=1
        )
        
        url = '/api/rbac/depts/tree/'
        response = authenticated_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK


@pytest.mark.django_db
class TestUserRoleAssignment:
    """用户角色分配测试"""
    
    def test_assign_roles_to_user(self, authenticated_client, test_user, test_role):
        """测试为用户分配角色"""
        url = '/api/rbac/user-roles/assign_roles/'
        data = {
            'user_id': test_user.id,
            'role_ids': [test_role.id]
        }
        response = authenticated_client.post(url, data)
        
        assert response.status_code == status.HTTP_200_OK
        assert UserRole.objects.filter(user=test_user, role=test_role).exists()
    
    def test_get_user_roles(self, authenticated_client, test_user, test_role):
        """测试获取用户角色"""
        UserRole.objects.create(user=test_user, role=test_role)
        
        url = f'/api/rbac/roles/{test_role.id}/users/'
        response = authenticated_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK