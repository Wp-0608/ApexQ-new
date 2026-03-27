#!/usr/bin/env python
"""
检查用户数据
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

def main():
    users = User.objects.filter(is_deleted=False)
    print(f'用户数量: {users.count()}')
    
    for u in users[:10]:
        print(f'  - ID: {u.id}, 用户名: {u.username}, 昵称: {u.nickname}, 状态: {u.is_active}')

if __name__ == '__main__':
    main()