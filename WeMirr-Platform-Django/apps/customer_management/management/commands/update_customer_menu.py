"""
更新客户管理菜单的管理命令
用法: python manage.py update_customer_menu
"""
from django.core.management.base import BaseCommand
from apps.rbac.models import Menu, Role, RoleMenu


class Command(BaseCommand):
    help = '更新客户管理模块菜单'

    def handle(self, *args, **options):
        self.stdout.write('开始更新客户管理菜单...')

        # 创建或更新一级目录
        customer_dir, created = Menu.objects.update_or_create(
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
        if created:
            self.stdout.write(self.style.SUCCESS(f'创建目录: {customer_dir.name}'))
        else:
            self.stdout.write(f'更新目录: {customer_dir.name}')

        # 创建或更新二级菜单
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
            menu, created = Menu.objects.update_or_create(
                code=menu_data['code'],
                defaults={
                    **menu_data,
                    'visible': True,
                    'status': 1,
                }
            )
            created_menus.append(menu)
            if created:
                self.stdout.write(self.style.SUCCESS(f'创建菜单: {menu.name}'))
            else:
                self.stdout.write(f'更新菜单: {menu.name}')

            # 创建或更新按钮权限
            buttons = [
                ('新增', 'create', 1),
                ('编辑', 'update', 2),
                ('删除', 'delete', 3),
                ('导出', 'export', 4),
            ]
            for btn_name, btn_code, btn_sort in buttons:
                btn, btn_created = Menu.objects.update_or_create(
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
                if btn_created:
                    self.stdout.write(self.style.SUCCESS(f'  创建按钮: {btn_name}'))

        # 关联到管理员角色
        admin_role = Role.objects.filter(code='admin').first()
        if admin_role:
            for menu in created_menus:
                _, created = RoleMenu.objects.get_or_create(
                    role=admin_role,
                    menu=menu
                )
                if created:
                    self.stdout.write(self.style.SUCCESS(f'关联菜单到管理员角色: {menu.name}'))

        self.stdout.write(self.style.SUCCESS('客户管理菜单更新完成！'))