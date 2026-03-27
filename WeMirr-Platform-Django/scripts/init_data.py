"""
WeMirr Platform Django - 初始化数据脚本
创建系统初始数据
"""
import os
import sys

# 添加项目根目录到 Python 路径
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

# 设置 Django 环境
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.development')

import django
django.setup()

from django.db import transaction
from django.contrib.auth import get_user_model
from apps.tenants.models import Tenant, TenantDomain
from apps.rbac.models import Menu, Role, Department, UserRole, RoleMenu
from apps.system.models import DictType, DictData, SystemConfig

User = get_user_model()


def create_default_tenant():
    """创建默认租户"""
    print("Creating default tenant...")
    
    tenant, created = Tenant.objects.get_or_create(
        code='default',
        defaults={
            'name': 'Default Tenant',
            'status': 1,
        }
    )
    
    if created:
        TenantDomain.objects.create(
            domain='localhost',
            tenant=tenant,
            is_primary=True
        )
        print(f"  Created tenant: {tenant.name}")
    else:
        print(f"  Tenant exists: {tenant.name}")
    
    return tenant


def create_super_admin():
    """创建超级管理员"""
    print("Creating super admin...")
    
    user, created = User.objects.get_or_create(
        username='admin',
        defaults={
            'nickname': 'Super Admin',
            'email': 'admin@wemirr.com',
            'is_staff': True,
            'is_superuser': True,
            'is_active': True,
        }
    )
    
    if created:
        user.set_password('admin123')
        user.save()
        print(f"  Created user: {user.username} (password: admin123)")
    else:
        print(f"  User exists: {user.username}")
    
    return user


def create_default_menus():
    """创建默认菜单"""
    print("Creating default menus...")

    menus_data = [
        # System Management
        {
            'name': 'System',
            'code': 'system',
            'menu_type': 0,
            'icon': 'setting',
            'sort': 1,
            'children': [
                {
                    'name': 'User Management',
                    'code': 'system:user',
                    'menu_type': 1,
                    'path': '/system/user',
                    'component': 'wemirr/system/user/index',
                    'icon': 'user',
                    'permission': 'system:user:list',
                    'sort': 1,
                },
                {
                    'name': 'Role Management',
                    'code': 'system:role',
                    'menu_type': 1,
                    'path': '/system/role',
                    'component': 'wemirr/system/auth/role/index',
                    'icon': 'peoples',
                    'permission': 'system:role:list',
                    'sort': 2,
                },
                {
                    'name': 'Menu Management',
                    'code': 'system:menu',
                    'menu_type': 1,
                    'path': '/system/menu',
                    'component': 'wemirr/platform/security/menu/index',
                    'icon': 'tree-table',
                    'permission': 'system:menu:list',
                    'sort': 3,
                },
                {
                    'name': 'Dept Management',
                    'code': 'system:dept',
                    'menu_type': 1,
                    'path': '/system/dept',
                    'component': 'wemirr/system/org/index',
                    'icon': 'tree',
                    'permission': 'system:dept:list',
                    'sort': 4,
                },
                {
                    'name': 'Dict Management',
                    'code': 'system:dict',
                    'menu_type': 1,
                    'path': '/system/dict',
                    'component': 'wemirr/platform/basic/dict/index',
                    'icon': 'dict',
                    'permission': 'system:dict:list',
                    'sort': 5,
                },
            ]
        },
        # Tenant Management
        {
            'name': 'Tenant',
            'code': 'tenant',
            'menu_type': 0,
            'icon': 'peoples',
            'sort': 2,
            'children': [
                {
                    'name': 'Tenant List',
                    'code': 'tenant:list',
                    'menu_type': 1,
                    'path': '/tenant/list',
                    'component': 'wemirr/platform/tenant/index',
                    'icon': 'list',
                    'permission': 'tenant:list',
                    'sort': 1,
                },
            ]
        },
        # AI Module
        {
            'name': 'AI Assistant',
            'code': 'ai',
            'menu_type': 0,
            'icon': 'robot',
            'sort': 3,
            'children': [
                {
                    'name': 'Model Management',
                    'code': 'ai:model',
                    'menu_type': 1,
                    'path': '/ai/model',
                    'component': 'wemirr/ai/model/config/index',
                    'icon': 'model',
                    'permission': 'ai:model:list',
                    'sort': 1,
                },
                {
                    'name': 'Chat History',
                    'code': 'ai:chat',
                    'menu_type': 1,
                    'path': '/ai/chat',
                    'component': 'wemirr/ai/chat/index',
                    'icon': 'chat',
                    'permission': 'ai:chat:list',
                    'sort': 2,
                },
            ]
        },
    ]
    
    count = 0
    for menu_data in menus_data:
        count += _create_menu_tree(menu_data)
    
    print(f"  Created menus: {count}")


def _create_menu_tree(data, parent=None):
    """递归创建菜单树"""
    children_data = data.pop('children', [])
    
    menu, created = Menu.objects.get_or_create(
        code=data['code'],
        defaults={
            **data,
            'parent': parent,
            'status': 1,
        }
    )
    
    count = 1 if created else 0
    
    for child_data in children_data:
        count += _create_menu_tree(child_data, menu)
    
    return count


def create_default_roles():
    """创建默认角色"""
    print("Creating default roles...")
    
    roles_data = [
        {
            'name': 'Super Admin',
            'code': 'super_admin',
            'description': 'Full permissions',
            'data_scope': 1,
        },
        {
            'name': 'Admin',
            'code': 'admin',
            'description': 'Most admin permissions',
            'data_scope': 2,
        },
        {
            'name': 'User',
            'code': 'user',
            'description': 'Normal user permissions',
            'data_scope': 5,
        },
    ]
    
    for role_data in roles_data:
        role, created = Role.objects.get_or_create(
            code=role_data['code'],
            defaults={
                **role_data,
                'status': 1,
            }
        )
        if created:
            print(f"  Created role: {role.name}")


def create_default_departments():
    """创建默认部门"""
    print("Creating default departments...")
    
    depts_data = [
        {
            'name': 'HQ',
            'code': 'hq',
            'children': [
                {'name': 'Tech', 'code': 'tech'},
                {'name': 'Product', 'code': 'product'},
                {'name': 'Operation', 'code': 'operation'},
                {'name': 'Marketing', 'code': 'marketing'},
            ]
        }
    ]
    
    count = 0
    for dept_data in depts_data:
        count += _create_dept_tree(dept_data)
    
    print(f"  Created departments: {count}")


def _create_dept_tree(data, parent=None):
    """递归创建部门树"""
    children_data = data.pop('children', [])
    
    dept, created = Department.objects.get_or_create(
        code=data['code'],
        defaults={
            **data,
            'parent': parent,
            'status': 1,
        }
    )
    
    count = 1 if created else 0
    
    for child_data in children_data:
        count += _create_dept_tree(child_data, dept)
    
    return count


def create_default_dicts():
    """创建默认字典"""
    print("Creating default dicts...")
    
    dicts_data = [
        {
            'name': 'Gender',
            'code': 'gender',
            'data': [
                {'label': 'Unknown', 'value': '0', 'sort': 1},
                {'label': 'Male', 'value': '1', 'sort': 2},
                {'label': 'Female', 'value': '2', 'sort': 3},
            ]
        },
        {
            'name': 'Status',
            'code': 'status',
            'data': [
                {'label': 'Disabled', 'value': '0', 'sort': 1, 'list_class': 'danger'},
                {'label': 'Enabled', 'value': '1', 'sort': 2, 'list_class': 'success'},
            ]
        },
        {
            'name': 'Yes/No',
            'code': 'yes_no',
            'data': [
                {'label': 'No', 'value': '0', 'sort': 1},
                {'label': 'Yes', 'value': '1', 'sort': 2},
            ]
        },
        {
            'name': 'Menu Type',
            'code': 'menu_type',
            'data': [
                {'label': 'Directory', 'value': '0', 'sort': 1},
                {'label': 'Menu', 'value': '1', 'sort': 2},
                {'label': 'Button', 'value': '2', 'sort': 3},
            ]
        },
    ]
    
    count = 0
    for dict_data in dicts_data:
        dict_type, created = DictType.objects.get_or_create(
            code=dict_data['code'],
            defaults={
                'name': dict_data['name'],
                'status': 1,
            }
        )
        
        if created:
            count += 1
        
        for item in dict_data.get('data', []):
            dict_item, created = DictData.objects.get_or_create(
                dict_type=dict_type,
                value=item['value'],
                defaults={
                    'label': item['label'],
                    'sort': item.get('sort', 0),
                    'list_class': item.get('list_class', ''),
                    'status': 1,
                }
            )
            if created:
                count += 1
    
    print(f"  Created dicts: {count}")


def create_default_configs():
    """创建默认系统配置"""
    print("Creating default configs...")
    
    configs_data = [
        {
            'name': 'System Name',
            'code': 'sys_name',
            'value': 'WeMirr Platform',
            'config_type': 'string',
        },
        {
            'name': 'System Logo',
            'code': 'sys_logo',
            'value': '/static/logo.png',
            'config_type': 'string',
        },
        {
            'name': 'Upload Max Size',
            'code': 'upload_max_size',
            'value': '10485760',
            'config_type': 'number',
            'description': 'Bytes, default 10MB'
        },
        {
            'name': 'Upload Allow Types',
            'code': 'upload_allow_types',
            'value': 'jpg,jpeg,png,gif,pdf,doc,docx,xls,xlsx',
            'config_type': 'string',
        },
    ]
    
    for config_data in configs_data:
        config, created = SystemConfig.objects.get_or_create(
            code=config_data['code'],
            defaults={
                **config_data,
                'status': 1,
            }
        )
        if created:
            print(f"  Created config: {config.name}")


@transaction.atomic
def init_all():
    """初始化所有数据"""
    print("=" * 50)
    print("Initializing Data")
    print("=" * 50)
    
    create_default_tenant()
    create_super_admin()
    create_default_menus()
    create_default_roles()
    create_default_departments()
    create_default_dicts()
    create_default_configs()
    
    print("\n" + "=" * 50)
    print("Initialization Complete!")
    print("=" * 50)
    print("\nDefault admin account:")
    print("  Username: admin")
    print("  Password: admin123")


def main():
    """主函数"""
    init_all()


if __name__ == '__main__':
    main()