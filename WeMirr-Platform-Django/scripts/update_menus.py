import os
import sys

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.development')

import django
django.setup()

from apps.rbac.models import Menu

# 更新菜单组件路径
updates = {
    'system:user': 'wemirr/system/user/index',
    'system:role': 'wemirr/system/auth/role/index',
    'system:menu': 'wemirr/platform/security/menu/index',
    'system:dept': 'wemirr/system/org/index',
    'system:dict': 'wemirr/platform/basic/dict/index',
    'tenant:list': 'wemirr/platform/tenant/index',
    'ai:model': 'wemirr/ai/model/config/index',
    'ai:chat': 'wemirr/ai/chat/index',
}

for code, component in updates.items():
    try:
        menu = Menu.objects.get(code=code)
        menu.component = component
        menu.save()
        print(f'Updated: {code} -> {component}')
    except Menu.DoesNotExist:
        print(f'Not found: {code}')

print('Done!')