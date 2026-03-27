"""
WeMirr Platform Django - RBAC 视图
"""
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Q

from apps.core.views import BaseViewSet, TenantAwareViewSet
from apps.core.exceptions import BusinessException
from apps.rbac.models import (
    Menu, Role, Department, UserRole, RoleMenu, RoleDept, Permission
)
from apps.rbac.serializers import (
    MenuSerializer, MenuTreeSerializer, MenuBriefSerializer,
    RoleSerializer, RoleCreateSerializer, RoleUpdateSerializer,
    DepartmentSerializer, DepartmentTreeSerializer,
    UserRoleSerializer, PermissionSerializer,
    AssignRoleSerializer, AssignMenuSerializer,
)


class MenuViewSet(BaseViewSet):
    """
    菜单管理视图集
    """
    
    queryset = Menu.objects.all()
    serializer_class = MenuSerializer
    filterset_fields = ['name', 'code', 'menu_type', 'status', 'parent']
    search_fields = ['name', 'code']
    
    def get_serializer_class(self):  # type: ignore
        if self.action == 'tree':
            return MenuTreeSerializer
        elif self.action == 'brief':
            return MenuBriefSerializer
        return MenuSerializer
    
    @action(detail=False, methods=['get'])
    def tree(self, request):
        """获取菜单树"""
        queryset = self.filter_queryset(self.get_queryset())
        
        # 只获取顶级菜单
        root_menus = queryset.filter(parent__isnull=True)
        
        serializer = self.get_serializer(root_menus, many=True)
        
        return Response({
            'code': status.HTTP_200_OK,
            'message': 'success',
            'data': serializer.data
        })
    
    @action(detail=False, methods=['get'])
    def brief(self, request):
        """获取菜单简要列表"""
        queryset = self.filter_queryset(self.get_queryset())
        serializer = self.get_serializer(queryset, many=True)
        
        return Response({
            'code': status.HTTP_200_OK,
            'message': 'success',
            'data': serializer.data
        })
    
    @action(detail=True, methods=['get'])
    def roles(self, request, pk=None):
        """获取菜单关联的角色"""
        menu = self.get_object()
        role_ids = RoleMenu.objects.filter(menu=menu).values_list('role_id', flat=True)
        roles = Role.objects.filter(id__in=role_ids)
        
        return Response({
            'code': status.HTTP_200_OK,
            'message': 'success',
            'data': RoleSerializer(roles, many=True).data
        })


class RoleViewSet(TenantAwareViewSet):
    """
    角色管理视图集
    """
    
    queryset = Role.objects.all()
    serializer_class = RoleSerializer
    filterset_fields = ['name', 'code', 'status']
    search_fields = ['name', 'code', 'description']
    
    def get_serializer_class(self):  # type: ignore
        if self.action == 'create':
            return RoleCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return RoleUpdateSerializer
        return RoleSerializer
    
    @action(detail=True, methods=['get'])
    def menus(self, request, pk=None):
        """获取角色的菜单"""
        role = self.get_object()
        menu_ids = RoleMenu.objects.filter(role=role).values_list('menu_id', flat=True)
        menus = Menu.objects.filter(id__in=menu_ids)
        
        return Response({
            'code': status.HTTP_200_OK,
            'message': 'success',
            'data': MenuSerializer(menus, many=True).data
        })
    
    @action(detail=True, methods=['post'])
    def assign_menus(self, request, pk=None):
        """分配菜单"""
        role = self.get_object()
        serializer = AssignMenuSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        menu_ids = serializer.validated_data['menu_ids']
        
        # 删除原有菜单关联
        RoleMenu.objects.filter(role=role).delete()
        
        # 创建新的菜单关联
        if menu_ids:
            RoleMenu.objects.bulk_create([
                RoleMenu(role=role, menu_id=menu_id)
                for menu_id in menu_ids
            ])
        
        return Response({
            'code': status.HTTP_200_OK,
            'message': '菜单分配成功',
            'data': None
        })
    
    @action(detail=True, methods=['get'])
    def depts(self, request, pk=None):
        """获取角色的部门"""
        role = self.get_object()
        dept_ids = RoleDept.objects.filter(role=role).values_list('dept_id', flat=True)
        depts = Department.objects.filter(id__in=dept_ids)
        
        return Response({
            'code': status.HTTP_200_OK,
            'message': 'success',
            'data': DepartmentSerializer(depts, many=True).data
        })
    
    @action(detail=True, methods=['post'])
    def assign_depts(self, request, pk=None):
        """分配部门"""
        role = self.get_object()
        dept_ids = request.data.get('dept_ids', [])
        
        # 删除原有部门关联
        RoleDept.objects.filter(role=role).delete()
        
        # 创建新的部门关联
        if dept_ids:
            RoleDept.objects.bulk_create([
                RoleDept(role=role, dept_id=dept_id)
                for dept_id in dept_ids
            ])
        
        return Response({
            'code': status.HTTP_200_OK,
            'message': '部门分配成功',
            'data': None
        })
    
    @action(detail=True, methods=['get'])
    def users(self, request, pk=None):
        """获取角色的用户"""
        role = self.get_object()
        from django.contrib.auth import get_user_model
        User = get_user_model()
        
        user_ids = UserRole.objects.filter(role=role).values_list('user_id', flat=True)
        users = User.objects.filter(id__in=user_ids)
        
        from apps.users.serializers import UserBriefSerializer
        return Response({
            'code': status.HTTP_200_OK,
            'message': 'success',
            'data': UserBriefSerializer(users, many=True).data
        })


class DepartmentViewSet(TenantAwareViewSet):
    """
    部门管理视图集
    """
    
    queryset = Department.objects.all()
    serializer_class = DepartmentSerializer
    filterset_fields = ['name', 'code', 'status', 'parent']
    search_fields = ['name', 'code', 'leader__nickname']
    
    def get_serializer_class(self):  # type: ignore
        if self.action == 'tree':
            return DepartmentTreeSerializer
        return DepartmentSerializer
    
    @action(detail=False, methods=['get'])
    def tree(self, request):
        """获取部门树"""
        queryset = self.filter_queryset(self.get_queryset())
        
        # 只获取顶级部门
        root_depts = queryset.filter(parent__isnull=True)
        
        serializer = self.get_serializer(root_depts, many=True)
        
        return Response({
            'code': status.HTTP_200_OK,
            'message': 'success',
            'data': serializer.data
        })
    
    @action(detail=True, methods=['get'])
    def users(self, request, pk=None):
        """获取部门的用户"""
        dept = self.get_object()
        from django.contrib.auth import get_user_model
        User = get_user_model()
        
        users = User.objects.filter(dept_id=dept.id)
        
        from apps.users.serializers import UserSerializer
        return Response({
            'code': status.HTTP_200_OK,
            'message': 'success',
            'data': UserSerializer(users, many=True).data
        })


class UserRoleViewSet(BaseViewSet):
    """
    用户角色关联视图集
    """
    
    queryset = UserRole.objects.all()
    serializer_class = UserRoleSerializer
    filterset_fields = ['user', 'role']
    
    @action(detail=False, methods=['post'])
    def assign_roles(self, request):
        """为用户分配角色"""
        user_id = request.data.get('user_id')
        role_ids = request.data.get('role_ids', [])
        
        if not user_id:
            raise BusinessException('请提供用户ID')
        
        from django.contrib.auth import get_user_model
        User = get_user_model()
        
        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            raise BusinessException('用户不存在')
        
        # 删除原有角色关联
        UserRole.objects.filter(user=user).delete()
        
        # 创建新的角色关联
        if role_ids:
            UserRole.objects.bulk_create([
                UserRole(user=user, role_id=role_id)
                for role_id in role_ids
            ])
        
        return Response({
            'code': status.HTTP_200_OK,
            'message': '角色分配成功',
            'data': None
        })


class PermissionViewSet(BaseViewSet):
    """
    权限管理视图集
    """
    
    queryset = Permission.objects.all()
    serializer_class = PermissionSerializer
    filterset_fields = ['name', 'code', 'permission_type', 'menu']
    search_fields = ['name', 'code', 'api_path']