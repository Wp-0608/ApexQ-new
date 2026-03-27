"""
WeMirr Platform Django - 租户测试
"""
import pytest
from django.urls import reverse
from rest_framework import status

from apps.tenants.models import Tenant, Domain


@pytest.mark.django_db
class TestTenantModel:
    """租户模型测试"""
    
    def test_create_tenant(self):
        """测试创建租户"""
        tenant = Tenant.objects.create(
            name='测试公司',
            code='test_company',
            status=1
        )
        
        assert tenant.name == '测试公司'
        assert tenant.code == 'test_company'
        assert tenant.is_active is True
    
    def test_tenant_str(self):
        """测试租户字符串表示"""
        tenant = Tenant.objects.create(
            name='测试公司',
            code='test_company',
            status=1
        )
        assert str(tenant) == '测试公司'
    
    def test_tenant_status(self):
        """测试租户状态"""
        tenant = Tenant.objects.create(
            name='测试公司',
            code='test_company',
            status=0  # 禁用
        )
        
        assert tenant.is_active is False
        
        tenant.status = 1
        tenant.save()
        
        assert tenant.is_active is True


@pytest.mark.django_db
class TestDomainModel:
    """域名模型测试"""
    
    def test_create_domain(self):
        """测试创建域名"""
        tenant = Tenant.objects.create(
            name='测试公司',
            code='test_company',
            status=1
        )
        
        domain = Domain.objects.create(
            domain='test.localhost',
            tenant=tenant,
            is_primary=True
        )
        
        assert domain.domain == 'test.localhost'
        assert domain.tenant == tenant
        assert domain.is_primary is True
    
    def test_domain_str(self):
        """测试域名字符串表示"""
        tenant = Tenant.objects.create(
            name='测试公司',
            code='test_company',
            status=1
        )
        
        domain = Domain.objects.create(
            domain='test.localhost',
            tenant=tenant
        )
        assert str(domain) == 'test.localhost'


@pytest.mark.django_db
class TestTenantAPI:
    """租户 API 测试"""
    
    def test_list_tenants(self, authenticated_client):
        """测试获取租户列表"""
        Tenant.objects.create(name='租户1', code='tenant1', status=1)
        Tenant.objects.create(name='租户2', code='tenant2', status=1)
        
        url = '/api/tenants/'
        response = authenticated_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
    
    def test_create_tenant(self, authenticated_client):
        """测试创建租户"""
        url = '/api/tenants/'
        data = {
            'name': '新租户',
            'code': 'new_tenant',
            'domain': 'new.localhost',
            'status': 1
        }
        response = authenticated_client.post(url, data)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert Tenant.objects.filter(code='new_tenant').exists()
        assert Domain.objects.filter(domain='new.localhost').exists()
    
    def test_update_tenant(self, authenticated_client, test_tenant):
        """测试更新租户"""
        url = f'/api/tenants/{test_tenant.id}/'
        data = {
            'name': '更新后的租户名'
        }
        response = authenticated_client.patch(url, data)
        
        assert response.status_code == status.HTTP_200_OK
        test_tenant.refresh_from_db()
        assert test_tenant.name == '更新后的租户名'
    
    def test_enable_tenant(self, authenticated_client, test_tenant):
        """测试启用租户"""
        test_tenant.status = 0
        test_tenant.save()
        
        url = f'/api/tenants/{test_tenant.id}/enable/'
        response = authenticated_client.post(url)
        
        assert response.status_code == status.HTTP_200_OK
        test_tenant.refresh_from_db()
        assert test_tenant.status == 1
    
    def test_disable_tenant(self, authenticated_client, test_tenant):
        """测试禁用租户"""
        url = f'/api/tenants/{test_tenant.id}/disable/'
        response = authenticated_client.post(url)
        
        assert response.status_code == status.HTTP_200_OK
        test_tenant.refresh_from_db()
        assert test_tenant.status == 0
    
    def test_get_tenant_config(self, authenticated_client, test_tenant):
        """测试获取租户配置"""
        url = f'/api/tenants/{test_tenant.id}/config/'
        response = authenticated_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'data' in response.data


@pytest.mark.django_db
class TestDomainAPI:
    """域名 API 测试"""
    
    def test_list_domains(self, authenticated_client, test_tenant):
        """测试获取域名列表"""
        Domain.objects.create(
            domain='test1.localhost',
            tenant=test_tenant
        )
        Domain.objects.create(
            domain='test2.localhost',
            tenant=test_tenant
        )
        
        url = '/api/tenants/domains/'
        response = authenticated_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
    
    def test_set_primary_domain(self, authenticated_client, test_tenant):
        """测试设置主域名"""
        domain1 = Domain.objects.create(
            domain='primary.localhost',
            tenant=test_tenant,
            is_primary=True
        )
        domain2 = Domain.objects.create(
            domain='secondary.localhost',
            tenant=test_tenant,
            is_primary=False
        )
        
        url = f'/api/tenants/domains/{domain2.id}/set_primary/'
        response = authenticated_client.post(url)
        
        assert response.status_code == status.HTTP_200_OK
        domain1.refresh_from_db()
        domain2.refresh_from_db()
        assert domain1.is_primary is False
        assert domain2.is_primary is True