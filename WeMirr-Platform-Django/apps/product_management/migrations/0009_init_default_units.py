# -*- coding: utf-8 -*-
"""
初始化默认产品单位数据
"""
from django.db import migrations


def init_default_units(apps, schema_editor):
    """初始化默认单位数据"""
    ProductUnit = apps.get_model('product_management', 'ProductUnit')
    
    default_units = [
        {'name': '幅', 'code': 'FU', 'is_base': True, 'conversion_factor': 1},
        {'name': '件', 'code': 'JIAN', 'is_base': False, 'conversion_factor': 1},
        {'name': '套', 'code': 'TAO', 'is_base': False, 'conversion_factor': 1},
        {'name': '组', 'code': 'ZU', 'is_base': False, 'conversion_factor': 1},
        {'name': '张', 'code': 'ZHANG', 'is_base': False, 'conversion_factor': 1},
        {'name': '米', 'code': 'M', 'is_base': False, 'conversion_factor': 1},
        {'name': '平方米', 'code': 'M2', 'is_base': False, 'conversion_factor': 1},
        {'name': '立方米', 'code': 'M3', 'is_base': False, 'conversion_factor': 1},
    ]
    
    for unit_data in default_units:
        ProductUnit.objects.get_or_create(
            code=unit_data['code'],
            defaults=unit_data
        )


def reverse_init(apps, schema_editor):
    """回滚初始化数据"""
    ProductUnit = apps.get_model('product_management', 'ProductUnit')
    codes = ['FU', 'JIAN', 'TAO', 'ZU', 'ZHANG', 'M', 'M2', 'M3']
    ProductUnit.objects.filter(code__in=codes).delete()


class Migration(migrations.Migration):
    dependencies = [
        ('product_management', '0008_add_product_merge'),
    ]

    operations = [
        migrations.RunPython(init_default_units, reverse_init),
    ]