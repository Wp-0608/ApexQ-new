#!/usr/bin/env python
"""
初始化岗位数据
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

from apps.rbac.models import Position

# 岗位数据
positions_data = [
    {
        'id': 1,
        'title': 'CEO',
        'code': 'CEO',
        'org_id': 1,
        'sequence': 1,
        'status': 1,
        'description': '首席执行官',
    },
    {
        'id': 2,
        'title': 'CTO',
        'code': 'CTO',
        'org_id': 2,
        'sequence': 2,
        'status': 1,
        'description': '首席技术官',
    },
    {
        'id': 3,
        'title': '前端工程师',
        'code': 'FE_ENG',
        'org_id': 5,
        'sequence': 3,
        'status': 1,
        'description': '前端开发工程师',
    },
    {
        'id': 4,
        'title': '后端工程师',
        'code': 'BE_ENG',
        'org_id': 6,
        'sequence': 4,
        'status': 1,
        'description': '后端开发工程师',
    },
    {
        'id': 5,
        'title': '产品经理',
        'code': 'PM',
        'org_id': 3,
        'sequence': 5,
        'status': 1,
        'description': '产品经理',
    },
    {
        'id': 6,
        'title': '运营专员',
        'code': 'OP',
        'org_id': 4,
        'sequence': 6,
        'status': 1,
        'description': '运营专员',
    },
]

def main():
    print('开始初始化岗位数据...\n')
    
    for data in positions_data:
        pos, created = Position.objects.update_or_create(
            id=data['id'],
            defaults=data
        )
        action = '创建' if created else '更新'
        print(f'岗位 {pos.title} ({pos.code}): {action}成功')
    
    print(f'\n共有 {Position.objects.filter(is_deleted=False).count()} 个岗位')
    print('初始化完成！')

if __name__ == '__main__':
    main()