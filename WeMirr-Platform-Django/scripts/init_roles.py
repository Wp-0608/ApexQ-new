#!/usr/bin/env python
"""
初始化角色数据
"""
import os
import sys
import django

# 获取项目根目录
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

# 设置 Django 环境
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.development')

django.setup()

from apps.rbac.models import Role

# 角色数据
roles_data = [
    {
        'id': 1,
        'name': '平台管理员',
        'code': 'PLATFORM-ADMIN',
        'tenant_id': 1,
        'description': '平台管理员，拥有所有数据可视权',
        'status': 1,
        'data_scope': 1,  # 全部数据权限
        'sort': 0,
    },
    {
        'id': 2,
        'name': '租户管理员',
        'code': 'TENANT-ADMIN',
        'tenant_id': 1,
        'description': '租户管理员',
        'status': 1,
        'data_scope': 1,
        'sort': 1,
    },
    {
        'id': 2019674903639146498,
        'name': 'admin',
        'code': 'admin',
        'tenant_id': 1,
        'description': None,
        'status': 1,
        'data_scope': 1,
        'sort': 2,
    },
]

def main():
    print('开始初始化角色数据...\n')
    
    for data in roles_data:
        role, created = Role.objects.update_or_create(
            id=data['id'],
            defaults=data
        )
        action = '创建' if created else '更新'
        print(f'角色 {role.name} ({role.code}): {action}成功')
    
    print(f'\n共有 {Role.objects.count()} 个角色')
    print('初始化完成！')

if __name__ == '__main__':
    main()