"""
客户管理模块菜单初始化迁移
"""
from django.db import migrations


def init_menu_data(apps, schema_editor):
    """初始化客户管理模块菜单"""
    Menu = apps.get_model('rbac', 'Menu')
    Role = apps.get_model('rbac', 'Role')
    RoleMenu = apps.get_model('rbac', 'RoleMenu')

    # 创建一级目录
    customer_dir, _ = Menu.objects.update_or_create(
        code='customer:directory',
        defaults={
            'name': '客户管理',
            'menu_type': 0,  # 目录
            'path': '/customer',
            'icon': 'mdi:account-group',
            'sort': 200,
            'visible': True,
            'status': 1,
        }
    )

    # 创建二级菜单
    menus_data = [
        {
            'name': '客户概览',
            'code': 'customer:index',
            'parent': customer_dir,
            'menu_type': 1,
            'path': '/customer/index',
            'component': 'customer/index',
            'icon': 'mdi:view-dashboard',
            'permission': 'customer:index',
            'sort': 1
        },
        {
            'name': '客户列表',
            'code': 'customer:list',
            'parent': customer_dir,
            'menu_type': 1,
            'path': '/customer/list',
            'component': 'customer/CustomerList',
            'icon': 'mdi:account-multiple',
            'permission': 'customer:list',
            'sort': 2
        },
        {
            'name': '联系人管理',
            'code': 'customer:contact',
            'parent': customer_dir,
            'menu_type': 1,
            'path': '/customer/contacts',
            'component': 'customer/ContactList',
            'icon': 'mdi:card-account-details',
            'permission': 'customer:contact',
            'sort': 3
        },
        {
            'name': '跟进记录',
            'code': 'customer:follow',
            'parent': customer_dir,
            'menu_type': 1,
            'path': '/customer/follow-ups',
            'component': 'customer/FollowUpList',
            'icon': 'mdi:account-clock',
            'permission': 'customer:follow',
            'sort': 4
        },
        {
            'name': '沟通记录',
            'code': 'customer:chat',
            'parent': customer_dir,
            'menu_type': 1,
            'path': '/customer/chat-logs',
            'component': 'customer/ChatLogList',
            'icon': 'mdi:chat',
            'permission': 'customer:chat',
            'sort': 5
        },
        {
            'name': '统计分析',
            'code': 'customer:statistics',
            'parent': customer_dir,
            'menu_type': 1,
            'path': '/customer/statistics',
            'component': 'customer/statistics',
            'icon': 'mdi:chart-box',
            'permission': 'customer:statistics',
            'sort': 6
        },
        {
            'name': '智能推荐',
            'code': 'customer:recommendations',
            'parent': customer_dir,
            'menu_type': 1,
            'path': '/customer/recommendations',
            'component': 'customer/recommendations',
            'icon': 'mdi:lightbulb',
            'permission': 'customer:recommendations',
            'sort': 7
        },
    ]

    created_menus = [customer_dir]
    for menu_data in menus_data:
        menu, _ = Menu.objects.update_or_create(
            code=menu_data['code'],
            defaults={
                **menu_data,
                'visible': True,
                'status': 1,
            }
        )
        created_menus.append(menu)

        # 创建按钮权限
        buttons = [
            ('新增', 'create', 1),
            ('编辑', 'update', 2),
            ('删除', 'delete', 3),
            ('导出', 'export', 4),
        ]
        for btn_name, btn_code, btn_sort in buttons:
            Menu.objects.update_or_create(
                code=f"{menu_data['code']}:{btn_code}",
                defaults={
                    'name': btn_name,
                    'parent': menu,
                    'menu_type': 2,  # 按钮
                    'permission': f"{menu_data['code']}:{btn_code}",
                    'sort': btn_sort,
                    'visible': True,
                    'status': 1,
                }
            )

    # 关联到管理员角色
    admin_role = Role.objects.filter(code='admin').first()
    if admin_role:
        for menu in created_menus:
            RoleMenu.objects.get_or_create(
                role=admin_role,
                menu=menu
            )


def reverse_menu_data(apps, schema_editor):
    """回滚菜单数据"""
    Menu = apps.get_model('rbac', 'Menu')
    RoleMenu = apps.get_model('rbac', 'RoleMenu')

    # 删除角色菜单关联
    RoleMenu.objects.filter(
        menu__code__startswith='customer:'
    ).delete()

    # 删除菜单
    Menu.objects.filter(
        code__startswith='customer:'
    ).delete()


class Migration(migrations.Migration):
    dependencies = [
        ('rbac', '0001_initial'),
        ('customer_management', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(init_menu_data, reverse_menu_data),
    ]