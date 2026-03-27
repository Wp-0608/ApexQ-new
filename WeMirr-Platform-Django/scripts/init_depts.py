#!/usr/bin/env python
"""
初始化部门数据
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

from apps.rbac.models import Department

# 部门数据
depts_data = [
    {
        'id': 1,
        'name': '总公司',
        'code': 'HQ',
        'parent_id': None,
        'phone': '010-12345678',
        'email': 'hq@example.com',
        'sort': 0,
        'status': 1,
        'tenant_id': 1,
    },
    {
        'id': 2,
        'name': '技术部',
        'code': 'TECH',
        'parent_id': 1,
        'phone': '010-12345679',
        'email': 'tech@example.com',
        'sort': 1,
        'status': 1,
        'tenant_id': 1,
    },
    {
        'id': 3,
        'name': '产品部',
        'code': 'PRODUCT',
        'parent_id': 1,
        'phone': '010-12345680',
        'email': 'product@example.com',
        'sort': 2,
        'status': 1,
        'tenant_id': 1,
    },
    {
        'id': 4,
        'name': '运营部',
        'code': 'OPERATION',
        'parent_id': 1,
        'phone': '010-12345681',
        'email': 'operation@example.com',
        'sort': 3,
        'status': 1,
        'tenant_id': 1,
    },
    {
        'id': 5,
        'name': '前端开发组',
        'code': 'FE',
        'parent_id': 2,
        'phone': '',
        'email': 'fe@example.com',
        'sort': 1,
        'status': 1,
        'tenant_id': 1,
    },
    {
        'id': 6,
        'name': '后端开发组',
        'code': 'BE',
        'parent_id': 2,
        'phone': '',
        'email': 'be@example.com',
        'sort': 2,
        'status': 1,
        'tenant_id': 1,
    },
]

def main():
    print('开始初始化部门数据...\n')
    
    for data in depts_data:
        dept, created = Department.objects.update_or_create(
            id=data['id'],
            defaults=data
        )
        action = '创建' if created else '更新'
        print(f'部门 {dept.name} ({dept.code}): {action}成功')
    
    print(f'\n共有 {Department.objects.filter(is_deleted=False).count()} 个部门')
    print('初始化完成！')

if __name__ == '__main__':
    main()