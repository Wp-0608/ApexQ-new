"""
销售订单管理模块菜单初始化迁移
"""
from django.db import migrations


def init_menu_data(apps, schema_editor):
    """初始化销售订单管理模块菜单"""
    Menu = apps.get_model('rbac', 'Menu')
    Role = apps.get_model('rbac', 'Role')
    RoleMenu = apps.get_model('rbac', 'RoleMenu')

    # 创建一级目录
    sales_dir, _ = Menu.objects.update_or_create(
        code='sales:directory',
        defaults={
            'name': '销售管理',
            'menu_type': 0,  # 目录
            'path': '/sales',
            'icon': 'dollar',
            'sort': 130,
            'visible': True,
            'status': 1,
        }
    )

    # 创建二级菜单
    menus_data = [
        {
            'name': '销售订单',
            'code': 'sales:order',
            'parent': sales_dir,
            'menu_type': 1,
            'path': '/sales/order',
            'component': 'sales/SalesOrderList',
            'permission': 'sales:order',
            'sort': 1
        },
        {
            'name': '发货管理',
            'code': 'sales:delivery',
            'parent': sales_dir,
            'menu_type': 1,
            'path': '/sales/delivery',
            'component': 'sales/DeliveryList',
            'permission': 'sales:delivery',
            'sort': 2
        },
        {
            'name': '对账单',
            'code': 'sales:statement',
            'parent': sales_dir,
            'menu_type': 1,
            'path': '/sales/statement',
            'component': 'sales/StatementList',
            'permission': 'sales:statement',
            'sort': 3
        },
        {
            'name': '付款记录',
            'code': 'sales:payment',
            'parent': sales_dir,
            'menu_type': 1,
            'path': '/sales/payment',
            'component': 'sales/PaymentList',
            'permission': 'sales:payment',
            'sort': 4
        },
    ]

    created_menus = [sales_dir]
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
        menu__code__startswith='sales:'
    ).delete()

    # 删除菜单
    Menu.objects.filter(
        code__startswith='sales:'
    ).delete()


class Migration(migrations.Migration):
    dependencies = [
        ('rbac', '0001_initial'),
        ('sales_management', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(init_menu_data, reverse_menu_data),
    ]