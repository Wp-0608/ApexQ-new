#!/usr/bin/env python
"""
初始化用户数据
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

from apps.users.models import User

# 用户数据
users_data = [
    {
        'username': 'zhangsan',
        'password': 'Abc@123456',
        'nickname': '张三',
        'real_name': '张三',
        'email': 'zhangsan@example.com',
        'phone': '13800138001',
        'gender': 1,
        'is_active': True,
        'tenant_id': 1,
    },
    {
        'username': 'lisi',
        'password': 'Abc@123456',
        'nickname': '李四',
        'real_name': '李四',
        'email': 'lisi@example.com',
        'phone': '13800138002',
        'gender': 1,
        'is_active': True,
        'tenant_id': 1,
    },
    {
        'username': 'wangwu',
        'password': 'Abc@123456',
        'nickname': '王五',
        'real_name': '王五',
        'email': 'wangwu@example.com',
        'phone': '13800138003',
        'gender': 2,
        'is_active': True,
        'tenant_id': 1,
    },
    {
        'username': 'zhaoliu',
        'password': 'Abc@123456',
        'nickname': '赵六',
        'real_name': '赵六',
        'email': 'zhaoliu@example.com',
        'phone': '13800138004',
        'gender': 1,
        'is_active': False,
        'tenant_id': 1,
    },
    {
        'username': 'qianqi',
        'password': 'Abc@123456',
        'nickname': '钱七',
        'real_name': '钱七',
        'email': 'qianqi@example.com',
        'phone': '13800138005',
        'gender': 2,
        'is_active': True,
        'tenant_id': 1,
    },
]

def main():
    print('开始初始化用户数据...\n')
    
    for data in users_data:
        username = data.pop('username')
        password = data.pop('password')
        
        user, created = User.objects.update_or_create(
            username=username,
            defaults={'is_deleted': False, **data}
        )
        
        if created:
            user.set_password(password)
            user.save()
            print(f'用户 {username} ({data.get("nickname")}): 创建成功')
        else:
            print(f'用户 {username} ({data.get("nickname")}): 已存在，跳过')
    
    print(f'\n共有 {User.objects.filter(is_deleted=False).count()} 个用户')
    print('初始化完成！')

if __name__ == '__main__':
    main()