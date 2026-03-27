"""
WeMirr Platform Django - RBAC 模型
角色、权限、菜单、部门等
"""
from django.db import models
from django.contrib.auth import get_user_model
from apps.core.models import BaseModel, TenantAwareModel

User = get_user_model()


class Menu(BaseModel):
    """
    菜单模型
    支持多级菜单结构
    """
    
    # 基本信息
    name = models.CharField(
        max_length=50,
        verbose_name='菜单名称'
    )
    code = models.CharField(
        max_length=100,
        unique=True,
        verbose_name='菜单编码',
        help_text='唯一标识，如: user:manage'
    )
    
    # 层级结构
    parent = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='children',
        verbose_name='父级菜单'
    )
    
    # 菜单类型
    menu_type = models.IntegerField(
        choices=[
            (0, '目录'),
            (1, '菜单'),
            (2, '按钮'),
        ],
        default=1,
        verbose_name='菜单类型'
    )
    
    # 路由信息
    path = models.CharField(
        max_length=200,
        null=True,
        blank=True,
        verbose_name='路由路径'
    )
    component = models.CharField(
        max_length=200,
        null=True,
        blank=True,
        verbose_name='组件路径'
    )
    redirect = models.CharField(
        max_length=200,
        null=True,
        blank=True,
        verbose_name='重定向路径'
    )
    
    # 图标与样式
    icon = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        verbose_name='图标'
    )
    
    # 排序
    sort = models.IntegerField(
        default=0,
        verbose_name='排序',
        help_text='数字越小越靠前'
    )
    
    # 状态
    visible = models.BooleanField(
        default=True,
        verbose_name='是否可见'
    )
    status = models.IntegerField(
        choices=[
            (0, '禁用'),
            (1, '启用'),
        ],
        default=1,
        verbose_name='状态'
    )
    
    # 权限标识
    permission = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        verbose_name='权限标识',
        help_text='如: user:list, user:create'
    )
    
    # 扩展信息
    meta = models.JSONField(
        default=dict,
        verbose_name='元数据',
        help_text='前端扩展字段'
    )
    
    class Meta(BaseModel.Meta):
        db_table = 'sys_menu'
        verbose_name = '菜单'
        verbose_name_plural = verbose_name
        ordering = ['sort', 'id']
    
    def __str__(self):
        return self.name
    
    @property
    def is_directory(self):
        return self.menu_type == 0
    
    @property
    def is_menu(self):
        return self.menu_type == 1
    
    @property
    def is_button(self):
        return self.menu_type == 2


class Role(BaseModel):
    """
    角色模型
    支持全局角色和租户角色
    """

    # 基本信息
    name = models.CharField(
        max_length=50,
        verbose_name='角色名称'
    )
    code = models.CharField(
        max_length=50,
        verbose_name='角色编码',
        help_text='如: admin, user, guest'
    )

    # 租户ID (null 表示全局角色)
    tenant_id = models.BigIntegerField(
        null=True,
        blank=True,
        verbose_name='租户ID',
        help_text='所属租户ID，null表示全局角色'
    )

    # 描述
    description = models.CharField(
        max_length=200,
        null=True,
        blank=True,
        verbose_name='描述'
    )

    # 状态
    status = models.IntegerField(
        choices=[
            (0, '禁用'),
            (1, '启用'),
        ],
        default=1,
        verbose_name='状态'
    )

    # 排序
    sort = models.IntegerField(
        default=0,
        verbose_name='排序'
    )

    # 数据权限范围
    data_scope = models.IntegerField(
        choices=[
            (1, '全部数据权限'),
            (2, '自定义数据权限'),
            (3, '本部门数据权限'),
            (4, '本部门及以下数据权限'),
            (5, '仅本人数据权限'),
        ],
        default=1,
        verbose_name='数据权限范围'
    )

    class Meta(BaseModel.Meta):
        db_table = 'sys_role'
        verbose_name = '角色'
        verbose_name_plural = verbose_name
        ordering = ['sort', 'id']
        unique_together = ['tenant_id', 'code']
    
    def __str__(self):
        return self.name


class Department(BaseModel):
    """
    部门模型
    支持多级部门结构
    """

    # 基本信息
    name = models.CharField(
        max_length=50,
        verbose_name='部门名称'
    )
    code = models.CharField(
        max_length=50,
        verbose_name='部门编码'
    )

    # 租户ID (null 表示全局部门)
    tenant_id = models.BigIntegerField(
        null=True,
        blank=True,
        verbose_name='租户ID',
        help_text='所属租户ID，null表示全局部门'
    )

    # 层级结构
    parent = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='children',
        verbose_name='父级部门'
    )

    # 负责人
    leader = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='leading_depts',
        verbose_name='负责人'
    )

    # 联系方式
    phone = models.CharField(
        max_length=20,
        null=True,
        blank=True,
        verbose_name='联系电话'
    )
    email = models.EmailField(
        null=True,
        blank=True,
        verbose_name='邮箱'
    )

    # 排序
    sort = models.IntegerField(
        default=0,
        verbose_name='排序'
    )

    # 状态
    status = models.IntegerField(
        choices=[
            (0, '禁用'),
            (1, '启用'),
        ],
        default=1,
        verbose_name='状态'
    )
    
    class Meta(BaseModel.Meta):
        db_table = 'sys_dept'
        verbose_name = '部门'
        verbose_name_plural = verbose_name
        ordering = ['sort', 'id']
        unique_together = ['tenant_id', 'code']
    
    def __str__(self):
        return self.name


class Position(BaseModel):
    """
    岗位模型
    """

    # 基本信息
    title = models.CharField(
        max_length=50,
        verbose_name='岗位名称'
    )
    code = models.CharField(
        max_length=50,
        verbose_name='岗位编码'
    )

    # 租户ID
    tenant_id = models.BigIntegerField(
        null=True,
        blank=True,
        verbose_name='租户ID'
    )

    # 所属组织
    org_id = models.BigIntegerField(
        null=True,
        blank=True,
        verbose_name='组织ID'
    )

    # 排序
    sequence = models.IntegerField(
        default=0,
        verbose_name='排序'
    )

    # 状态
    status = models.IntegerField(
        choices=[
            (0, '禁用'),
            (1, '启用'),
        ],
        default=1,
        verbose_name='状态'
    )

    # 描述
    description = models.CharField(
        max_length=200,
        null=True,
        blank=True,
        verbose_name='描述'
    )

    class Meta(BaseModel.Meta):
        db_table = 'sys_position'
        verbose_name = '岗位'
        verbose_name_plural = verbose_name
        ordering = ['sequence', 'id']

    def __str__(self):
        return self.title


class UserRole(BaseModel):
    """
    用户角色关联
    """
    
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='user_roles',
        verbose_name='用户'
    )
    role = models.ForeignKey(
        Role,
        on_delete=models.CASCADE,
        related_name='role_users',
        verbose_name='角色'
    )
    
    class Meta(BaseModel.Meta):
        db_table = 'sys_user_role'
        verbose_name = '用户角色'
        verbose_name_plural = verbose_name
        unique_together = ['user', 'role']
    
    def __str__(self):
        return f'{self.user.username} - {self.role.name}'


class RoleMenu(BaseModel):
    """
    角色菜单关联
    """
    
    role = models.ForeignKey(
        Role,
        on_delete=models.CASCADE,
        related_name='role_menus',
        verbose_name='角色'
    )
    menu = models.ForeignKey(
        Menu,
        on_delete=models.CASCADE,
        related_name='menu_roles',
        verbose_name='菜单'
    )
    
    class Meta(BaseModel.Meta):
        db_table = 'sys_role_menu'
        verbose_name = '角色菜单'
        verbose_name_plural = verbose_name
        unique_together = ['role', 'menu']
    
    def __str__(self):
        return f'{self.role.name} - {self.menu.name}'


class RoleDept(BaseModel):
    """
    角色部门关联（数据权限）
    """
    
    role = models.ForeignKey(
        Role,
        on_delete=models.CASCADE,
        related_name='role_depts',
        verbose_name='角色'
    )
    dept = models.ForeignKey(
        Department,
        on_delete=models.CASCADE,
        related_name='dept_roles',
        verbose_name='部门'
    )
    
    class Meta(BaseModel.Meta):
        db_table = 'sys_role_dept'
        verbose_name = '角色部门'
        verbose_name_plural = verbose_name
        unique_together = ['role', 'dept']
    
    def __str__(self):
        return f'{self.role.name} - {self.dept.name}'


class Permission(BaseModel):
    """
    权限模型
    细粒度权限控制
    """
    
    # 基本信息
    name = models.CharField(
        max_length=50,
        verbose_name='权限名称'
    )
    code = models.CharField(
        max_length=100,
        unique=True,
        verbose_name='权限编码',
        help_text='如: user:create, user:update'
    )
    
    # 权限类型
    permission_type = models.CharField(
        max_length=20,
        choices=[
            ('api', 'API权限'),
            ('menu', '菜单权限'),
            ('button', '按钮权限'),
            ('data', '数据权限'),
        ],
        default='api',
        verbose_name='权限类型'
    )
    
    # 关联菜单
    menu = models.ForeignKey(
        Menu,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='permissions',
        verbose_name='关联菜单'
    )
    
    # API 路径
    api_path = models.CharField(
        max_length=200,
        null=True,
        blank=True,
        verbose_name='API路径',
        help_text='如: /api/users/*'
    )
    
    # HTTP 方法
    method = models.CharField(
        max_length=10,
        null=True,
        blank=True,
        verbose_name='HTTP方法',
        help_text='GET, POST, PUT, DELETE, *'
    )
    
    # 描述
    description = models.CharField(
        max_length=200,
        null=True,
        blank=True,
        verbose_name='描述'
    )
    
    class Meta(BaseModel.Meta):
        db_table = 'sys_permission'
        verbose_name = '权限'
        verbose_name_plural = verbose_name
        ordering = ['code']
    
    def __str__(self):
        return self.name


class RolePermission(BaseModel):
    """
    角色权限关联
    """
    
    role = models.ForeignKey(
        Role,
        on_delete=models.CASCADE,
        related_name='role_permissions',
        verbose_name='角色'
    )
    permission = models.ForeignKey(
        Permission,
        on_delete=models.CASCADE,
        related_name='permission_roles',
        verbose_name='权限'
    )
    
    class Meta(BaseModel.Meta):
        db_table = 'sys_role_permission'
        verbose_name = '角色权限'
        verbose_name_plural = verbose_name
        unique_together = ['role', 'permission']
    
    def __str__(self):
        return f'{self.role.name} - {self.permission.name}'