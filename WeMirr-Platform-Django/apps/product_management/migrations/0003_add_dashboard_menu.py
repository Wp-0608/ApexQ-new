"""
产品管理模块 - 添加数据中心菜单
"""
from django.db import migrations


def add_dashboard_menu(apps, schema_editor):
    """添加数据中心菜单"""
    Menu = apps.get_model('rbac', 'Menu')
    Role = apps.get_model('rbac', 'Role')
    RoleMenu = apps.get_model('rbac', 'RoleMenu')

    # 获取产品管理目录
    product_dir = Menu.objects.filter(code='product:directory').first()
    if not product_dir:
        return

    # 创建数据中心菜单
    dashboard_menu, created = Menu.objects.update_or_create(
        code='product:dashboard',
        defaults={
            'name': '数据中心',
            'parent': product_dir,
            'menu_type': 1,  # 菜单
            'path': '/product/dashboard',
            'component': 'product/Dashboard',
            'permission': 'product:dashboard',
            'icon': 'dashboard',
            'sort': 1,  # 排在第一位
            'visible': True,
            'status': 1,
        }
    )

    # 更新其他菜单的排序
    Menu.objects.filter(code='product:list').update(sort=2)
    Menu.objects.filter(code='product:category').update(sort=3)
    Menu.objects.filter(code='product:stock').update(sort=4)
    Menu.objects.filter(code='product:price').update(sort=5)

    # 关联到管理员角色
    admin_role = Role.objects.filter(code='admin').first()
    if admin_role and created:
        RoleMenu.objects.get_or_create(
            role=admin_role,
            menu=dashboard_menu
        )


def reverse_dashboard_menu(apps, schema_editor):
    """回滚数据中心菜单"""
    Menu = apps.get_model('rbac', 'Menu')
    RoleMenu = apps.get_model('rbac', 'RoleMenu')

    # 删除角色菜单关联
    RoleMenu.objects.filter(menu__code='product:dashboard').delete()

    # 删除菜单
    Menu.objects.filter(code='product:dashboard').delete()

    # 恢复其他菜单的排序
    Menu.objects.filter(code='product:list').update(sort=1)
    Menu.objects.filter(code='product:category').update(sort=2)
    Menu.objects.filter(code='product:stock').update(sort=3)
    Menu.objects.filter(code='product:price').update(sort=4)


class Migration(migrations.Migration):
    dependencies = [
        ('rbac', '0001_initial'),
        ('product_management', '0002_init_menu'),
    ]

    operations = [
        migrations.RunPython(add_dashboard_menu, reverse_dashboard_menu),
    ]