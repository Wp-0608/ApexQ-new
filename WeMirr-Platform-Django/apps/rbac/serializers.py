"""
WeMirr Platform Django - RBAC 序列化器
"""
from rest_framework import serializers
from apps.rbac.models import (
    Menu, Role, Department, UserRole, RoleMenu, RoleDept, Permission
)


class MenuSerializer(serializers.ModelSerializer):
    """
    菜单序列化器
    """
    
    children = serializers.SerializerMethodField()
    menu_type_display = serializers.CharField(source='get_menu_type_display', read_only=True)
    
    class Meta:
        model = Menu
        fields = [
            'id', 'name', 'code', 'parent', 'children', 'menu_type',
            'menu_type_display', 'path', 'component', 'redirect', 'icon',
            'sort', 'visible', 'status', 'permission', 'meta',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_children(self, obj):
        children = obj.children.filter(is_deleted=False)
        if children.exists():
            return MenuSerializer(children, many=True).data
        return []


class MenuTreeSerializer(serializers.ModelSerializer):
    """
    菜单树形序列化器
    """
    
    children = serializers.SerializerMethodField()
    
    class Meta:
        model = Menu
        fields = [
            'id', 'name', 'code', 'parent_id', 'children', 'menu_type',
            'path', 'icon', 'sort', 'visible', 'status', 'permission'
        ]
    
    def get_children(self, obj):
        children = obj.children.filter(is_deleted=False, status=1)
        if children.exists():
            return MenuTreeSerializer(children, many=True).data
        return []


class MenuBriefSerializer(serializers.ModelSerializer):
    """
    菜单简要序列化器
    """
    
    class Meta:
        model = Menu
        fields = ['id', 'name', 'code', 'icon']


class RoleSerializer(serializers.ModelSerializer):
    """
    角色序列化器
    """
    
    data_scope_display = serializers.CharField(source='get_data_scope_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    
    class Meta:
        model = Role
        fields = [
            'id', 'name', 'code', 'description', 'status', 'status_display',
            'sort', 'data_scope', 'data_scope_display', 'tenant_id',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'tenant_id', 'created_at', 'updated_at']


class RoleCreateSerializer(serializers.ModelSerializer):
    """
    角色创建序列化器
    """
    
    menu_ids = serializers.ListField(
        child=serializers.IntegerField(),
        write_only=True,
        required=False,
        help_text='菜单ID列表'
    )
    dept_ids = serializers.ListField(
        child=serializers.IntegerField(),
        write_only=True,
        required=False,
        help_text='部门ID列表'
    )
    
    class Meta:
        model = Role
        fields = [
            'name', 'code', 'description', 'status', 'sort',
            'data_scope', 'menu_ids', 'dept_ids'
        ]
    
    def create(self, validated_data):
        menu_ids = validated_data.pop('menu_ids', [])
        dept_ids = validated_data.pop('dept_ids', [])
        
        role = super().create(validated_data)
        
        # 关联菜单
        if menu_ids:
            RoleMenu.objects.bulk_create([
                RoleMenu(role=role, menu_id=menu_id)
                for menu_id in menu_ids
            ])
        
        # 关联部门
        if dept_ids:
            RoleDept.objects.bulk_create([
                RoleDept(role=role, dept_id=dept_id)
                for dept_id in dept_ids
            ])
        
        return role


class RoleUpdateSerializer(serializers.ModelSerializer):
    """
    角色更新序列化器
    """
    
    menu_ids = serializers.ListField(
        child=serializers.IntegerField(),
        write_only=True,
        required=False,
        help_text='菜单ID列表'
    )
    dept_ids = serializers.ListField(
        child=serializers.IntegerField(),
        write_only=True,
        required=False,
        help_text='部门ID列表'
    )
    
    class Meta:
        model = Role
        fields = [
            'name', 'description', 'status', 'sort',
            'data_scope', 'menu_ids', 'dept_ids'
        ]
    
    def update(self, instance, validated_data):
        menu_ids = validated_data.pop('menu_ids', None)
        dept_ids = validated_data.pop('dept_ids', None)
        
        role = super().update(instance, validated_data)
        
        # 更新菜单关联
        if menu_ids is not None:
            RoleMenu.objects.filter(role=role).delete()
            if menu_ids:
                RoleMenu.objects.bulk_create([
                    RoleMenu(role=role, menu_id=menu_id)
                    for menu_id in menu_ids
                ])
        
        # 更新部门关联
        if dept_ids is not None:
            RoleDept.objects.filter(role=role).delete()
            if dept_ids:
                RoleDept.objects.bulk_create([
                    RoleDept(role=role, dept_id=dept_id)
                    for dept_id in dept_ids
                ])
        
        return role


class DepartmentSerializer(serializers.ModelSerializer):
    """
    部门序列化器
    """
    
    children = serializers.SerializerMethodField()
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    leader_name = serializers.CharField(source='leader.nickname', read_only=True, allow_null=True)
    
    class Meta:
        model = Department
        fields = [
            'id', 'name', 'code', 'parent', 'children', 'leader',
            'leader_name', 'phone', 'email', 'sort', 'status',
            'status_display', 'tenant_id', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'tenant_id', 'created_at', 'updated_at']
    
    def get_children(self, obj):
        children = obj.children.filter(is_deleted=False)
        if children.exists():
            return DepartmentSerializer(children, many=True).data
        return []


class DepartmentTreeSerializer(serializers.ModelSerializer):
    """
    部门树形序列化器
    """
    
    children = serializers.SerializerMethodField()
    
    class Meta:
        model = Department
        fields = [
            'id', 'name', 'code', 'parent_id', 'children',
            'leader_id', 'sort', 'status'
        ]
    
    def get_children(self, obj):
        children = obj.children.filter(is_deleted=False, status=1)
        if children.exists():
            return DepartmentTreeSerializer(children, many=True).data
        return []


class UserRoleSerializer(serializers.ModelSerializer):
    """
    用户角色序列化器
    """
    
    username = serializers.CharField(source='user.username', read_only=True)
    role_name = serializers.CharField(source='role.name', read_only=True)
    
    class Meta:
        model = UserRole
        fields = ['id', 'user', 'username', 'role', 'role_name']


class PermissionSerializer(serializers.ModelSerializer):
    """
    权限序列化器
    """
    
    permission_type_display = serializers.CharField(
        source='get_permission_type_display', read_only=True
    )
    menu_name = serializers.CharField(source='menu.name', read_only=True, allow_null=True)
    
    class Meta:
        model = Permission
        fields = [
            'id', 'name', 'code', 'permission_type', 'permission_type_display',
            'menu', 'menu_name', 'api_path', 'method', 'description',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class AssignRoleSerializer(serializers.Serializer):
    """
    分配角色序列化器
    """
    
    role_ids = serializers.ListField(
        child=serializers.IntegerField(),
        help_text='角色ID列表'
    )


class AssignMenuSerializer(serializers.Serializer):
    """
    分配菜单序列化器
    """
    
    menu_ids = serializers.ListField(
        child=serializers.IntegerField(),
        help_text='菜单ID列表'
    )