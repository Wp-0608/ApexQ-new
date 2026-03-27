"""
WeMirr Platform Django - 用户模块兼容视图
为前端 wemirr-platform-ui 提供兼容的 API 接口
"""
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import get_user_model
from django.utils import timezone

from apps.core.exceptions import BusinessException
from apps.core.utils import build_file_url
from apps.users.serializers import UserSerializer, LoginSerializer
from apps.rbac.models import Menu, Role, Department
from apps.rbac.serializers import MenuTreeSerializer
from apps.system.models import SystemConfig
from apps.users.captcha import captcha_generator

User = get_user_model()


def get_client_ip(request) -> str:
    """获取客户端 IP"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        return x_forwarded_for.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR', 'unknown')


class IamTokenLoginView(APIView):
    """
    兼容登录接口
    POST /iam/token/login
    """
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        username = serializer.validated_data.get('username')  # type: ignore
        password = serializer.validated_data.get('password')  # type: ignore

        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist:
            raise BusinessException(code=401, message='用户名或密码错误')

        if not user.check_password(password or ''):
            raise BusinessException(code=401, message='用户名或密码错误')

        if not user.is_active:
            raise BusinessException(code=401, message='账号已被禁用')

        # 生成 Token
        refresh = RefreshToken.for_user(user)

        # 更新登录信息
        user.last_login = timezone.now()
        user.last_login_ip = get_client_ip(request)  # type: ignore
        user.save(update_fields=['last_login', 'last_login_ip'])  # type: ignore

        # 返回前端期望的格式
        return Response({
            'code': 200,
            'message': '登录成功',
            'data': {
                'accessToken': str(refresh.access_token),
                'refresh': str(refresh),
            },
            'timestamp': int(timezone.now().timestamp() * 1000),
        })


class IamTokenLogoutView(APIView):
    """
    兼容登出接口
    DELETE /iam/token/logout
    允许匿名访问，因为 token 可能已过期
    """
    permission_classes = [AllowAny]

    def delete(self, request):
        # JWT 无状态，登出只需前端清除 token
        return Response({
            'code': 200,
            'message': '登出成功',
            'data': None,
            'timestamp': int(timezone.now().timestamp() * 1000),
        })


class IamTokenUserinfoView(APIView):
    """
    兼容获取用户信息接口
    GET /iam/token/userinfo
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user

        # 获取用户角色
        roles = []
        role_details = []
        if hasattr(user, 'user_roles'):
            user_roles = user.user_roles.filter(is_deleted=False).select_related('role')
            for ur in user_roles:
                if ur.role:
                    roles.append(ur.role.code)
                    role_details.append({
                        'id': ur.role.id,
                        'code': ur.role.code,
                        'name': ur.role.name,
                        'description': ur.role.description or '',
                    })

        # 获取用户部门
        dept_name = None
        dept_id = user.dept_id
        if user.dept_id:
            try:
                dept = Department.objects.get(id=user.dept_id)
                dept_name = dept.name
            except Department.DoesNotExist:
                pass

        # 获取租户信息
        tenant_info = None
        if user.tenant_id:
            try:
                from apps.tenants.models import Tenant
                tenant = Tenant.objects.get(id=user.tenant_id)
                tenant_info = {
                    'id': tenant.id,  # type: ignore
                    'code': tenant.code,
                    'name': tenant.name,
                    'contactName': tenant.contact_name or '',
                    'contactPhone': tenant.contact_phone or '',
                }
            except Exception:
                pass

        # 获取用户权限列表
        permissions = []
        if user.is_superuser:
            permissions = list(
                Menu.objects.filter(
                    is_deleted=False,
                    status=1,
                    permission__isnull=False
                ).exclude(permission='').values_list('permission', flat=True)
            )
        else:
            from apps.rbac.models import UserRole, RoleMenu
            user_role_ids = UserRole.objects.filter(
                user=user,
                is_deleted=False
            ).values_list('role_id', flat=True)

            menu_ids = RoleMenu.objects.filter(
                role_id__in=user_role_ids,
                is_deleted=False
            ).values_list('menu_id', flat=True)

            permissions = list(
                Menu.objects.filter(
                    id__in=menu_ids,
                    is_deleted=False,
                    status=1,
                    permission__isnull=False
                ).exclude(permission='').values_list('permission', flat=True)
            )

        # 返回前端期望的格式
        return Response({
            'code': 200,
            'message': 'success',
            'data': {
                'userId': user.id,
                'username': user.username,
                'realName': user.real_name or user.nickname or user.username,
                'nickname': user.nickname or user.real_name or user.username,
                'avatar': build_file_url(user.avatar, request),
                'roles': roles,
                'roleDetails': role_details,
                'permissions': permissions,
                'deptId': dept_id,
                'deptName': dept_name,
                'email': user.email,
                'phone': user.phone,
                'mobile': user.phone,
                'sex': user.gender or 0,
                'tenantId': user.tenant_id,
                'tenant': tenant_info,
                'createdTime': user.created_at.isoformat() if user.created_at else None,
            },
            'timestamp': int(timezone.now().timestamp() * 1000),
        })


class IamTokenPermissionsView(APIView):
    """
    兼容获取权限码接口
    GET /iam/token/func_permissions
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user

        # 超级用户拥有所有权限
        if user.is_superuser:
            permissions = list(
                Menu.objects.filter(
                    is_deleted=False,
                    status=1,
                    permission__isnull=False
                ).exclude(permission='').values_list('permission', flat=True)
            )
        else:
            # 获取用户角色关联的菜单权限
            from apps.rbac.models import UserRole, RoleMenu

            user_role_ids = UserRole.objects.filter(
                user=user,
                is_deleted=False
            ).values_list('role_id', flat=True)

            menu_ids = RoleMenu.objects.filter(
                role_id__in=user_role_ids,
                is_deleted=False
            ).values_list('menu_id', flat=True)

            permissions = list(
                Menu.objects.filter(
                    id__in=menu_ids,
                    is_deleted=False,
                    status=1,
                    permission__isnull=False
                ).exclude(permission='').values_list('permission', flat=True)
            )

        return Response({
            'code': 200,
            'message': 'success',
            'data': permissions,
            'timestamp': int(timezone.now().timestamp() * 1000),
        })


class IamResourcesRouterView(APIView):
    """
    兼容获取用户菜单路由接口
    GET /iam/resources/router
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user

        # 获取用户可访问的菜单
        if user.is_superuser:
            menus = Menu.objects.filter(
                is_deleted=False,
                status=1,
                menu_type__in=[0, 1]  # 目录和菜单
            ).order_by('sort', 'id')
        else:
            from apps.rbac.models import UserRole, RoleMenu

            user_role_ids = UserRole.objects.filter(
                user=user,
                is_deleted=False
            ).values_list('role_id', flat=True)

            menu_ids = RoleMenu.objects.filter(
                role_id__in=user_role_ids,
                is_deleted=False
            ).values_list('menu_id', flat=True)

            menus = Menu.objects.filter(
                id__in=menu_ids,
                is_deleted=False,
                status=1,
                menu_type__in=[0, 1]
            ).order_by('sort', 'id')

        # 构建路由树
        routes = self._build_routes(menus)

        return Response({
            'code': 200,
            'message': 'success',
            'data': routes,
            'timestamp': int(timezone.now().timestamp() * 1000),
        })

    def _build_routes(self, menus):
        """构建路由结构"""
        menu_dict = {m.id: self._menu_to_route(m) for m in menus}

        routes = []
        for menu in menus:
            route = menu_dict[menu.id]
            if menu.parent_id and menu.parent_id in menu_dict:
                parent = menu_dict[menu.parent_id]
                if 'children' not in parent:
                    parent['children'] = []
                parent['children'].append(route)
            else:
                routes.append(route)

        return routes

    def _menu_to_route(self, menu):
        """将菜单转换为路由格式"""
        return {
            'id': menu.id,
            'parentId': menu.parent_id or 0,
            'title': menu.name,
            'path': menu.path or '',
            'name': menu.code or '',
            'component': menu.component or '',
            'redirect': menu.redirect or '',
            'meta': {
                'title': menu.name,
                'icon': menu.icon or '',
                'hidden': not menu.visible,
                'keepAlive': True,
                'order': menu.sort,
            },
            'children': [],
        }


class IamResourcesTreesView(APIView):
    """
    兼容获取资源树接口
    GET /iam/resources/trees
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        client_id = request.query_params.get('clientId', 'admin')

        menus = Menu.objects.filter(
            is_deleted=False,
            status=1
        ).order_by('sort', 'id')

        # 构建树形结构
        tree = self._build_tree(menus)

        return Response({
            'code': 200,
            'message': 'success',
            'data': tree,
            'timestamp': int(timezone.now().timestamp() * 1000),
        })

    def _build_tree(self, menus):
        """构建树形结构"""
        menu_dict = {m.id: self._menu_to_tree(m) for m in menus}

        trees = []
        for menu in menus:
            node = menu_dict[menu.id]
            if menu.parent_id and menu.parent_id in menu_dict:
                parent = menu_dict[menu.parent_id]
                if 'children' not in parent:
                    parent['children'] = []
                parent['children'].append(node)
            else:
                trees.append(node)

        return trees

    def _menu_to_tree(self, menu):
        """将菜单转换为树节点格式"""
        # 类型映射
        type_map = {0: 'directory', 1: 'menu', 2: 'button'}

        return {
            'id': menu.id,
            'parentId': menu.parent_id or 0,
            'name': menu.name,
            'title': menu.name,  # 前端使用 title 字段
            'code': menu.code,
            'type': type_map.get(menu.menu_type, 'menu'),
            'path': menu.path or '',
            'component': menu.component or '',
            'icon': menu.icon or '',
            'sequence': menu.sort,
            'sort': menu.sort,
            'status': menu.status == 1,
            'visible': menu.visible,
            'permission': menu.permission or '',
            'keepAlive': menu.meta.get('keepAlive', False) if menu.meta else False,
            'shared': menu.meta.get('shared', False) if menu.meta else False,
            'meta': menu.meta or {},
            'children': [],
        }


class IamCaptchaSliderView(APIView):
    """
    兼容滑块验证码获取接口
    GET /iam/captcha/slider
    """
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        # 生成滑块验证码
        captcha_data = captcha_generator.generate()

        return Response({
            'code': 200,
            'message': 'success',
            'data': captcha_data,
            'timestamp': int(timezone.now().timestamp() * 1000),
        })


class IamCaptchaSliderCheckView(APIView):
    """
    兼容滑块验证码校验接口
    POST /iam/captcha/slider/check
    """
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        # 获取请求参数
        captcha_id = request.data.get('id', '')
        captcha_track = request.data.get('captchaTrack', {})
        principal = request.data.get('principal', '')

        # 获取滑块最终位置
        left = captcha_track.get('left', 0)

        # 简化验证：只要有滑动轨迹就通过
        # 生产环境应该验证滑动轨迹是否正确
        if left > 0:
            # 生成临时 token（用于登录）
            import uuid
            from datetime import datetime, timedelta
            
            tmp_token = str(uuid.uuid4())
            now = datetime.now()
            expire = now + timedelta(minutes=5)

            return Response({
                'code': 200,
                'message': 'success',
                'data': {
                    'tmpToken': tmp_token,
                    'issueTime': now.isoformat(),
                    'expireTime': expire.isoformat(),
                    'period': 300,  # 5分钟有效
                },
                'timestamp': int(timezone.now().timestamp() * 1000),
            })
        else:
            return Response({
                'code': 400,
                'message': '验证失败，请重试',
                'data': None,
                'timestamp': int(timezone.now().timestamp() * 1000),
            })


class IamPlatSiteSettingView(APIView):
    """
    兼容站点设置接口
    GET /iam/plat/site-setting
    """
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        # 获取系统配置
        configs = SystemConfig.objects.filter(
            is_deleted=False,
            status=1
        ).values('code', 'value')

        config_dict = {c['code']: c['value'] for c in configs}

        # 返回前端期望的格式
        return Response({
            'code': 200,
            'message': 'success',
            'data': {
                'siteName': config_dict.get('sys_name', 'WeMirr Platform'),
                'siteLogo': config_dict.get('sys_logo', ''),
                'siteIcp': '',
                'siteCopyright': '',
                'loginTitle': 'WeMirr Platform',
                'loginDesc': 'Multi-tenant SaaS Platform',
                'loginBg': '',
                'loginLogo': '',
                'enableCaptcha': False,
                'enableSmsLogin': False,
                'enableThirdLogin': False,
            },
            'timestamp': int(timezone.now().timestamp() * 1000),
        })


class IamThirdAuthGiteeView(APIView):
    """
    兼容 Gitee 第三方授权接口
    GET /iam/third-auth/gitee
    """
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        # 返回 Gitee OAuth 配置
        return Response({
            'code': 200,
            'message': 'success',
            'data': {
                'clientId': '',
                'redirectUri': '',
                'enabled': False,
            },
            'timestamp': int(timezone.now().timestamp() * 1000),
        })