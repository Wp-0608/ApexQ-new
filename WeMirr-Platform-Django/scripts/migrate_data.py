"""
WeMirr Platform Django - 数据库迁移脚本
从原 Spring Cloud 系统迁移数据到 Django
"""
import os
import sys

# 添加项目根目录到 Python 路径
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

# 设置 Django 环境
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.development')

import django
django.setup()

import pymysql
from datetime import datetime
from django.db import transaction
from django.contrib.auth import get_user_model
from apps.tenants.models import Tenant, Domain
from apps.rbac.models import Menu, Role, Department, UserRole, RoleMenu
from apps.system.models import DictType, DictData

User = get_user_model()


class DataMigrator:
    """
    数据迁移器
    从原 MySQL 数据库迁移数据到 Django
    """
    
    def __init__(self, source_config):
        """
        初始化迁移器
        
        Args:
            source_config: 源数据库配置
        """
        self.source_config = source_config
        self.connection = None
    
    def connect(self):
        """连接源数据库"""
        self.connection = pymysql.connect(
            host=self.source_config.get('host', 'localhost'),
            port=self.source_config.get('port', 3306),
            user=self.source_config.get('user', 'root'),
            password=self.source_config.get('password', ''),
            database=self.source_config.get('database', 'wemirr_platform'),
            charset='utf8mb4',
            cursorclass=pymysql.cursors.DictCursor
        )
        print(f"Connected to source database: {self.source_config.get('database')}")
    
    def close(self):
        """关闭连接"""
        if self.connection:
            self.connection.close()
            print("Database connection closed")
    
    def execute_query(self, sql, params=None):
        """执行查询"""
        with self.connection.cursor() as cursor:
            cursor.execute(sql, params)
            return cursor.fetchall()
    
    def migrate_tenants(self):
        """迁移租户数据"""
        print("\nMigrating tenants...")
        
        sql = """
        SELECT id, name, code, contact_name, contact_phone, contact_email,
               province, city, address, status, create_time, update_time
        FROM sys_tenant
        WHERE is_deleted = 0
        """
        
        tenants = self.execute_query(sql)
        count = 0
        
        for row in tenants:
            try:
                tenant, created = Tenant.objects.update_or_create(
                    code=row['code'],
                    defaults={
                        'name': row['name'],
                        'contact_name': row.get('contact_name'),
                        'contact_phone': row.get('contact_phone'),
                        'contact_email': row.get('contact_email'),
                        'province': row.get('province'),
                        'city': row.get('city'),
                        'address': row.get('address'),
                        'status': row.get('status', 1),
                    }
                )
                if created:
                    count += 1
            except Exception as e:
                print(f"  Failed [{row['code']}]: {e}")
        
        print(f"  Migrated tenants: {count}")
        return count
    
    def migrate_users(self):
        """迁移用户数据"""
        print("\nMigrating users...")
        
        sql = """
        SELECT id, username, nickname, real_name, email, phone, avatar,
               gender, tenant_id, dept_id, status, create_time, update_time
        FROM sys_user
        WHERE is_deleted = 0
        """
        
        users = self.execute_query(sql)
        count = 0
        
        for row in users:
            try:
                user, created = User.objects.update_or_create(
                    username=row['username'],
                    defaults={
                        'nickname': row.get('nickname'),
                        'real_name': row.get('real_name'),
                        'email': row.get('email'),
                        'phone': row.get('phone'),
                        'avatar': row.get('avatar'),
                        'gender': row.get('gender', 0),
                        'tenant_id': row.get('tenant_id'),
                        'dept_id': row.get('dept_id'),
                        'is_active': row.get('status', 1) == 1,
                    }
                )
                if created:
                    count += 1
            except Exception as e:
                print(f"  Failed [{row['username']}]: {e}")
        
        print(f"  Migrated users: {count}")
        return count
    
    def migrate_menus(self):
        """迁移菜单数据"""
        print("\nMigrating menus...")
        
        sql = """
        SELECT id, name, code, parent_id, menu_type, path, component,
               icon, sort, visible, status, permission, create_time
        FROM sys_menu
        WHERE is_deleted = 0
        ORDER BY parent_id, sort
        """
        
        menus = self.execute_query(sql)
        count = 0
        parent_map = {}
        
        for row in menus:
            try:
                parent = parent_map.get(row.get('parent_id'))
                menu, created = Menu.objects.update_or_create(
                    code=row['code'],
                    defaults={
                        'name': row['name'],
                        'parent': parent,
                        'menu_type': row.get('menu_type', 1),
                        'path': row.get('path'),
                        'component': row.get('component'),
                        'icon': row.get('icon'),
                        'sort': row.get('sort', 0),
                        'visible': row.get('visible', True),
                        'status': row.get('status', 1),
                        'permission': row.get('permission'),
                    }
                )
                parent_map[row['id']] = menu
                if created:
                    count += 1
            except Exception as e:
                print(f"  Failed [{row['code']}]: {e}")
        
        print(f"  Migrated menus: {count}")
        return count
    
    def migrate_roles(self):
        """迁移角色数据"""
        print("\nMigrating roles...")
        
        sql = """
        SELECT id, name, code, description, tenant_id, status, sort,
               data_scope, create_time
        FROM sys_role
        WHERE is_deleted = 0
        """
        
        roles = self.execute_query(sql)
        count = 0
        
        for row in roles:
            try:
                role, created = Role.objects.update_or_create(
                    code=row['code'],
                    tenant_id=row.get('tenant_id'),
                    defaults={
                        'name': row['name'],
                        'description': row.get('description'),
                        'status': row.get('status', 1),
                        'sort': row.get('sort', 0),
                        'data_scope': row.get('data_scope', 1),
                    }
                )
                if created:
                    count += 1
            except Exception as e:
                print(f"  Failed [{row['code']}]: {e}")
        
        print(f"  Migrated roles: {count}")
        return count
    
    def migrate_departments(self):
        """迁移部门数据"""
        print("\nMigrating departments...")
        
        sql = """
        SELECT id, name, code, parent_id, leader_id, phone, email,
               tenant_id, status, sort, create_time
        FROM sys_dept
        WHERE is_deleted = 0
        ORDER BY parent_id, sort
        """
        
        depts = self.execute_query(sql)
        count = 0
        parent_map = {}
        
        for row in depts:
            try:
                parent = parent_map.get(row.get('parent_id'))
                dept, created = Department.objects.update_or_create(
                    code=row['code'],
                    tenant_id=row.get('tenant_id'),
                    defaults={
                        'name': row['name'],
                        'parent': parent,
                        'phone': row.get('phone'),
                        'email': row.get('email'),
                        'status': row.get('status', 1),
                        'sort': row.get('sort', 0),
                    }
                )
                parent_map[row['id']] = dept
                if created:
                    count += 1
            except Exception as e:
                print(f"  Failed [{row['code']}]: {e}")
        
        print(f"  Migrated departments: {count}")
        return count
    
    def migrate_dict_types(self):
        """迁移字典类型数据"""
        print("\nMigrating dict types...")
        
        sql = """
        SELECT id, name, code, description, tenant_id, status, create_time
        FROM sys_dict_type
        WHERE is_deleted = 0
        """
        
        dict_types = self.execute_query(sql)
        count = 0
        
        for row in dict_types:
            try:
                dict_type, created = DictType.objects.update_or_create(
                    code=row['code'],
                    tenant_id=row.get('tenant_id'),
                    defaults={
                        'name': row['name'],
                        'description': row.get('description'),
                        'status': row.get('status', 1),
                    }
                )
                if created:
                    count += 1
            except Exception as e:
                print(f"  Failed [{row['code']}]: {e}")
        
        print(f"  Migrated dict types: {count}")
        return count
    
    def migrate_dict_data(self):
        """迁移字典数据"""
        print("\nMigrating dict data...")
        
        sql = """
        SELECT d.id, d.dict_type_id, d.label, d.value, d.css_class,
               d.list_class, d.sort, d.status, d.remark, d.tenant_id
        FROM sys_dict_data d
        INNER JOIN sys_dict_type t ON d.dict_type_id = t.id
        WHERE d.is_deleted = 0
        """
        
        dict_data_list = self.execute_query(sql)
        count = 0
        
        for row in dict_data_list:
            try:
                dict_type = DictType.objects.filter(
                    id=row['dict_type_id']
                ).first()
                
                if dict_type:
                    dict_data, created = DictData.objects.update_or_create(
                        dict_type=dict_type,
                        value=row['value'],
                        tenant_id=row.get('tenant_id'),
                        defaults={
                            'label': row['label'],
                            'css_class': row.get('css_class'),
                            'list_class': row.get('list_class'),
                            'sort': row.get('sort', 0),
                            'status': row.get('status', 1),
                            'remark': row.get('remark'),
                        }
                    )
                    if created:
                        count += 1
            except Exception as e:
                print(f"  Failed [{row.get('label')}]: {e}")
        
        print(f"  Migrated dict data: {count}")
        return count
    
    @transaction.atomic
    def migrate_all(self):
        """迁移所有数据"""
        print("=" * 50)
        print("Starting Data Migration")
        print("=" * 50)
        
        try:
            self.connect()
            
            self.migrate_tenants()
            self.migrate_users()
            self.migrate_menus()
            self.migrate_roles()
            self.migrate_departments()
            self.migrate_dict_types()
            self.migrate_dict_data()
            
            print("\n" + "=" * 50)
            print("Migration Complete!")
            print("=" * 50)
            
        except Exception as e:
            print(f"\nMigration error: {e}")
            raise
        finally:
            self.close()


def main():
    """主函数"""
    source_config = {
        'host': os.getenv('SOURCE_DB_HOST', 'localhost'),
        'port': int(os.getenv('SOURCE_DB_PORT', 3306)),
        'user': os.getenv('SOURCE_DB_USER', 'root'),
        'password': os.getenv('SOURCE_DB_PASSWORD', ''),
        'database': os.getenv('SOURCE_DB_NAME', 'wemirr_platform'),
    }
    
    migrator = DataMigrator(source_config)
    migrator.migrate_all()


if __name__ == '__main__':
    main()