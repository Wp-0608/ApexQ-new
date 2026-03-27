"""
WeMirr Platform Django - RBAC 模块兼容视图
为前端 wemirr-platform-ui 提供兼容的 API 接口
"""
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.contrib.auth import get_user_model

from apps.rbac.models import Department, Position, Role, Menu
from apps.rbac.serializers import DepartmentTreeSerializer, RoleSerializer
from apps.core.utils import build_file_url

User = get_user_model()


class IamDeptTreeView(APIView):
    """
    兼容获取部门树接口
    GET /iam/dept/trees
    GET /iam/org/trees
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        departments = Department.objects.filter(
            is_deleted=False,
            status=1
        ).order_by('sort', 'id')

        # 构建树形结构
        tree = self._build_tree(departments)

        return Response(tree)

    def _build_tree(self, departments):
        """构建树形结构"""
        dept_dict = {d.id: self._dept_to_tree(d) for d in departments}  # type: ignore

        trees = []
        for dept in departments:
            node = dept_dict[dept.id]  # type: ignore
            if dept.parent_id and dept.parent_id in dept_dict:  # type: ignore
                parent = dept_dict[dept.parent_id]
                if 'children' not in parent:
                    parent['children'] = []
                parent['children'].append(node)
            else:
                trees.append(node)

        return trees

    def _dept_to_tree(self, dept):
        """将部门转换为树节点格式"""
        return {
            'id': dept.id,  # type: ignore
            'parentId': dept.parent_id,  # type: ignore
            'label': dept.name,
            'name': dept.name,
            'code': dept.code,
            'phone': dept.phone or '',
            'email': dept.email or '',
            'sort': dept.sort,
            'status': dept.status,
            'children': [],
        }


class IamOrgCreateView(APIView):
    """
    兼容机构创建接口
    POST /iam/org/create
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        data = request.data

        # 检查编码是否已存在
        if Department.objects.filter(code=data.get('code'), is_deleted=False).exists():
            return Response({
                'code': 400,
                'message': '部门编码已存在',
                'data': None,
                'timestamp': int(__import__('time').time() * 1000),
            }, status=400)

        # 创建部门
        dept = Department.objects.create(
            name=data.get('name'),
            code=data.get('code'),
            parent_id=data.get('parentId') or data.get('parent_id'),
            phone=data.get('phone', ''),
            email=data.get('email', ''),
            sort=data.get('sort', 0),
            status=data.get('status', 1),
            tenant_id=data.get('tenantId') or data.get('tenant_id', 1),
        )

        return Response({
            'code': 200,
            'message': '创建成功',
            'data': {
                'id': dept.id,  # type: ignore
                'name': dept.name,
                'code': dept.code,
            },
            'timestamp': int(__import__('time').time() * 1000),
        })


class IamOrgModifyView(APIView):
    """
    兼容机构更新接口
    PUT /iam/org/{id}/modify
    """
    permission_classes = [IsAuthenticated]

    def put(self, request, pk):
        try:
            dept = Department.objects.get(pk=pk, is_deleted=False)
        except Department.DoesNotExist:
            return Response({
                'code': 404,
                'message': '部门不存在',
                'data': None,
                'timestamp': int(__import__('time').time() * 1000),
            }, status=404)

        data = request.data

        # 更新字段
        if 'name' in data:
            dept.name = data['name']
        if 'code' in data:
            dept.code = data['code']
        if 'parentId' in data or 'parent_id' in data:
            dept.parent_id = data.get('parentId') or data.get('parent_id')  # type: ignore
        if 'phone' in data:
            dept.phone = data['phone']
        if 'email' in data:
            dept.email = data['email']
        if 'sort' in data:
            dept.sort = data['sort']
        if 'status' in data:
            dept.status = data['status']

        dept.save()

        return Response({
            'code': 200,
            'message': '更新成功',
            'data': {
                'id': dept.id,  # type: ignore
                'name': dept.name,
                'code': dept.code,
            },
            'timestamp': int(__import__('time').time() * 1000),
        })


class IamOrgDeleteView(APIView):
    """
    兼容机构删除接口
    DELETE /iam/org/{id}
    """
    permission_classes = [IsAuthenticated]

    def delete(self, request, pk):
        try:
            dept = Department.objects.get(pk=pk, is_deleted=False)
        except Department.DoesNotExist:
            return Response({
                'code': 404,
                'message': '部门不存在',
                'data': None,
                'timestamp': int(__import__('time').time() * 1000),
            }, status=404)

        # 检查是否有子部门
        if Department.objects.filter(parent_id=pk, is_deleted=False).exists():
            return Response({
                'code': 400,
                'message': '存在子部门，无法删除',
                'data': None,
                'timestamp': int(__import__('time').time() * 1000),
            }, status=400)

        # 软删除
        dept.is_deleted = True
        dept.save()

        return Response({
            'code': 200,
            'message': '删除成功',
            'data': None,
            'timestamp': int(__import__('time').time() * 1000),
        })


class IamUserPageView(APIView):
    """
    兼容用户分页列表接口
    POST /iam/users/page
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        from django.core.paginator import Paginator

        # 获取分页参数 - 支持多种参数名
        current = request.data.get('current') or request.data.get('pageNum', 1)
        size = request.data.get('size') or request.data.get('pageSize', 10)

        current = max(1, int(current))
        size = max(1, int(size))

        # 获取筛选参数
        username = request.data.get('username', '')
        nickname = request.data.get('nickname', '')
        mobile = request.data.get('mobile', '')
        status = request.data.get('status')

        # 构建查询
        queryset = User.objects.filter(is_deleted=False)

        if username:
            queryset = queryset.filter(username__icontains=username)
        if nickname:
            queryset = queryset.filter(nickname__icontains=nickname)
        if mobile:
            queryset = queryset.filter(phone__icontains=mobile)
        if status is not None:
            queryset = queryset.filter(is_active=(status == 1))

        # 排序
        sort_by = request.data.get('sortBy', '-created_at')
        queryset = queryset.order_by(sort_by)

        # 分页
        paginator = Paginator(queryset, size)
        page = paginator.get_page(current)

        # 构建返回数据
        items = []
        for user in page.object_list:
            items.append(self._user_to_dict(user, request))

        return Response({
            'code': 200,
            'message': 'success',
            'data': {
                'records': items,
                'total': paginator.count,
                'current': current,
                'size': size,
            },
            'timestamp': int(__import__('time').time() * 1000),
        })

    def _user_to_dict(self, user, request=None):
        """将用户对象转换为字典"""
        return {
            'id': user.id,  # type: ignore
            'username': user.username,
            'nickname': user.nickname or '',  # type: ignore
            'realName': user.real_name or '',  # type: ignore
            'email': user.email or '',
            'mobile': user.phone or '',  # type: ignore
            'avatar': build_file_url(user.avatar, request),  # type: ignore
            'sex': str(user.gender),  # type: ignore
            'status': user.is_active,
            'orgId': user.dept_id,  # type: ignore
            'tenantId': user.tenant_id,  # type: ignore
            'createdAt': user.created_at.isoformat() if user.created_at else '',
            'updatedAt': user.updated_at.isoformat() if user.updated_at else '',
        }

class IamUserDetailView(APIView):
    """
    兼容用户详情接口
    GET /iam/users/{id}
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            user = User.objects.get(pk=pk, is_deleted=False)
        except User.DoesNotExist:
            return Response({
                'code': 404,
                'message': '用户不存在',
                'data': None,
                'timestamp': int(__import__('time').time() * 1000),
            }, status=404)

        return Response({
            'code': 200,
            'message': 'success',
            'data': self._user_to_dict(user, request),
            'timestamp': int(__import__('time').time() * 1000),
        })

    def put(self, request, pk):
        """更新用户"""
        try:
            user = User.objects.get(pk=pk, is_deleted=False)
        except User.DoesNotExist:
            return Response({
                'code': 404,
                'message': '用户不存在',
                'data': None,
                'timestamp': int(__import__('time').time() * 1000),
            }, status=404)

        data = request.data

        # 更新字段
        if 'nickname' in data:
            user.nickname = data['nickname']  # type: ignore
        if 'realName' in data:
            user.real_name = data['realName']  # type: ignore
        if 'email' in data:
            user.email = data['email']
        if 'mobile' in data:
            user.phone = data['mobile']  # type: ignore
        if 'sex' in data:
            user.gender = int(data['sex'])  # type: ignore
        if 'status' in data:
            user.is_active = data['status']
        if 'orgId' in data:
            user.dept_id = data['orgId']  # type: ignore
        if 'avatar' in data:
            # avatar 是 URL 字符串，需要提取相对路径保存到 ImageField
            avatar_url = data['avatar']
            if avatar_url:
                # 提取相对路径 (例如: /media/user/avatars/xxx.png -> user/avatars/xxx.png)
                if '/media/' in avatar_url:
                    relative_path = avatar_url.split('/media/')[-1]
                    # 直接保存相对路径到 avatar 字段
                    user.avatar = relative_path  # type: ignore
                else:
                    # 如果是完整 URL 但没有 /media/，尝试提取文件名
                    user.avatar = avatar_url  # type: ignore
            else:
                # 清空头像
                user.avatar = ''  # type: ignore

        user.save()

        return Response({
            'code': 200,
            'message': '更新成功',
            'data': self._user_to_dict(user, request),
            'timestamp': int(__import__('time').time() * 1000),
        })

    def delete(self, request, pk):
        """删除用户（软删除）"""
        try:
            user = User.objects.get(pk=pk, is_deleted=False)  # type: ignore
        except User.DoesNotExist:
            return Response({
                'code': 404,
                'message': '用户不存在',
                'data': None,
                'timestamp': int(__import__('time').time() * 1000),
            }, status=404)

        user.is_deleted = True  # type: ignore
        user.save()

        return Response({
            'code': 200,
            'message': '删除成功',
            'data': None,
            'timestamp': int(__import__('time').time() * 1000),
        })

    def _user_to_dict(self, user, request=None):
        """将用户对象转换为字典"""
        return {
            'id': user.id,  # type: ignore
            'username': user.username,
            'nickname': user.nickname or '',  # type: ignore
            'realName': user.real_name or '',  # type: ignore
            'email': user.email or '',
            'mobile': user.phone or '',  # type: ignore
            'avatar': build_file_url(user.avatar, request),  # type: ignore
            'sex': str(user.gender),  # type: ignore
            'status': user.is_active,
            'orgId': user.dept_id,  # type: ignore
            'tenantId': user.tenant_id,  # type: ignore
            'createdAt': user.created_at.isoformat() if user.created_at else '',
            'updatedAt': user.updated_at.isoformat() if user.updated_at else '',
        }

class IamUserCreateView(APIView):
    """
    兼容用户创建接口
    POST /iam/users/create
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        data = request.data

        # 检查用户名是否已存在
        if User.objects.filter(username=data.get('username'), is_deleted=False).exists():
            return Response({
                'code': 400,
                'message': '用户名已存在',
                'data': None,
                'timestamp': int(__import__('time').time() * 1000),
            }, status=400)

        # 创建用户
        user = User.objects.create_user(
            username=data.get('username'),
            password=data.get('password'),
            nickname=data.get('nickname', ''),
            real_name=data.get('realName', ''),
            email=data.get('email', ''),
            phone=data.get('mobile', ''),
            gender=int(data.get('sex', 0)),
            is_active=data.get('status', True),
            dept_id=data.get('orgId'),
            tenant_id=data.get('tenantId', 1),
        )

        return Response({
            'code': 200,
            'message': '创建成功',
            'data': {
                'id': user.id,  # type: ignore
                'username': user.username,
            },
            'timestamp': int(__import__('time').time() * 1000),
        })


class IamUserResetPasswordView(APIView):
    """
    兼容用户重置密码接口
    PUT /iam/users/{id}/reset-password
    """
    permission_classes = [IsAuthenticated]

    def put(self, request, pk):
        try:
            user = User.objects.get(pk=pk, is_deleted=False)
        except User.DoesNotExist:
            return Response({
                'code': 404,
                'message': '用户不存在',
                'data': None,
                'timestamp': int(__import__('time').time() * 1000),
            }, status=404)

        # 重置密码为默认密码
        default_password = 'Abc@123456'
        user.set_password(default_password)
        user.save()

        return Response({
            'code': 200,
            'message': f'密码已重置为: {default_password}',
            'data': None,
            'timestamp': int(__import__('time').time() * 1000),
        })


class IamRolePageView(APIView):
    """
    兼容角色分页列表接口
    POST /iam/roles/page
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        from django.core.paginator import Paginator

        # 获取分页参数 - 支持多种参数名
        current = request.data.get('current') or request.data.get('pageNum', 1)
        size = request.data.get('size') or request.data.get('pageSize', 10)
        
        current = max(1, int(current))
        size = max(1, int(size))

        # 获取筛选参数
        name = request.data.get('name', '')
        code = request.data.get('code', '')
        status = request.data.get('status')

        # 构建查询
        queryset = Role.objects.filter(is_deleted=False)

        if name:
            queryset = queryset.filter(name__icontains=name)
        if code:
            queryset = queryset.filter(code__icontains=code)
        if status is not None:
            queryset = queryset.filter(status=status)

        # 排序
        sort_by = request.data.get('sortBy', 'sort')
        queryset = queryset.order_by(sort_by)

        # 分页
        paginator = Paginator(queryset, size)
        page = paginator.get_page(current)

        # 构建返回数据
        items = []
        for role in page.object_list:
            items.append({
                'id': role.id,
                'name': role.name,
                'code': role.code,
                'description': role.description or '',
                'status': role.status == 1,
                'sort': role.sort,
                'dataScope': role.data_scope,
                'tenantId': role.tenant_id,
                'readonly': role.code in ['PLATFORM-ADMIN', 'TENANT-ADMIN'],
                'createdAt': role.created_at.isoformat() if role.created_at else '',
                'updatedAt': role.updated_at.isoformat() if role.updated_at else '',
            })

        return Response({
            'code': 200,
            'message': 'success',
            'data': {
                'records': items,
                'total': paginator.count,
                'current': current,
                'size': size,
            },
            'timestamp': int(__import__('time').time() * 1000),
        })


class IamRoleDetailView(APIView):
    """
    兼容角色详情接口
    GET /iam/roles/{id}
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            role = Role.objects.get(pk=pk, is_deleted=False)
        except Role.DoesNotExist:
            return Response({
                'code': 404,
                'message': '角色不存在',
                'data': None,
                'timestamp': int(__import__('time').time() * 1000),
            }, status=404)

        return Response({
            'code': 200,
            'message': 'success',
            'data': {
                'id': role.id,  # type: ignore
                'name': role.name,
                'code': role.code,
                'description': role.description or '',
                'status': role.status == 1,
                'sort': role.sort,
                'dataScope': role.data_scope,  # type: ignore
                'tenantId': role.tenant_id,  # type: ignore
                'readonly': role.code in ['PLATFORM-ADMIN', 'TENANT-ADMIN'],
                'createdAt': role.created_at.isoformat() if role.created_at else '',
                'updatedAt': role.updated_at.isoformat() if role.updated_at else '',
            },
            'timestamp': int(__import__('time').time() * 1000),
        })


class IamRoleUsersView(APIView):
    """
    获取角色的用户列表
    GET /iam/roles/{id}/users
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            role = Role.objects.get(pk=pk, is_deleted=False)
        except Role.DoesNotExist:
            return Response({
                'code': 404,
                'message': '角色不存在',
                'data': None,
            }, status=404)

        from apps.rbac.models import UserRole
        
        # 获取所有用户列表
        all_users = User.objects.filter(is_deleted=False).order_by('id')  # type: ignore
        user_role_details = []
        for user in all_users:
            user_role_details.append({
                'id': user.id,  # type: ignore
                'key': str(user.id),  # type: ignore
                'title': user.nickname or user.username,  # type: ignore
                'username': user.username,
                'nickname': user.nickname or '',  # type: ignore
                'realName': user.real_name or '',  # type: ignore
                'email': user.email or '',
                'mobile': user.phone or '',  # type: ignore
                'avatar': build_file_url(user.avatar, request),  # type: ignore
                'status': user.is_active,
            })
        
        # 获取角色已关联的用户ID列表
        user_roles = UserRole.objects.filter(role=role, is_deleted=False).values_list('user_id', flat=True)
        origin_target_keys = [str(uid) for uid in user_roles]

        return Response({
            'userRoleDetails': user_role_details,
            'originTargetKeys': origin_target_keys,
        })


class IamRoleAssignUsersView(APIView):
    """
    分配用户到角色
    PUT /iam/roles/{id}/assign-users
    """
    permission_classes = [IsAuthenticated]

    def put(self, request, pk):
        try:
            role = Role.objects.get(pk=pk, is_deleted=False)
        except Role.DoesNotExist:
            return Response({
                'code': 404,
                'message': '角色不存在',
                'data': None,
            }, status=404)

        from apps.rbac.models import UserRole
        
        # 获取要分配的用户ID列表（支持 userIdList 和 userIds 两种参数名）
        user_ids = request.data.get('userIdList', []) or request.data.get('userIds', [])
        
        # 先删除该角色的所有用户关联
        UserRole.objects.filter(role=role).update(is_deleted=True)
        
        # 创建新的用户角色关联
        for user_id in user_ids:
            try:
                # user_id 可能是字符串，转换为整数
                if isinstance(user_id, str):
                    user_id = int(user_id)
                user = User.objects.get(id=user_id, is_deleted=False)
                UserRole.objects.update_or_create(
                    user=user,
                    role=role,
                    defaults={'is_deleted': False}
                )
            except (User.DoesNotExist, ValueError):
                pass

        return Response({
            'code': 200,
            'message': '分配成功',
            'data': None,
        })


class IamRolePermissionsView(APIView):
    """
    获取角色的权限列表
    GET /iam/roles/{id}/permissions
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            role = Role.objects.get(pk=pk, is_deleted=False)
        except Role.DoesNotExist:
            return Response({
                'code': 404,
                'message': '角色不存在',
                'data': None,
            }, status=404)

        try:
            from apps.rbac.models import RoleMenu

            # 获取角色关联的菜单ID列表
            role_menus = RoleMenu.objects.filter(role=role, is_deleted=False).values_list('menu_id', flat=True)

            # 区分菜单和按钮
            menus = Menu.objects.filter(id__in=role_menus, is_deleted=False)
            menu_id_list = []
            button_id_list = []

            for menu in menus:
                if menu.menu_type == 2:  # 按钮类型
                    button_id_list.append(menu.id)  # type: ignore
                else:  # 菜单/目录类型
                    menu_id_list.append(menu.id)  # type: ignore

            return Response({
                'menuIdList': list(menu_id_list),
                'buttonIdList': list(button_id_list),
            })
        except Exception as e:
            import traceback
            traceback.print_exc()
            return Response({
                'code': 500,
                'message': str(e),
                'data': None,
            }, status=500)


class IamRoleAssignResourcesView(APIView):
    """
    分配资源到角色
    PUT /iam/roles/{id}/assign-resources
    """
    permission_classes = [IsAuthenticated]

    def put(self, request, pk):
        try:
            role = Role.objects.get(pk=pk, is_deleted=False)
        except Role.DoesNotExist:
            return Response({
                'code': 404,
                'message': '角色不存在',
                'data': None,
            }, status=404)

        from apps.rbac.models import RoleMenu
        
        # 获取要分配的菜单ID列表（支持 resIdList 和 menuIds 两种参数名）
        menu_ids = request.data.get('resIdList', []) or request.data.get('menuIds', [])
        
        # 先删除该角色的所有菜单关联
        RoleMenu.objects.filter(role=role).update(is_deleted=True)
        
        # 创建新的角色菜单关联
        for menu_id in menu_ids:
            try:
                # menu_id 可能是字符串，转换为整数
                if isinstance(menu_id, str):
                    menu_id = int(menu_id)
                menu = Menu.objects.get(id=menu_id, is_deleted=False)
                RoleMenu.objects.update_or_create(
                    role=role,
                    menu=menu,
                    defaults={'is_deleted': False}
                )
            except (Menu.DoesNotExist, ValueError):
                pass

        return Response({
            'code': 200,
            'message': '分配成功',
            'data': None,
        })


# ==================== 岗位管理接口 ====================

class IamPositionPageView(APIView):
    """
    兼容岗位分页列表接口
    GET /iam/positions/page
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        from django.core.paginator import Paginator

        # 获取分页参数
        current = int(request.query_params.get('current', 1))
        size = int(request.query_params.get('size', 10))

        # 获取筛选参数
        title = request.query_params.get('title', '')
        status = request.query_params.get('status')
        org_id = request.query_params.get('orgId')

        # 构建查询
        queryset = Position.objects.filter(is_deleted=False)

        if title:
            queryset = queryset.filter(title__icontains=title)
        if status is not None:
            queryset = queryset.filter(status=int(status))
        if org_id:
            queryset = queryset.filter(org_id=org_id)

        # 排序
        queryset = queryset.order_by('sequence', 'id')

        # 分页
        paginator = Paginator(queryset, size)
        page = paginator.get_page(current)

        # 构建返回数据
        items = []
        for pos in page.object_list:
            items.append({
                'id': pos.id,
                'title': pos.title,
                'code': pos.code,
                'orgId': pos.org_id,
                'sequence': pos.sequence,
                'status': pos.status == 1,
                'description': pos.description or '',
                'createdAt': pos.created_at.isoformat() if pos.created_at else '',
                'updatedAt': pos.updated_at.isoformat() if pos.updated_at else '',
            })

        return Response({
            'records': items,
            'total': paginator.count,
            'current': current,
            'size': size,
        })


class IamPositionListView(APIView):
    """
    兼容岗位列表接口
    GET /iam/positions/list
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        org_id = request.query_params.get('orgId')

        queryset = Position.objects.filter(is_deleted=False, status=1)

        if org_id:
            queryset = queryset.filter(org_id=org_id)

        queryset = queryset.order_by('sequence', 'id')

        items = []
        for pos in queryset:
            items.append({
                'id': pos.id,  # type: ignore
                'title': pos.title,
                'code': pos.code,
            })

        return Response(items)


class IamPositionCreateView(APIView):
    """
    兼容岗位创建接口
    POST /iam/positions/create
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        data = request.data

        pos = Position.objects.create(
            title=data.get('title'),
            code=data.get('code', ''),
            org_id=data.get('orgId'),
            sequence=data.get('sequence', 0),
            status=1 if data.get('status', True) else 0,
            description=data.get('description', ''),
            tenant_id=data.get('tenantId', 1),
        )

        return Response({
            'code': 200,
            'message': '创建成功',
            'data': {
                'id': pos.id,  # type: ignore
                'title': pos.title,
            },
            'timestamp': int(__import__('time').time() * 1000),
        })


class IamPositionModifyView(APIView):
    """
    兼容岗位更新接口
    PUT /iam/positions/{id}/modify
    """
    permission_classes = [IsAuthenticated]

    def put(self, request, pk):
        try:
            pos = Position.objects.get(pk=pk, is_deleted=False)
        except Position.DoesNotExist:
            return Response({
                'code': 404,
                'message': '岗位不存在',
                'data': None,
                'timestamp': int(__import__('time').time() * 1000),
            }, status=404)

        data = request.data

        if 'title' in data:
            pos.title = data['title']
        if 'code' in data:
            pos.code = data['code']
        if 'orgId' in data:
            pos.org_id = data['orgId']
        if 'sequence' in data:
            pos.sequence = data['sequence']
        if 'status' in data:
            pos.status = 1 if data['status'] else 0
        if 'description' in data:
            pos.description = data['description']

        pos.save()

        return Response({
            'code': 200,
            'message': '更新成功',
            'data': {
                'id': pos.id,  # type: ignore
                'title': pos.title,
            },
            'timestamp': int(__import__('time').time() * 1000),
        })


class IamPositionDeleteView(APIView):
    """
    兼容岗位删除接口
    DELETE /iam/positions/{id}
    """
    permission_classes = [IsAuthenticated]

    def delete(self, request, pk):
        try:
            pos = Position.objects.get(pk=pk, is_deleted=False)
        except Position.DoesNotExist:
            return Response({
                'code': 404,
                'message': '岗位不存在',
                'data': None,
                'timestamp': int(__import__('time').time() * 1000),
            }, status=404)

        pos.is_deleted = True
        pos.save()

        return Response({
            'code': 200,
            'message': '删除成功',
            'data': None,
            'timestamp': int(__import__('time').time() * 1000),
        })