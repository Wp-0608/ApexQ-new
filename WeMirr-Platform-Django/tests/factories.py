"""
WeMirr Platform Django - 测试工厂类
使用 factory_boy 创建测试数据
"""
import factory
from factory.django import DjangoModelFactory
from django.contrib.auth import get_user_model


class UserFactory(DjangoModelFactory):
    """
    用户工厂
    """
    class Meta:
        model = get_user_model()
        django_get_or_create = ('username',)
    
    username = factory.Sequence(lambda n: f'user{n}')
    email = factory.LazyAttribute(lambda obj: f'{obj.username}@example.com')
    phone = factory.Sequence(lambda n: f'138{n:08d}')
    password = factory.PostGenerationMethodCall('set_password', 'password123')
    tenant_id = 1
    is_active = True


class AdminUserFactory(DjangoModelFactory):
    """
    管理员用户工厂
    """
    class Meta:
        model = get_user_model()
        django_get_or_create = ('username',)
    
    username = 'admin'
    email = 'admin@example.com'
    password = factory.PostGenerationMethodCall('set_password', 'admin123')
    is_staff = True
    is_superuser = True
    is_active = True
    tenant_id = 1


class TenantFactory(DjangoModelFactory):
    """
    租户工厂
    """
    class Meta:
        model = 'tenants.Tenant'
        django_get_or_create = ('code',)
    
    name = factory.Sequence(lambda n: f'租户{n}')
    code = factory.Sequence(lambda n: f'tenant_{n}')
    status = 1


class DomainFactory(DjangoModelFactory):
    """
    域名工厂
    """
    class Meta:
        model = 'tenants.Domain'
    
    domain = factory.Sequence(lambda n: f'tenant{n}.localhost')
    tenant = factory.SubFactory(TenantFactory)
    is_primary = True


class MenuFactory(DjangoModelFactory):
    """
    菜单工厂
    """
    class Meta:
        model = 'rbac.Menu'
    
    name = factory.Sequence(lambda n: f'菜单{n}')
    code = factory.Sequence(lambda n: f'menu_{n}')
    menu_type = 1
    path = factory.LazyAttribute(lambda obj: f'/{obj.code}')
    status = 1


class RoleFactory(DjangoModelFactory):
    """
    角色工厂
    """
    class Meta:
        model = 'rbac.Role'
    
    name = factory.Sequence(lambda n: f'角色{n}')
    code = factory.Sequence(lambda n: f'role_{n}')
    tenant_id = 1
    status = 1


class DepartmentFactory(DjangoModelFactory):
    """
    部门工厂
    """
    class Meta:
        model = 'rbac.Department'
    
    name = factory.Sequence(lambda n: f'部门{n}')
    code = factory.Sequence(lambda n: f'dept_{n}')
    tenant_id = 1
    status = 1


class DictTypeFactory(DjangoModelFactory):
    """
    字典类型工厂
    """
    class Meta:
        model = 'system.DictType'
    
    name = factory.Sequence(lambda n: f'字典{n}')
    code = factory.Sequence(lambda n: f'dict_{n}')
    tenant_id = 1
    status = 1


class DictDataFactory(DjangoModelFactory):
    """
    字典数据工厂
    """
    class Meta:
        model = 'system.DictData'
    
    dict_type = factory.SubFactory(DictTypeFactory)
    label = factory.Sequence(lambda n: f'选项{n}')
    value = factory.Sequence(lambda n: str(n))
    tenant_id = 1
    status = 1


class AIModelFactory(DjangoModelFactory):
    """
    AI 模型工厂
    """
    class Meta:
        model = 'ai.AIModel'
    
    name = factory.Sequence(lambda n: f'模型{n}')
    code = factory.Sequence(lambda n: f'model_{n}')
    model_type = 'llm'
    provider = 'openai'
    model_name = 'gpt-3.5-turbo'
    tenant_id = 1
    status = 1