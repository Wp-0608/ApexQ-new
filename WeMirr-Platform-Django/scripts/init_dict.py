#!/usr/bin/env python
"""
初始化字典数据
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

from apps.system.models import DictType, DictData

# 字典类型数据
dict_types = [
    {'code': 'SEX', 'name': '性别', 'description': '用户性别'},
    {'code': 'NATION', 'name': '民族', 'description': '民族列表'},
    {'code': 'EDUCATION', 'name': '学历', 'description': '学历列表'},
    {'code': 'STATUS', 'name': '状态', 'description': '通用状态'},
]

# 字典数据
dict_data = {
    'SEX': [
        {'label': '男', 'value': '1', 'sort': 1},
        {'label': '女', 'value': '2', 'sort': 2},
        {'label': '未知', 'value': '0', 'sort': 0},
    ],
    'NATION': [
        {'label': '汉族', 'value': '1', 'sort': 1},
        {'label': '蒙古族', 'value': '2', 'sort': 2},
        {'label': '回族', 'value': '3', 'sort': 3},
        {'label': '藏族', 'value': '4', 'sort': 4},
        {'label': '维吾尔族', 'value': '5', 'sort': 5},
        {'label': '苗族', 'value': '6', 'sort': 6},
        {'label': '彝族', 'value': '7', 'sort': 7},
        {'label': '壮族', 'value': '8', 'sort': 8},
        {'label': '布依族', 'value': '9', 'sort': 9},
        {'label': '朝鲜族', 'value': '10', 'sort': 10},
    ],
    'EDUCATION': [
        {'label': '小学', 'value': '1', 'sort': 1},
        {'label': '初中', 'value': '2', 'sort': 2},
        {'label': '高中', 'value': '3', 'sort': 3},
        {'label': '大专', 'value': '4', 'sort': 4},
        {'label': '本科', 'value': '5', 'sort': 5},
        {'label': '硕士', 'value': '6', 'sort': 6},
        {'label': '博士', 'value': '7', 'sort': 7},
    ],
    'STATUS': [
        {'label': '启用', 'value': '1', 'sort': 1, 'list_class': 'success'},
        {'label': '禁用', 'value': '0', 'sort': 0, 'list_class': 'danger'},
    ],
}

def main():
    print('开始初始化字典数据...\n')
    
    # 创建字典类型
    for dt in dict_types:
        dict_type, created = DictType.objects.update_or_create(
            code=dt['code'],
            defaults={
                'name': dt['name'],
                'description': dt.get('description', ''),
                'status': 1,
            }
        )
        action = '创建' if created else '更新'
        print(f'字典类型 {dict_type.name} ({dict_type.code}): {action}成功')
        
        # 创建字典数据
        if dict_type.code in dict_data:
            for dd in dict_data[dict_type.code]:
                DictData.objects.update_or_create(
                    dict_type=dict_type,
                    value=dd['value'],
                    defaults={
                        'label': dd['label'],
                        'sort': dd.get('sort', 0),
                        'status': 1,
                        'list_class': dd.get('list_class', ''),
                    }
                )
            print(f'  - 已添加 {len(dict_data[dict_type.code])} 条字典数据')
    
    print('\n初始化完成！')

if __name__ == '__main__':
    main()