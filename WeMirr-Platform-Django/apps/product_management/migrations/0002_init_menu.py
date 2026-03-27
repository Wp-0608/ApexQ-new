"""
产品管理模块菜单初始化迁移
"""
from django.db import migrations


def init_menu_data(apps, schema_editor):
    """初始化产品管理模块菜单"""
    Menu = apps.get_model('rbac', 'Menu')
    Role = apps.get_model('rbac', 'Role')
    RoleMenu = apps.get_model('rbac', 'RoleMenu')

    # 创建一级目录
    product_dir, _ = Menu.objects.update_or_create(
        code='product:directory',
        defaults={
            'name': '产品管理',
            'menu_type': 0,  # 目录
            'path': '/product',
            'icon': 'shopping',
            'sort': 110,
            'visible': True,
            'status': 1,
        }
    )

    # 创建二级菜单
    menus_data = [
        {
            'name': '产品列表',
            'code': 'product:list',
            'parent': product_dir,
            'menu_type': 1,
            'path': '/product/list',
            'component': 'product/ProductList',
            'permission': 'product:list',
            'sort': 1
        },
        {
            'name': '产品分类',
            'code': 'product:category',
            'parent': product_dir,
            'menu_type': 1,
            'path': '/product/category',
            'component': 'product/CategoryList',
            'permission': 'product:category',
            'sort': 2
        },
        {
            'name': '库存管理',
            'code': 'product:stock',
            'parent': product_dir,
            'menu_type': 1,
            'path': '/product/stock',
            'component': 'product/StockList',
            'permission': 'product:stock',
            'sort': 3
        },
        {
            'name': '价格管理',
            'code': 'product:price',
            'parent': product_dir,
            'menu_type': 1,
            'path': '/product/price',
            'component': 'product/PriceList',
            'permission': 'product:price',
            'sort': 4
        },
    ]

    created_menus = [product_dir]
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
        menu__code__startswith='product:'
    ).delete()

    # 删除菜单
    Menu.objects.filter(
        code__startswith='product:'
    ).delete()


class Migration(migrations.Migration):
    dependencies = [
        ('rbac', '0001_initial'),
        ('product_management', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(init_menu_data, reverse_menu_data),
    ]