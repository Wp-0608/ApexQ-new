"""
WeMirr Platform Django - 完整的兼容 API 视图
处理前端所有 API 请求
"""
from django.conf import settings
from django.utils import timezone
from django.db.models import Q
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.pagination import PageNumberPagination

from apps.tenants.models import Tenant
from apps.rbac.models import Menu, Role, Department, User
from apps.system.models import DictType, DictData, OssFile, OssConfig
from apps.core.exceptions import BusinessException
from apps.core.utils import build_absolute_media_url


# 应用（注册客户端）模拟数据
REGISTERED_CLIENTS = [
    {
        'id': '1',
        'clientName': '管理后台',
        'clientId': 'admin',
        'clientSecret': '******',
        'grantTypes': ['password', 'refresh_token'],
        'redirectUris': '',
        'postLogoutRedirectUris': '',
        'scopes': ['all'],
        'status': True,
        'accessTokenTimeToLive': 120,
        'refreshTokenTimeToLive': 1440,
        'authorizationCodeTimeToLive': 5,
        'deviceCodeTimeToLive': 5,
    },
    {
        'id': '2',
        'clientName': '移动端',
        'clientId': 'mobile',
        'clientSecret': '******',
        'grantTypes': ['password', 'refresh_token'],
        'redirectUris': '',
        'postLogoutRedirectUris': '',
        'scopes': ['all'],
        'status': True,
        'accessTokenTimeToLive': 120,
        'refreshTokenTimeToLive': 1440,
        'authorizationCodeTimeToLive': 5,
        'deviceCodeTimeToLive': 5,
    },
]


class StandardPagination(PageNumberPagination):
    """标准分页器"""
    page_size = 10
    page_size_query_param = 'size'
    page_query_param = 'current'
    
    def get_paginated_response(self, data):
        total = self.page.paginator.count
        return Response({
            'code': 200,
            'message': 'success',
            'data': {
                'list': data,
                'total': total,
                'pageNum': self.page.number,
                'pageSize': self.page_size,
                'pages': self.page.paginator.num_pages,
            },
            'timestamp': int(timezone.now().timestamp() * 1000),
        })


class IamTenantsPageView(APIView):
    """
    租户分页列表
    POST /api/iam/tenants/page
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        # 获取分页参数
        current = request.data.get('current', 1)
        size = request.data.get('size', 10)
        
        # 获取查询条件
        name = request.data.get('name', '')
        code = request.data.get('code', '')
        status = request.data.get('status', None)
        
        # 构建查询
        queryset = Tenant.objects.filter(is_deleted=False)
        if name:
            queryset = queryset.filter(name__icontains=name)
        if code:
            queryset = queryset.filter(code__icontains=code)
        if status is not None:
            queryset = queryset.filter(status=status)
        
        # 排序
        queryset = queryset.order_by('-created_at')
        
        # 分页
        total = queryset.count()
        start = (current - 1) * size
        end = start + size
        items = queryset[start:end]
        
        # 构建返回数据 - 使用 fast-crud 期望的格式
        data = []
        for item in items:
            data.append({
                'id': item.id,  # type: ignore
                'name': item.name,
                'code': item.code,
                'status': item.status,
                'createdAt': item.created_at.isoformat() if item.created_at else None,
                'updatedAt': item.updated_at.isoformat() if item.updated_at else None,
            })
        
        # fast-crud 期望: {currentPage, pageSize, total, records}
        return Response({
            'code': 200,
            'message': 'success',
            'data': {
                'records': data,
                'total': total,
                'current': current,
                'size': size,
            },
            'timestamp': int(timezone.now().timestamp() * 1000),
        })


class IamTenantsDetailView(APIView):
    """
    租户详情/创建/更新/删除
    GET/POST/PUT/DELETE /api/iam/tenants/{id}
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request, pk=None):
        try:
            tenant = Tenant.objects.get(pk=pk, is_deleted=False)
            return Response({
                'code': 200,
                'message': 'success',
                'data': {
                    'id': tenant.id,  # type: ignore  # type: ignore  # type: ignore
                    'name': tenant.name,
                    'code': tenant.code,
                    'status': tenant.status,
                    'createdAt': tenant.created_at.isoformat() if tenant.created_at else None,
                },
                'timestamp': int(timezone.now().timestamp() * 1000),
            })
        except Tenant.DoesNotExist:
            return Response({
                'code': 404,
                'message': '租户不存在',
                'data': None,
                'timestamp': int(timezone.now().timestamp() * 1000),
            })
    
    def post(self, request):
        """创建租户"""
        name = request.data.get('name')
        code = request.data.get('code')
        status = request.data.get('status', 1)
        
        if not name or not code:
            return Response({
                'code': 400,
                'message': '名称和编码不能为空',
                'data': None,
                'timestamp': int(timezone.now().timestamp() * 1000),
            })
        
        tenant = Tenant.objects.create(
            name=name,
            code=code,
            status=status,
        )
        
        return Response({
            'code': 200,
            'message': '创建成功',
            'data': {'id': tenant.id},  # type: ignore
            'timestamp': int(timezone.now().timestamp() * 1000),
        })
    
    def put(self, request, pk=None):
        """更新租户"""
        try:
            tenant = Tenant.objects.get(pk=pk, is_deleted=False)
            tenant.name = request.data.get('name', tenant.name)
            tenant.code = request.data.get('code', tenant.code)
            tenant.status = request.data.get('status', tenant.status)
            tenant.save()
            
            return Response({
                'code': 200,
                'message': '更新成功',
                'data': None,
                'timestamp': int(timezone.now().timestamp() * 1000),
            })
        except Tenant.DoesNotExist:
            return Response({
                'code': 404,
                'message': '租户不存在',
                'data': None,
                'timestamp': int(timezone.now().timestamp() * 1000),
            })
    
    def delete(self, request, pk=None):
        """删除租户（逻辑删除）"""
        try:
            tenant = Tenant.objects.get(pk=pk, is_deleted=False)
            tenant.is_deleted = True
            tenant.save()
            
            return Response({
                'code': 200,
                'message': '删除成功',
                'data': None,
                'timestamp': int(timezone.now().timestamp() * 1000),
            })
        except Tenant.DoesNotExist:
            return Response({
                'code': 404,
                'message': '租户不存在',
                'data': None,
                'timestamp': int(timezone.now().timestamp() * 1000),
            })


class IamDictListView(APIView):
    """
    字典类型列表
    GET /api/iam/dict/list
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        queryset = DictType.objects.filter(is_deleted=False, status=1)

        data = []
        for item in queryset:
            # 根据 tenant_id 判断类型：null=平台字典(0)，有值=租户字典(1)
            dict_type = 0 if item.tenant_id is None else 1
            data.append({
                'id': item.id,  # type: ignore
                'name': item.name,
                'code': item.code,
                'type': dict_type,
                'status': item.status,
                'remark': item.description or '',
                'description': item.description or '',
                'sequence': 0,
            })

        return Response({
            'code': 200,
            'message': 'success',
            'data': data,
            'timestamp': int(timezone.now().timestamp() * 1000),
        })


class IamDictDataListView(APIView):
    """
    字典数据列表
    GET /api/iam/dict/{code}/list
    """
    permission_classes = [AllowAny]

    def get(self, request, code):
        try:
            dict_type = DictType.objects.get(code=code, is_deleted=False)
            items = DictData.objects.filter(
                dict_type=dict_type,
                is_deleted=False,
                status=1
            ).order_by('sort')

            data = []
            for item in items:
                data.append({
                    'id': item.id,  # type: ignore
                    'label': item.label,
                    'value': item.value,
                    'sort': item.sort,
                    'listClass': item.list_class or '',
                    'status': item.status,
                })

            # 直接返回数组，fast-crud dict 期望这种格式
            return Response(data)
        except DictType.DoesNotExist:
            return Response([])


class IamDictPageView(APIView):
    """
    字典类型分页列表
    POST /api/iam/dict/page
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        current = request.data.get('current', 1)
        size = request.data.get('size', 10)
        name = request.data.get('name', '')
        code = request.data.get('code', '')

        queryset = DictType.objects.filter(is_deleted=False)
        if name:
            queryset = queryset.filter(name__icontains=name)
        if code:
            queryset = queryset.filter(code__icontains=code)

        queryset = queryset.order_by('-created_at')

        total = queryset.count()
        start = (current - 1) * size
        end = start + size
        items = queryset[start:end]

        data = []
        for item in items:
            # 根据 tenant_id 判断类型：null=平台字典(0)，有值=租户字典(1)
            dict_type = 0 if item.tenant_id is None else 1
            data.append({
                'id': item.id,  # type: ignore
                'name': item.name,
                'code': item.code,
                'type': dict_type,
                'status': item.status,
                'remark': item.description or '',
                'description': item.description or '',
                'sequence': 0,
                'createdAt': item.created_at.isoformat() if item.created_at else None,
            })

        # fast-crud 期望: {currentPage, pageSize, total, records}
        return Response({
            'code': 200,
            'message': 'success',
            'data': {
                'records': data,
                'total': total,
                'current': current,
                'size': size,
            },
            'timestamp': int(timezone.now().timestamp() * 1000),
        })


class IamDictItemsView(APIView):
    """
    字典数据项分页列表
    GET /api/iam/dict/items
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        # 支持 offset 和 current 两种分页参数
        offset = request.query_params.get('offset')
        current = request.query_params.get('current')
        size = request.query_params.get('size')
        parent_id = request.query_params.get('parentId')
        parent_code = request.query_params.get('parentCode', '')
        name = request.query_params.get('name', '')

        # 如果有 offset 参数，转换为 current
        if offset is not None:
            offset = int(offset) or 0
            size = int(size) if size else 10
            current = (offset // size) + 1 if size > 0 else 1
        else:
            current = int(current) if current else 1
            size = int(size) if size else 10

        # 确保 current >= 1
        current = max(1, int(current))
        size = max(1, int(size))

        # 获取字典类型
        dict_type = None
        if parent_id:
            try:
                dict_type = DictType.objects.get(pk=parent_id, is_deleted=False)
            except DictType.DoesNotExist:
                pass
        elif parent_code:
            try:
                dict_type = DictType.objects.get(code=parent_code, is_deleted=False)
            except DictType.DoesNotExist:
                pass

        if not dict_type:
            # 未找到字典类型，返回空数据
            return Response({
                'code': 200,
                'message': 'success',
                'data': {
                    'records': [],
                    'total': 0,
                    'currentPage': current,
                    'pageSize': size,
                },
                'timestamp': int(timezone.now().timestamp() * 1000),
            })

        # 查询字典数据
        queryset = DictData.objects.filter(dict_type=dict_type, is_deleted=False)

        if name:
            queryset = queryset.filter(label__icontains=name)

        queryset = queryset.order_by('sort', 'id')

        total = queryset.count()
        start = (current - 1) * size
        end = start + size
        items = queryset[start:end]

        data = []
        for item in items:
            data.append({
                'id': item.id,  # type: ignore
                'parentId': dict_type.id,  # type: ignore
                'name': item.label,
                'code': item.value,
                'label': item.label,
                'value': item.value,
                'status': item.status,
                'sequence': item.sort,
                'sort': item.sort,
                'listClass': item.list_class or '',
                'description': item.remark or '',
                'createTime': item.created_at.isoformat() if item.created_at else None,
            })

        return Response({
            'code': 200,
            'message': 'success',
            'data': {
                'records': data,
                'total': total,
                'current': current,
                'size': size,
            },
            'timestamp': int(timezone.now().timestamp() * 1000),
        })


class IamDictCreateView(APIView):
    """
    创建字典数据项
    POST /api/iam/dict/create
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        data = request.data
        parent_id = data.get('parentId')

        if not parent_id:
            return Response({
                'code': 400,
                'message': 'parentId 不能为空',
                'data': None,
                'timestamp': int(timezone.now().timestamp() * 1000),
            })

        try:
            dict_type = DictType.objects.get(pk=parent_id, is_deleted=False)
        except DictType.DoesNotExist:
            return Response({
                'code': 404,
                'message': '字典类型不存在',
                'data': None,
                'timestamp': int(timezone.now().timestamp() * 1000),
            })

        dict_data = DictData.objects.create(
            dict_type=dict_type,
            label=data.get('name', ''),
            value=data.get('code', ''),
            sort=data.get('sequence', 0),
            status=1 if data.get('status', True) else 0,
            list_class=data.get('listClass', ''),
            remark=data.get('description', ''),
        )

        return Response({
            'code': 200,
            'message': '创建成功',
            'data': {'id': dict_data.id},  # type: ignore
            'timestamp': int(timezone.now().timestamp() * 1000),
        })


class IamDictModifyView(APIView):
    """
    更新/删除字典数据项
    PUT /api/iam/dict/{id}
    DELETE /api/iam/dict/{id}
    """
    permission_classes = [IsAuthenticated]

    def put(self, request, pk):
        try:
            dict_data = DictData.objects.get(pk=pk, is_deleted=False)
        except DictData.DoesNotExist:
            return Response({
                'code': 404,
                'message': '字典数据不存在',
                'data': None,
                'timestamp': int(timezone.now().timestamp() * 1000),
            })

        data = request.data

        if 'name' in data:
            dict_data.label = data['name']
        if 'code' in data:
            dict_data.value = data['code']
        if 'sequence' in data:
            dict_data.sort = data['sequence']
        if 'status' in data:
            dict_data.status = 1 if data['status'] else 0
        if 'listClass' in data:
            dict_data.list_class = data['listClass']
        if 'description' in data:
            dict_data.remark = data['description']

        dict_data.save()

        return Response({
            'code': 200,
            'message': '更新成功',
            'data': None,
            'timestamp': int(timezone.now().timestamp() * 1000),
        })

    def delete(self, request, pk):
        try:
            dict_data = DictData.objects.get(pk=pk, is_deleted=False)
            dict_data.is_deleted = True
            dict_data.save()
        except DictData.DoesNotExist:
            pass

        return Response({
            'code': 200,
            'message': '删除成功',
            'data': None,
            'timestamp': int(timezone.now().timestamp() * 1000),
        })


class IamAreasTreesView(APIView):
    """
    地区树
    GET /api/iam/areas/trees
    """
    permission_classes = [AllowAny]

    def get(self, request):
        # 返回空的地区树（简化实现）
        return Response({
            'code': 200,
            'message': 'success',
            'data': [],
            'timestamp': int(timezone.now().timestamp() * 1000),
        })


class IamRegisteredClientListView(APIView):
    """
    应用列表
    GET /api/iam/registered-client/list
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        # 返回应用列表
        return Response({
            'code': 200,
            'message': 'success',
            'data': REGISTERED_CLIENTS,
            'timestamp': int(timezone.now().timestamp() * 1000),
        })


class IamRegisteredClientPageView(APIView):
    """
    应用分页列表
    GET /api/iam/registered-client/page
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        # 返回分页数据
        current = int(request.query_params.get('current', 1))
        size = int(request.query_params.get('size', 10))
        
        total = len(REGISTERED_CLIENTS)
        start = (current - 1) * size
        end = start + size
        records = REGISTERED_CLIENTS[start:end]
        
        return Response({
            'code': 200,
            'message': 'success',
            'data': {
                'records': records,
                'total': total,
                'current': current,
                'size': size,
            },
        })


class IamRegisteredClientCreateView(APIView):
    """
    创建应用
    POST /api/iam/registered-client
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        data = request.data
        new_client = {
            'id': str(len(REGISTERED_CLIENTS) + 1),
            'clientName': data.get('clientName', ''),
            'clientId': data.get('clientId', ''),
            'clientSecret': data.get('clientSecret', ''),
            'grantTypes': data.get('grantTypes', []),
            'redirectUris': data.get('redirectUris', ''),
            'postLogoutRedirectUris': data.get('postLogoutRedirectUris', ''),
            'scopes': data.get('scopes', ['all']),
            'status': data.get('status', True),
            'accessTokenTimeToLive': data.get('accessTokenTimeToLive', 120),
            'refreshTokenTimeToLive': data.get('refreshTokenTimeToLive', 1440),
            'authorizationCodeTimeToLive': 5,
            'deviceCodeTimeToLive': 5,
        }
        REGISTERED_CLIENTS.append(new_client)
        return Response({
            'code': 200,
            'message': '创建成功',
            'data': new_client,
        })


class IamRegisteredClientModifyView(APIView):
    """
    修改/删除应用
    PUT /api/iam/registered-client/{id}
    DELETE /api/iam/registered-client/{id}
    """
    permission_classes = [IsAuthenticated]

    def put(self, request, pk):
        data = request.data
        for i, client in enumerate(REGISTERED_CLIENTS):
            if client['id'] == pk or client['clientId'] == pk:
                REGISTERED_CLIENTS[i].update({
                    'clientName': data.get('clientName', client['clientName']),
                    'grantTypes': data.get('grantTypes', client['grantTypes']),
                    'redirectUris': data.get('redirectUris', client['redirectUris']),
                    'status': data.get('status', client['status']),
                    'accessTokenTimeToLive': data.get('accessTokenTimeToLive', client['accessTokenTimeToLive']),
                    'refreshTokenTimeToLive': data.get('refreshTokenTimeToLive', client['refreshTokenTimeToLive']),
                })
                return Response({
                    'code': 200,
                    'message': '修改成功',
                    'data': REGISTERED_CLIENTS[i],
                })
        return Response({
            'code': 404,
            'message': '应用不存在',
        }, status=404)

    def delete(self, request, pk):
        for i, client in enumerate(REGISTERED_CLIENTS):
            if client['id'] == pk or client['clientId'] == pk:
                REGISTERED_CLIENTS.pop(i)
                return Response({
                    'code': 200,
                    'message': '删除成功',
                })
        return Response({
            'code': 404,
            'message': '应用不存在',
        }, status=404)


class IamMenusPageView(APIView):
    """
    菜单分页列表
    POST /api/iam/menus/page
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        current = request.data.get('current', 1)
        size = request.data.get('size', 10)
        name = request.data.get('name', '')
        status = request.data.get('status', None)
        
        queryset = Menu.objects.filter(is_deleted=False)
        if name:
            queryset = queryset.filter(name__icontains=name)
        if status is not None:
            queryset = queryset.filter(status=status)
        
        queryset = queryset.order_by('sort', 'id')
        
        total = queryset.count()
        start = (current - 1) * size
        end = start + size
        items = queryset[start:end]
        
        data = []
        for item in items:
            data.append({
                'id': item.id,  # type: ignore
                'name': item.name,
                'code': item.code,
                'path': item.path or '',
                'component': item.component or '',
                'icon': item.icon or '',
                'sort': item.sort,
                'visible': item.visible,
                'status': item.status,
                'permission': item.permission or '',
                'parentId': item.parent_id,  # type: ignore
            })
        
        # fast-crud 期望: {currentPage, pageSize, total, records}
        return Response({
            'code': 200,
            'message': 'success',
            'data': {
                'records': data,
                'total': total,
                'current': current,
                'size': size,
            },
            'timestamp': int(timezone.now().timestamp() * 1000),
        })


class IamMenusTreeView(APIView):
    """
    菜单树
    GET /api/iam/menus/tree
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        menus = Menu.objects.filter(is_deleted=False, status=1).order_by('sort', 'id')
        
        def build_tree(items, parent_id=None):
            result = []
            for item in items:
                if item.parent_id == parent_id:
                    node = {
                        'id': item.id,  # type: ignore
                        'name': item.name,
                        'code': item.code,
                        'path': item.path or '',
                        'component': item.component or '',
                        'icon': item.icon or '',
                        'sort': item.sort,
                        'visible': item.visible,
                        'status': item.status,
                        'permission': item.permission or '',
                        'parentId': item.parent_id,  # type: ignore
                        'children': build_tree(items, item.id),
                    }
                    result.append(node)
            return result
        
        data = build_tree(menus)
        
        return Response({
            'code': 200,
            'message': 'success',
            'data': data,
            'timestamp': int(timezone.now().timestamp() * 1000),
        })


# 通用兼容视图 - 处理所有未匹配的 API
class GenericCompatView(APIView):
    """
    通用兼容视图
    处理所有未实现的 API，返回空数据
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request, path):
        return self._handle_request(request, path, 'GET')
    
    def post(self, request, path):
        return self._handle_request(request, path, 'POST')
    
    def put(self, request, path):
        return self._handle_request(request, path, 'PUT')
    
    def delete(self, request, path):
        return self._handle_request(request, path, 'DELETE')
    
    def _handle_request(self, request, path, method):
        # 根据路径判断返回数据类型
        if '/page' in path:
            # 分页接口 - fast-crud 期望: {current, size, total, records}
            return Response({
                'code': 200,
                'message': 'success',
                'data': {
                    'current': 1,
                    'size': 10,
                    'total': 0,
                    'records': [],
                },
            })
        elif '/list' in path:
            # 列表接口
            return Response({
                'code': 200,
                'message': 'success',
                'data': [],
            })
        elif '/tree' in path or '/trees' in path:
            # 树形接口
            return Response({
                'code': 200,
                'message': 'success',
                'data': [],
            })
        else:
            # 其他接口
            return Response({
                'code': 200,
                'message': 'success',
                'data': None,
            })


class IamResourcesCreateView(APIView):
    """
    创建菜单/资源
    POST /api/iam/resources/create
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            data = request.data

            # 映射前端字段到后端字段
            menu_type_map = {
                'directory': 0,
                'menu': 1,
                'button': 2,
                'iframe': 1,
                'link': 1,
            }

            menu_type = menu_type_map.get(data.get('type', 'menu'), 1)

            # 处理父级ID
            parent_id = data.get('parentId')
            if parent_id == 0 or parent_id == '0' or parent_id == '':
                parent_id = None

            # 构建 meta 对象
            meta = data.get('meta', {}) or {}
            if 'keepAlive' in data:
                meta['keepAlive'] = data['keepAlive']
            if 'shared' in data:
                meta['shared'] = data['shared']
            if 'description' in data:
                meta['description'] = data['description']

            # 生成唯一的菜单编码
            import uuid
            permission = data.get('permission', '')
            if permission:
                code = permission
            else:
                code = f'menu_{uuid.uuid4().hex[:8]}'

            # 检查编码是否已存在
            if Menu.objects.filter(code=code, is_deleted=False).exists():
                code = f'{code}_{uuid.uuid4().hex[:4]}'

            # 创建菜单
            menu = Menu.objects.create(
                name=data.get('title', '') or '未命名菜单',
                code=code,
                parent_id=parent_id,
                menu_type=menu_type,
                path=data.get('path', '') or '',
                component=data.get('component', '') or '',
                icon=data.get('icon', '') or '',
                sort=data.get('sequence', 0) or 0,
                visible=data.get('visible', True),
                status=1 if data.get('status', True) else 0,
                permission=permission or '',
                meta=meta,
                created_by=request.user,
            )

            return Response({
                'code': 200,
                'message': '创建成功',
                'data': {'id': menu.id},  # type: ignore
                'timestamp': int(timezone.now().timestamp() * 1000),
            })
        except Exception as e:
            import traceback
            traceback.print_exc()
            return Response({
                'code': 500,
                'message': f'创建失败: {str(e)}',
                'data': None,
                'timestamp': int(timezone.now().timestamp() * 1000),
            }, status=500)


class IamResourcesModifyView(APIView):
    """
    更新菜单/资源
    PUT /api/iam/resources/{id}/modify
    """
    permission_classes = [IsAuthenticated]

    def put(self, request, pk):
        try:
            menu = Menu.objects.get(pk=pk, is_deleted=False)
        except Menu.DoesNotExist:
            return Response({
                'code': 404,
                'message': '菜单不存在',
                'data': None,
                'timestamp': int(timezone.now().timestamp() * 1000),
            })

        try:
            data = request.data

            # 映射前端字段到后端字段
            menu_type_map = {
                'directory': 0,
                'menu': 1,
                'button': 2,
                'iframe': 1,
                'link': 1,
            }

            if 'type' in data:
                menu.menu_type = menu_type_map.get(data['type'], menu.menu_type)

            # 处理父级ID
            parent_id = data.get('parentId')
            if parent_id == 0 or parent_id == '0' or parent_id == '':
                parent_id = None

            # 更新基本字段
            if 'title' in data:
                menu.name = data['title']
            if 'permission' in data:
                menu.permission = data['permission']
                # 如果code为空，使用permission作为code
                if not menu.code:
                    menu.code = data['permission']
            if 'parentId' in data:
                menu.parent_id = parent_id  # type: ignore
            if 'path' in data:
                menu.path = data['path'] or ''
            if 'component' in data:
                menu.component = data['component'] or ''
            if 'icon' in data:
                menu.icon = data['icon'] or ''
            if 'sequence' in data:
                menu.sort = data['sequence'] or 0
            if 'visible' in data:
                menu.visible = data['visible']
            if 'status' in data:
                menu.status = 1 if data['status'] else 0

            # 处理 meta 字段 - 合并而不是覆盖
            meta = menu.meta or {}

            # 合并前端传来的 meta 对象
            if 'meta' in data and data['meta']:
                meta.update(data['meta'])

            # 处理单独的 meta 字段
            if 'keepAlive' in data:
                meta['keepAlive'] = data['keepAlive']
            if 'shared' in data:
                meta['shared'] = data['shared']
            if 'description' in data:
                meta['description'] = data['description']

            menu.meta = meta
            menu.updated_by = request.user
            menu.save()

            # 返回更新后的数据
            type_reverse_map = {0: 'directory', 1: 'menu', 2: 'button'}
            return Response({
                'code': 200,
                'message': '更新成功',
                'data': {
                    'id': menu.id,  # type: ignore  # type: ignore
                    'parentId': menu.parent_id or 0,  # type: ignore
                    'title': menu.name,
                    'name': menu.name,
                    'code': menu.code,
                    'type': type_reverse_map.get(menu.menu_type, 'menu'),
                    'path': menu.path or '',
                    'component': menu.component or '',
                    'icon': menu.icon or '',
                    'sequence': menu.sort,
                    'status': menu.status == 1,
                    'visible': menu.visible,
                    'permission': menu.permission or '',
                    'meta': menu.meta or {},
                    'clientId': 'admin',
                    'keepAlive': meta.get('keepAlive', False),
                    'shared': meta.get('shared', False),
                },
                'timestamp': int(timezone.now().timestamp() * 1000),
            })
        except Exception as e:
            import traceback
            traceback.print_exc()
            return Response({
                'code': 500,
                'message': f'更新失败: {str(e)}',
                'data': None,
                'timestamp': int(timezone.now().timestamp() * 1000),
            }, status=500)


class IamResourcesDetailView(APIView):
    """
    删除菜单/资源
    DELETE /api/iam/resources/{id}
    """
    permission_classes = [IsAuthenticated]

    def delete(self, request, pk):
        try:
            menu = Menu.objects.get(pk=pk, is_deleted=False)
        except Menu.DoesNotExist:
            return Response({
                'code': 404,
                'message': '菜单不存在',
                'data': None,
                'timestamp': int(timezone.now().timestamp() * 1000),
            })

        # 检查是否有子菜单
        children_count = Menu.objects.filter(parent_id=pk, is_deleted=False).count()
        if children_count > 0:
            # 级联删除子菜单
            Menu.objects.filter(parent_id=pk, is_deleted=False).update(is_deleted=True)

        # 逻辑删除
        menu.is_deleted = True
        menu.save()

        return Response({
            'code': 200,
            'message': '删除成功',
            'data': None,
            'timestamp': int(timezone.now().timestamp() * 1000),
        })


class IamResourcesPageView(APIView):
    """
    资源分页列表（用于按钮权限）
    GET/POST /api/iam/resources/page
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """GET 请求处理"""
        # 支持 offset 和 current 两种分页参数
        offset = request.query_params.get('offset')
        current = request.query_params.get('current')
        size = request.query_params.get('size')
        name = request.query_params.get('name', '')
        resource_type = request.query_params.get('type', '')
        parent_id = request.query_params.get('parentId', '')

        # 如果有 offset 参数，转换为 current
        if offset is not None:
            offset = int(offset) or 0
            size = int(size) if size else 10
            current = (offset // size) + 1 if size > 0 else 1
        else:
            current = max(1, int(current)) if current else 1
            size = int(size) if size else 10

        return self._get_page_data(current, size, name, resource_type, parent_id)

    def post(self, request):
        """POST 请求处理"""
        # 支持 offset 和 current 两种分页参数
        offset = request.data.get('offset')
        current = request.data.get('current')
        size = request.data.get('size')
        name = request.data.get('name', '')
        resource_type = request.data.get('type', '')
        parent_id = request.data.get('parentId', '')

        # 如果有 offset 参数，转换为 current
        if offset is not None:
            offset = int(offset) or 0
            size = int(size) if size else 10
            current = (offset // size) + 1 if size > 0 else 1
        else:
            current = max(1, int(current)) if current else 1
            size = int(size) if size else 10

        return self._get_page_data(current, size, name, resource_type, parent_id)

    def _get_page_data(self, current, size, name, resource_type, parent_id):
        # 确保 current >= 1
        current = max(1, int(current))
        size = max(1, int(size))

        queryset = Menu.objects.filter(is_deleted=False)

        if name:
            queryset = queryset.filter(name__icontains=name)

        if resource_type:
            type_map = {'directory': 0, 'menu': 1, 'button': 2}
            if resource_type in type_map:
                queryset = queryset.filter(menu_type=type_map[resource_type])

        if parent_id:
            queryset = queryset.filter(parent_id=parent_id)

        queryset = queryset.order_by('sort', 'id')

        total = queryset.count()
        start = (current - 1) * size
        end = start + size
        items = queryset[start:end]

        data = []
        for item in items:
            type_reverse_map = {0: 'directory', 1: 'menu', 2: 'button'}
            data.append({
                'id': item.id,  # type: ignore
                'parentId': item.parent_id,  # type: ignore
                'title': item.name,
                'name': item.name,
                'code': item.code,
                'type': type_reverse_map.get(item.menu_type, 'menu'),
                'path': item.path or '',
                'component': item.component or '',
                'icon': item.icon or '',
                'sequence': item.sort,
                'status': item.status == 1,
                'visible': item.visible,
                'permission': item.permission or '',
                'description': item.meta.get('description', '') if item.meta else '',
                'createTime': item.created_at.isoformat() if item.created_at else None,
            })

        return Response({
            'code': 200,
            'message': 'success',
            'data': {
                'records': data,
                'total': total,
                'current': current,
                'size': size,
            },
            'timestamp': int(timezone.now().timestamp() * 1000),
        })


class IamResourcesSyncPermissionsView(APIView):
    """
    批量同步按钮权限
    POST /api/iam/resources/sync-permissions
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        """
        批量同步权限
        请求体:
        {
            "parentId": 1,  // 父菜单ID（自动分类时可为空）
            "permissions": [
                {"title": "新增", "permission": "sys:user:add"},
                {"title": "编辑", "permission": "sys:user:edit"},
                ...
            ],
            "autoClassify": true  // 是否自动分类到对应菜单
        }
        """
        data = request.data
        parent_id = data.get('parentId')
        permissions = data.get('permissions', [])
        auto_classify = data.get('autoClassify', False)

        if not permissions:
            return Response({
                'code': 400,
                'message': 'permissions 不能为空',
                'data': None,
                'timestamp': int(timezone.now().timestamp() * 1000),
            })

        # 非自动分类模式需要 parentId
        if not auto_classify and not parent_id:
            return Response({
                'code': 400,
                'message': 'parentId 不能为空',
                'data': None,
                'timestamp': int(timezone.now().timestamp() * 1000),
            })

        # 获取所有菜单，用于自动匹配
        all_menus = {}
        if auto_classify:
            menus = Menu.objects.filter(is_deleted=False, menu_type=1).exclude(permission='')  # 只取菜单类型且有权限标识的
            for menu in menus:
                # 建立权限前缀到菜单的映射
                if menu.permission:
                    all_menus[menu.permission] = menu.id  # type: ignore
                    # 也支持多级权限前缀匹配
                    parts = menu.permission.split(':')
                    for i in range(1, len(parts) + 1):
                        prefix = ':'.join(parts[:i])
                        if prefix not in all_menus:
                            all_menus[prefix] = menu.id  # type: ignore

        created_count = 0
        updated_count = 0
        skipped_count = 0
        results = []  # 记录每个权限的处理结果

        for perm in permissions:
            title = perm.get('title', '')
            permission_code = perm.get('permission', '')
            sequence = perm.get('sequence', 0)

            if not permission_code:
                continue

            # 确定目标菜单ID
            target_menu_id = parent_id
            
            if auto_classify:
                # 自动匹配：根据权限前缀查找对应菜单
                parts = permission_code.split(':')
                matched_menu_id = None
                
                # 从长到短尝试匹配权限前缀
                for i in range(len(parts), 0, -1):
                    prefix = ':'.join(parts[:i])
                    if prefix in all_menus:
                        matched_menu_id = all_menus[prefix]
                        break
                
                if matched_menu_id:
                    target_menu_id = matched_menu_id
                elif parent_id:
                    # 没有匹配到，使用传入的 parentId
                    target_menu_id = parent_id
                else:
                    # 没有匹配到，跳过
                    skipped_count += 1
                    results.append({
                        'permission': permission_code,
                        'title': title,
                        'status': 'skipped',
                        'reason': '未找到匹配的菜单',
                    })
                    continue

            if not target_menu_id:
                skipped_count += 1
                results.append({
                    'permission': permission_code,
                    'title': title,
                    'status': 'skipped',
                    'reason': '未指定目标菜单',
                })
                continue

            # 检查是否已存在相同权限标识的按钮（全局去重）
            existing = Menu.objects.filter(
                permission=permission_code,
                is_deleted=False,
                menu_type=2,  # 按钮类型
            ).first()

            if existing:
                # 已存在，更新
                if title:
                    existing.name = title
                existing.sort = sequence
                existing.parent_id = target_menu_id  # type: ignore  # 更新所属菜单
                existing.save()
                updated_count += 1
                results.append({
                    'permission': permission_code,
                    'title': title,
                    'status': 'updated',
                    'menuId': target_menu_id,
                })
            else:
                # 创建新的按钮权限
                Menu.objects.create(
                    name=title or permission_code.split(':')[-1].upper(),
                    code=permission_code,
                    parent_id=target_menu_id,
                    menu_type=2,  # 按钮类型
                    permission=permission_code,
                    sort=sequence,
                    visible=True,
                    status=1,
                )
                created_count += 1
                results.append({
                    'permission': permission_code,
                    'title': title,
                    'status': 'created',
                    'menuId': target_menu_id,
                })

        return Response({
            'code': 200,
            'message': f'同步完成：新增 {created_count} 条，更新 {updated_count} 条，跳过 {skipped_count} 条',
            'data': {
                'created': created_count,
                'updated': updated_count,
                'skipped': skipped_count,
                'results': results,
            },
            'timestamp': int(timezone.now().timestamp() * 1000),
        })


class IamResourcesScanPermissionsView(APIView):
    """
    扫描前端代码中的权限标识（预定义权限模板）
    GET /api/iam/resources/permission-templates
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """
        返回预定义的权限模板，按模块分组
        用户可以选择需要的权限批量添加
        """
        # 预定义的权限模板（根据实际项目配置）
        templates = {
            'sys:user': {
                'name': '用户管理',
                'permissions': [
                    {'title': '新增', 'permission': 'sys:user:add'},
                    {'title': '编辑', 'permission': 'sys:user:edit'},
                    {'title': '删除', 'permission': 'sys:user:remove'},
                    {'title': '重置密码', 'permission': 'sys:user:reset'},
                    {'title': '导出', 'permission': 'sys:user:export'},
                ]
            },
            'sys:role': {
                'name': '角色管理',
                'permissions': [
                    {'title': '新增', 'permission': 'sys:role:add'},
                    {'title': '编辑', 'permission': 'sys:role:edit'},
                    {'title': '删除', 'permission': 'sys:role:del'},
                    {'title': '分配用户', 'permission': 'sys:role:assign-users'},
                    {'title': '分配权限', 'permission': 'sys:role:assign-resource'},
                ]
            },
            'sys:menu': {
                'name': '菜单管理',
                'permissions': [
                    {'title': '新增', 'permission': 'sys:menu:add'},
                    {'title': '编辑', 'permission': 'sys:menu:edit'},
                    {'title': '删除', 'permission': 'sys:menu:remove'},
                ]
            },
            'sys:dept': {
                'name': '部门管理',
                'permissions': [
                    {'title': '新增', 'permission': 'sys:dept:add'},
                    {'title': '编辑', 'permission': 'sys:dept:edit'},
                    {'title': '删除', 'permission': 'sys:dept:remove'},
                ]
            },
            'sys:dict': {
                'name': '字典管理',
                'permissions': [
                    {'title': '新增', 'permission': 'sys:dict:add'},
                    {'title': '编辑', 'permission': 'sys:dict:edit'},
                    {'title': '删除', 'permission': 'sys:dict:remove'},
                ]
            },
            'tenant': {
                'name': '租户管理',
                'permissions': [
                    {'title': '新增', 'permission': 'tenant:add'},
                    {'title': '编辑', 'permission': 'tenant:edit'},
                    {'title': '删除', 'permission': 'tenant:remove'},
                    {'title': '初始化脚本', 'permission': 'tenant:init-script'},
                    {'title': '刷新字典', 'permission': 'tenant:refresh-dict'},
                ]
            },
        }

        return Response({
            'code': 200,
            'message': 'success',
            'data': templates,
            'timestamp': int(timezone.now().timestamp() * 1000),
        })


def get_storage_backend(oss_config):
    """
    根据 OssConfig 配置获取存储后端
    """
    import os
    from django.core.files.storage import FileSystemStorage
    from django.conf import settings
    
    storage_type = oss_config.storage_type if oss_config else 'local'
    
    if storage_type == 'local' or not oss_config:
        # 本地存储
        media_root = getattr(settings, 'MEDIA_ROOT', os.path.join(settings.BASE_DIR, 'media'))
        return FileSystemStorage(location=media_root, base_url=settings.MEDIA_URL), 'local'
    
    # 云存储 - 目前仅支持本地，后续可扩展
    # TODO: 实现阿里云OSS、腾讯云COS等云存储
    media_root = getattr(settings, 'MEDIA_ROOT', os.path.join(settings.BASE_DIR, 'media'))
    return FileSystemStorage(location=media_root, base_url=settings.MEDIA_URL), storage_type


class OssFileUploadView(APIView):
    """
    文件上传接口
    POST /api/suite/oss/files/upload

    文件存储结构：
    media/
    ├── tenants/
    │   ├── tenant_{tenant_id}/
    │   │   ├── user_{user_id}/
    │   │   │   ├── avatars/      # 头像
    │   │   │   ├── images/       # 图片
    │   │   │   ├── documents/    # 文档
    │   │   │   ├── videos/       # 视频
    │   │   │   └── others/       # 其他
    │   │   └── ...
    │   └── ...
    └── public/                    # 公共文件（无租户）

    支持秒传：前端传入 file_hash，如果已存在相同哈希的文件，直接返回
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        import os
        import uuid
        import tempfile
        import hashlib

        file = request.FILES.get('file')
        if not file:
            return Response({
                'code': 400,
                'message': '未找到上传文件',
                'data': None,
            }, status=400)

        # 获取当前用户信息
        user = request.user
        tenant_id = getattr(user, 'tenant_id', None)
        user_id = user.id

        # 计算文件 MD5 哈希
        file_hash = None
        file_chunks = []
        for chunk in file.chunks():
            file_chunks.append(chunk)
        file_content = b''.join(file_chunks)
        file_hash = hashlib.md5(file_content).hexdigest()

        # 重置文件指针，以便后续保存
        if hasattr(file, 'seek'):
            file.seek(0)

        # 检查是否已存在相同哈希的文件（秒传）
        # 前端传入的 hash 优先，否则使用计算的 hash
        client_hash = request.data.get('file_hash') or request.POST.get('file_hash')
        check_hash = client_hash or file_hash

        if check_hash:
            existing_file = OssFile.objects.filter(
                file_hash=check_hash,
                is_deleted=False
            ).first()

            if existing_file:
                # 秒传：直接返回已有文件信息
                file_url = build_absolute_media_url(existing_file.path, request)
                response_data = {
                    'id': existing_file.id,  # type: ignore
                    'url': file_url,
                    'path': existing_file.path,
                    'filename': existing_file.filename,
                    'originalFilename': existing_file.name,
                    'ext': existing_file.ext,
                    'category': existing_file.category,
                    'size': existing_file.size,
                    'formatSize': existing_file.format_size,
                    'contentType': existing_file.content_type,
                    'platform': existing_file.platform,
                    'tenantId': existing_file.tenant_id,
                    'userId': existing_file.user_id,
                    'createTime': existing_file.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                    'isDeduplicated': True,  # 标记为去重文件
                }

                # 添加图片特有字段
                if existing_file.is_image:
                    response_data['width'] = existing_file.width
                    response_data['height'] = existing_file.height
                    response_data['hasFeatures'] = existing_file.has_features
                    response_data['dominantColors'] = existing_file.dominant_colors
                    if existing_file.thumbnail_path:
                        response_data['thumbnailUrl'] = build_absolute_media_url(existing_file.thumbnail_path, request)

                return Response({
                    'code': 200,
                    'message': '文件已存在，秒传成功',
                    'data': response_data,
                })

        # 获取启用的 OSS 配置
        oss_config = OssConfig.objects.filter(status=1, is_deleted=False).first()
        storage, storage_type = get_storage_backend(oss_config)

        # 获取上传时指定的分类（可选）
        category = request.data.get('category', '') or request.POST.get('category', '')

        # 根据文件类型自动确定分类
        content_type = file.content_type or ''
        is_image = content_type.startswith('image/')

        if not category:
            if is_image:
                category = 'IMAGE'
            elif content_type.startswith('video/'):
                category = 'VIDEO'
            elif content_type.startswith('audio/'):
                category = 'AUDIO'
            elif content_type in [
                'application/pdf',
                'application/msword',
                'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
                'application/vnd.ms-excel',
                'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                'application/vnd.ms-powerpoint',
                'application/vnd.openxmlformats-officedocument.presentationml.presentation',
                'text/plain',
                'text/csv',
            ]:
                category = 'DOCUMENT'
            else:
                category = 'OTHER'
        else:
            # 如果用户指定了分类，转换为大写格式
            category_upper = category.upper()
            if category_upper in ['IMAGE', 'IMAGES']:
                category = 'IMAGE'
            elif category_upper in ['VIDEO', 'VIDEOS']:
                category = 'VIDEO'
            elif category_upper in ['AUDIO', 'AUDIOS']:
                category = 'AUDIO'
            elif category_upper in ['DOCUMENT', 'DOCUMENTS']:
                category = 'DOCUMENT'
            else:
                category = 'OTHER'

        # 用于存储路径的分类目录（小写）
        category_dir = {
            'IMAGE': 'images',
            'VIDEO': 'videos',
            'AUDIO': 'audios',
            'DOCUMENT': 'documents',
            'OTHER': 'others',
        }.get(category, 'others')

        # 按日期组织（可选，按年月）
        date_path = timezone.now().strftime('%Y/%m')

        # 获取配置中的基础路径
        base_path = oss_config.base_path if oss_config and oss_config.base_path else ''

        # 构建保存路径
        if tenant_id:
            upload_dir = f"{base_path}tenants/tenant_{tenant_id}/user_{user_id}/{category_dir}/{date_path}".strip('/')
        else:
            upload_dir = f"{base_path}public/user_{user_id}/{category_dir}/{date_path}".strip('/')

        # 生成文件名（保留原始扩展名）
        ext = os.path.splitext(file.name)[1] or '.bin'
        filename = f"{uuid.uuid4().hex}{ext}"

        # 完整保存路径
        relative_path = f"{upload_dir}/{filename}"

        # 保存文件
        saved_path = storage.save(relative_path, file)

        # 提取扩展名（不带点）
        ext_without_dot = ext.lstrip('.') if ext else ''

        # 获取文件 URL
        if oss_config and oss_config.domain and storage_type != 'local':
            # 云存储使用配置的域名
            file_url = f"{oss_config.domain.rstrip('/')}/{saved_path}"
        else:
            # 本地存储使用工具函数
            file_url = build_absolute_media_url(saved_path, request)

        # 图片尺寸和 AI 特征提取
        img_width = None
        img_height = None
        perceptual_hash = None  # 感知哈希
        feature_vector = None
        feature_vector_dim = None
        dominant_colors = None
        shape_features = None
        texture_features = None
        feature_extracted_at = None

        # 缩略图
        thumbnail_path = None
        thumbnail_width = None
        thumbnail_height = None

        if is_image:
            try:
                from PIL import Image as PILImage
                from django.conf import settings

                # 获取本地文件路径
                if storage_type == 'local':
                    local_path = os.path.join(settings.MEDIA_ROOT, saved_path)
                else:
                    # 云存储需要先下载到临时文件
                    local_path = None

                # 获取图片尺寸
                if local_path and os.path.exists(local_path):
                    with PILImage.open(local_path) as img:
                        img_width, img_height = img.size

                        # 生成缩略图
                        try:
                            thumbnail_size = (200, 200)  # 缩略图尺寸
                            img_thumb = img.copy()
                            img_thumb.thumbnail(thumbnail_size, PILImage.Resampling.LANCZOS)

                            # 生成缩略图文件名
                            thumb_filename = f"thumb_{filename}"
                            thumb_dir = os.path.dirname(local_path)
                            thumb_path = os.path.join(thumb_dir, thumb_filename)

                            # 保存缩略图
                            # 转换为 RGB 模式（处理 PNG 透明通道）
                            if img_thumb.mode in ('RGBA', 'P'):
                                img_thumb = img_thumb.convert('RGB')

                            img_thumb.save(thumb_path, quality=85, optimize=True)

                            # 设置缩略图信息
                            thumbnail_path = os.path.join(upload_dir, thumb_filename)
                            thumbnail_width, thumbnail_height = img_thumb.size

                        except Exception as thumb_error:
                            import logging
                            logging.getLogger(__name__).warning(f'缩略图生成失败: {thumb_error}')

                    # 计算感知哈希（用于图片相似度检测）
                    perceptual_hash = None
                    try:
                        from apps.ai.perceptual_hash import get_perceptual_hash
                        perceptual_hash = get_perceptual_hash(local_path)
                    except Exception as phash_error:
                        import logging
                        logging.getLogger(__name__).warning(f'感知哈希计算失败: {phash_error}')

                    # 提取 AI 特征
                    try:
                        from apps.ai.image_features import get_extractor

                        extractor = get_extractor()
                        if extractor.is_available():
                            features = extractor.extract_all_features(local_path)
                            if features:
                                feature_vector = features.get('feature_vector')
                                feature_vector_dim = features.get('feature_vector_dim')
                                dominant_colors = features.get('dominant_colors')
                                shape_features = features.get('shape_features')
                                texture_features = features.get('texture_features')
                                feature_extracted_at = timezone.now()
                    except Exception as ai_error:
                        # AI 特征提取失败不影响文件上传
                        import logging
                        logging.getLogger(__name__).warning(f'AI 特征提取失败: {ai_error}')

            except Exception as img_error:
                # 图片处理失败不影响文件上传
                import logging
                logging.getLogger(__name__).warning(f'图片处理失败: {img_error}')

        # 保存文件元数据到数据库
        oss_file = OssFile.objects.create(
            name=file.name,
            filename=filename,
            path=saved_path,
            ext=ext_without_dot,
            size=file.size,
            content_type=content_type,
            category=category,
            platform=storage_type,
            file_hash=file_hash,  # MD5精确哈希
            perceptual_hash=perceptual_hash,  # 感知哈希（图片相似度）
            width=img_width,
            height=img_height,
            thumbnail_path=thumbnail_path,
            thumbnail_width=thumbnail_width,
            thumbnail_height=thumbnail_height,
            feature_vector=feature_vector,
            feature_vector_dim=feature_vector_dim,
            dominant_colors=dominant_colors,
            shape_features=shape_features,
            texture_features=texture_features,
            feature_extracted_at=feature_extracted_at,
            tenant_id=tenant_id,
            user_id=user_id,
            created_by=user,
        )

        response_data = {
            'id': oss_file.id,  # type: ignore
            'url': file_url,
            'path': saved_path,
            'filename': filename,
            'originalFilename': file.name,
            'ext': ext_without_dot,
            'basePath': upload_dir,
            'category': category,
            'size': file.size,
            'formatSize': oss_file.format_size,
            'contentType': content_type,
            'platform': storage_type,
            'tenantId': tenant_id,
            'userId': user_id,
            'createTime': oss_file.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            'createName': user.username if hasattr(user, 'username') else str(user_id),
        }

        # 添加图片特有字段
        if is_image:
            response_data['width'] = img_width
            response_data['height'] = img_height
            response_data['hasFeatures'] = feature_vector is not None
            response_data['dominantColors'] = dominant_colors
            # 缩略图 URL
            if thumbnail_path:
                response_data['thumbnailUrl'] = build_absolute_media_url(thumbnail_path, request)

        return Response({
            'code': 200,
            'message': '上传成功',
            'data': response_data,
        })


class OssFileCheckView(APIView):
    """
    文件预检接口（多级去重）
    POST /api/suite/oss/files/check

    支持三级去重：
    1. MD5精确匹配 - 完全相同的文件
    2. 感知哈希匹配 - 压缩/缩放/格式转换后的相似图片
    3. AI特征匹配 - 语义相似的图片（可选）

    前端在上传前调用此接口，传入文件哈希
    如果文件已存在，直接返回文件信息，实现秒传
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        file_hash = request.data.get('file_hash')
        perceptual_hash = request.data.get('perceptual_hash')
        file_size = request.data.get('file_size')
        check_similar = request.data.get('check_similar', True)  # 是否检查相似图片
        similarity_threshold = request.data.get('similarity_threshold', 10)  # 汉明距离阈值

        # 1. MD5精确匹配
        if file_hash:
            existing_file = OssFile.objects.filter(
                file_hash=file_hash,
                is_deleted=False
            ).first()

            if existing_file:
                return self._build_success_response(existing_file, request, 'exact_match', 'MD5精确匹配，秒传成功')

        # 2. 感知哈希相似度匹配（仅图片）
        if perceptual_hash and check_similar:
            similar_files = self._find_similar_by_perceptual_hash(perceptual_hash, similarity_threshold)
            if similar_files:
                # 返回最相似的文件
                best_match = similar_files[0]
                existing_file = OssFile.objects.filter(id=best_match['file_id'], is_deleted=False).first()
                if existing_file:
                    return self._build_success_response(
                        existing_file, request, 'similar_match',
                        f'感知哈希相似匹配（相似度: {best_match["similarity"]:.1%}）'
                    )

        # 文件不存在，需要上传
        return Response({
            'code': 404,
            'message': '文件不存在，需要上传',
            'data': {
                'exists': False,
                'file_hash': file_hash,
                'perceptual_hash': perceptual_hash,
            },
        })

    def _find_similar_by_perceptual_hash(self, target_hash: str, threshold: int = 10) -> list:
        """通过感知哈希查找相似图片"""
        from apps.ai.perceptual_hash import hamming_distance, compute_similarity

        # 获取所有有感知哈希的图片
        files = OssFile.objects.filter(
            perceptual_hash__isnull=False,
            is_deleted=False
        ).values('id', 'perceptual_hash')

        similar_files = []
        for f in files:
            distance = hamming_distance(target_hash, f['perceptual_hash'])
            if distance <= threshold:
                similar_files.append({
                    'file_id': f['id'],
                    'distance': distance,
                    'similarity': compute_similarity(target_hash, f['perceptual_hash']),
                })

        # 按距离排序
        similar_files.sort(key=lambda x: x['distance'])
        return similar_files

    def _build_success_response(self, existing_file, request, match_type: str, message: str):
        """构建成功响应"""
        file_url = build_absolute_media_url(existing_file.path, request)
        response_data = {
            'exists': True,
            'matchType': match_type,  # exact_match, similar_match
            'id': existing_file.id,
            'url': file_url,
            'path': existing_file.path,
            'filename': existing_file.filename,
            'originalFilename': existing_file.name,
            'ext': existing_file.ext,
            'category': existing_file.category,
            'size': existing_file.size,
            'formatSize': existing_file.format_size,
            'contentType': existing_file.content_type,
            'platform': existing_file.platform,
            'tenantId': existing_file.tenant_id,
            'userId': existing_file.user_id,
            'createTime': existing_file.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            'message': message,
        }

        # 添加图片特有字段
        if existing_file.is_image:
            response_data['width'] = existing_file.width
            response_data['height'] = existing_file.height
            response_data['hasFeatures'] = existing_file.has_features
            response_data['dominantColors'] = existing_file.dominant_colors
            if existing_file.thumbnail_path:
                response_data['thumbnailUrl'] = build_absolute_media_url(existing_file.thumbnail_path, request)

        return Response({
            'code': 200,
            'message': message,
            'data': response_data,
        })


# ==================== OSS配置接口 ====================


class OssConfigsPageView(APIView):
    """
    OSS配置分页列表
    POST /suite/oss/configs/page
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        current = request.data.get('current', 1)
        size = request.data.get('size', 10)
        name = request.data.get('name', '')

        queryset = OssConfig.objects.filter(is_deleted=False)
        if name:
            queryset = queryset.filter(name__icontains=name)

        queryset = queryset.order_by('code')

        total = queryset.count()
        start = (current - 1) * size
        end = start + size
        items = queryset[start:end]

        records = []
        for item in items:
            records.append({
                'id': item.id,  # type: ignore
                'name': item.name,
                'code': item.code,
                'type': item.storage_type,
                'endpoint': item.endpoint or '',
                'bucketName': item.bucket_name or '',
                'accessKey': item.access_key or '',
                'secretKey': '******' if item.secret_key else '',
                'domain': item.domain or '',
                'basePath': item.base_path,
                'status': item.status == 1,
                'description': item.description or '',
                'createdTime': item.created_at.strftime('%Y-%m-%d %H:%M:%S') if item.created_at else '',
            })

        return Response({
            'code': 200,
            'message': 'success',
            'data': {
                'records': records,
                'total': total,
                'current': current,
                'size': size,
            },
        })


class OssConfigsCreateView(APIView):
    """
    创建OSS配置
    POST /suite/oss/configs/create
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        data = request.data

        # 检查编码是否已存在
        if OssConfig.objects.filter(code=data.get('code'), is_deleted=False).exists():
            return Response({
                'code': 400,
                'message': '配置编码已存在',
            }, status=400)

        oss_config = OssConfig.objects.create(
            name=data.get('name', ''),
            code=data.get('code', ''),
            storage_type=data.get('type', 'local'),
            endpoint=data.get('endpoint', ''),
            bucket_name=data.get('bucketName', ''),
            access_key=data.get('accessKey', ''),
            secret_key=data.get('secretKey', ''),
            domain=data.get('domain', ''),
            base_path=data.get('basePath', 'uploads'),
            status=1 if data.get('status', True) else 0,
            description=data.get('description', ''),
            created_by=request.user,
        )

        return Response({
            'code': 200,
            'message': '创建成功',
            'data': {
                'id': oss_config.id,  # type: ignore
                'name': oss_config.name,
                'code': oss_config.code,
            },
        })


class OssConfigsModifyView(APIView):
    """
    修改OSS配置
    PUT /suite/oss/configs/{id}/modify
    """
    permission_classes = [IsAuthenticated]

    def put(self, request, pk):
        try:
            oss_config = OssConfig.objects.get(pk=pk, is_deleted=False)
        except OssConfig.DoesNotExist:
            return Response({
                'code': 404,
                'message': '配置不存在',
            }, status=404)

        data = request.data

        # 检查编码是否与其他配置冲突
        if 'code' in data and data['code'] != oss_config.code:
            if OssConfig.objects.filter(code=data['code'], is_deleted=False).exists():
                return Response({
                    'code': 400,
                    'message': '配置编码已存在',
                }, status=400)

        oss_config.name = data.get('name', oss_config.name)
        if 'code' in data:
            oss_config.code = data['code']
        if 'type' in data:
            oss_config.storage_type = data['type']
        oss_config.endpoint = data.get('endpoint', oss_config.endpoint)
        oss_config.bucket_name = data.get('bucketName', oss_config.bucket_name)
        oss_config.access_key = data.get('accessKey', oss_config.access_key)
        if 'secretKey' in data and data['secretKey'] != '******':
            oss_config.secret_key = data['secretKey']
        oss_config.domain = data.get('domain', oss_config.domain)
        oss_config.base_path = data.get('basePath', oss_config.base_path)
        if 'status' in data:
            oss_config.status = 1 if data['status'] else 0
        oss_config.description = data.get('description', oss_config.description)
        oss_config.updated_by = request.user
        oss_config.save()

        return Response({
            'code': 200,
            'message': '修改成功',
        })


class OssConfigsDeleteView(APIView):
    """
    删除OSS配置
    DELETE /suite/oss/configs/{id}
    """
    permission_classes = [IsAuthenticated]

    def delete(self, request, pk):
        try:
            oss_config = OssConfig.objects.get(pk=pk, is_deleted=False)
            oss_config.is_deleted = True
            oss_config.updated_by = request.user
            oss_config.save()
        except OssConfig.DoesNotExist:
            pass

        return Response({
            'code': 200,
            'message': '删除成功',
        })


# ==================== OSS文件管理接口 ====================


class OssFilesPageView(APIView):
    """
    文件分页列表
    GET /suite/oss/files
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        current = int(request.query_params.get('current', 1))
        size = int(request.query_params.get('size', 10))
        name = request.query_params.get('name', '')
        category = request.query_params.get('category', '')
        tenant_id = request.query_params.get('tenantId', '')
        user_id = request.query_params.get('userId', '')
        content_type = request.query_params.get('contentType', '')

        queryset = OssFile.objects.filter(is_deleted=False)

        # 按文件名筛选
        if name:
            queryset = queryset.filter(name__icontains=name)

        # 按分类筛选
        if category:
            queryset = queryset.filter(category=category.upper())

        # 按租户筛选
        if tenant_id:
            queryset = queryset.filter(tenant_id=tenant_id)

        # 按用户筛选
        if user_id:
            queryset = queryset.filter(user_id=user_id)

        # 按内容类型筛选
        if content_type:
            queryset = queryset.filter(content_type__icontains=content_type)

        # 排序
        queryset = queryset.order_by('-created_at')

        total = queryset.count()
        start = (current - 1) * size
        end = start + size
        items = queryset[start:end]

        # 构建返回数据
        records = []
        for item in items:
            # 动态生成完整URL
            file_url = build_absolute_media_url(item.path, request) if item.path else ''

            record = {
                'id': item.id,  # type: ignore
                'name': item.name,
                'originalFilename': item.name,
                'filename': item.filename,
                'ext': item.ext,
                'path': item.path,
                'url': file_url,
                'size': item.size,
                'formatSize': item.format_size,
                'contentType': item.content_type,
                'category': item.category,
                'platform': item.platform,
                'tenantId': item.tenant_id,
                'userId': item.user_id,
                'createTime': item.created_at.strftime('%Y-%m-%d %H:%M:%S') if item.created_at else '',
                'createName': item.created_by.username if item.created_by else '',
            }

            # 添加缩略图 URL
            if item.thumbnail_path:
                record['thumbnailUrl'] = build_absolute_media_url(item.thumbnail_path, request)
            elif item.is_image:
                # 图片没有缩略图时使用原图
                record['thumbnailUrl'] = file_url

            # 添加图片尺寸信息
            if item.width:
                record['width'] = item.width
            if item.height:
                record['height'] = item.height

            # 添加 AI 特征状态
            if item.has_features:
                record['hasFeatures'] = True
                record['dominantColors'] = item.dominant_colors

            records.append(record)

        return Response({
            'code': 200,
            'message': 'success',
            'data': {
                'records': records,
                'total': total,
                'current': current,
                'size': size,
            },
        })


class OssFilesRenameView(APIView):
    """
    重命名文件
    PUT /suite/oss/files/{id}/name
    """
    permission_classes = [IsAuthenticated]

    def put(self, request, pk):
        new_name = request.data.get('name', '')
        if not new_name:
            return Response({
                'code': 400,
                'message': '文件名不能为空',
            }, status=400)

        try:
            oss_file = OssFile.objects.get(pk=pk, is_deleted=False)
            oss_file.name = new_name
            oss_file.updated_by = request.user
            oss_file.save()

            return Response({
                'code': 200,
                'message': '重命名成功',
            })
        except OssFile.DoesNotExist:
            return Response({
                'code': 404,
                'message': '文件不存在',
            }, status=404)


class OssFilesDeleteView(APIView):
    """
    删除文件
    DELETE /suite/oss/files/{id}
    """
    permission_classes = [IsAuthenticated]

    def delete(self, request, pk):
        try:
            oss_file = OssFile.objects.get(pk=pk, is_deleted=False)

            # 删除磁盘上的文件
            from django.core.files.storage import default_storage
            if oss_file.path and default_storage.exists(oss_file.path):
                default_storage.delete(oss_file.path)

            # 逻辑删除数据库记录
            oss_file.is_deleted = True
            oss_file.updated_by = request.user
            oss_file.save()

            return Response({
                'code': 200,
                'message': '删除成功',
            })
        except OssFile.DoesNotExist:
            return Response({
                'code': 404,
                'message': '文件不存在',
            }, status=404)


# ==================== 租户字典接口 ====================

class IamTenantDictListView(APIView):
    """
    租户字典类型列表
    GET /iam/tenant-dict/list
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        items = DictType.objects.filter(is_deleted=False).order_by('-created_at')
        
        data = []
        for item in items:
            dict_type = 0 if item.tenant_id is None else 1
            data.append({
                'id': item.id,  # type: ignore
                'name': item.name,
                'code': item.code,
                'type': dict_type,
                'status': item.status,
                'description': item.description or '',
                'sequence': 0,
            })
        
        return Response({
            'code': 200,
            'message': 'success',
            'data': data,
        })


class IamTenantDictItemsView(APIView):
    """
    租户字典数据项列表
    GET /iam/tenant-dict/items
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        parent_id = request.query_params.get('parentId')
        
        if not parent_id:
            return Response({
                'code': 200,
                'message': 'success',
                'data': {
                    'current': 1,
                    'size': 10,
                    'total': 0,
                    'records': [],
                },
            })
        
        try:
            dict_type = DictType.objects.get(id=parent_id, is_deleted=False)
            items = DictData.objects.filter(
                dict_type=dict_type,
                is_deleted=False
            ).order_by('sort')
            
            records = []
            for item in items:
                records.append({
                    'id': item.id,  # type: ignore
                    'parentId': parent_id,
                    'name': item.label,
                    'code': item.value,
                    'status': item.status,
                    'sequence': item.sort,
                    'description': '',
                })
            
            return Response({
                'code': 200,
                'message': 'success',
                'data': {
                    'current': 1,
                    'size': 100,
                    'total': len(records),
                    'records': records,
                },
            })
        except DictType.DoesNotExist:
            return Response({
                'code': 200,
                'message': 'success',
                'data': {
                    'current': 1,
                    'size': 10,
                    'total': 0,
                    'records': [],
                },
            })


class IamTenantDictCreateView(APIView):
    """
    创建租户字典类型
    POST /iam/tenant-dict/create
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        data = request.data
        
        dict_type = DictType.objects.create(
            name=data.get('name', ''),
            code=data.get('code', ''),
            description=data.get('description', ''),
            status=data.get('status', 1),
            tenant_id=request.user.tenant_id,
        )
        
        return Response({
            'id': dict_type.id,  # type: ignore
            'name': dict_type.name,
            'code': dict_type.code,
        })


class IamTenantDictModifyView(APIView):
    """
    修改租户字典类型
    PUT /iam/tenant-dict/{id}/modify
    """
    permission_classes = [IsAuthenticated]

    def put(self, request, pk):
        try:
            dict_type = DictType.objects.get(pk=pk, is_deleted=False)
        except DictType.DoesNotExist:
            return Response({
                'code': 404,
                'message': '字典类型不存在',
            }, status=404)
        
        data = request.data
        
        if 'name' in data:
            dict_type.name = data['name']
        if 'description' in data:
            dict_type.description = data['description']
        if 'status' in data:
            dict_type.status = data['status']
        
        dict_type.save()
        
        return Response({
            'id': dict_type.id,  # type: ignore
            'name': dict_type.name,
        })


class IamTenantDictDeleteView(APIView):
    """
    删除租户字典类型
    DELETE /iam/tenant-dict/{id}
    """
    permission_classes = [IsAuthenticated]

    def delete(self, request, pk):
        try:
            dict_type = DictType.objects.get(pk=pk, is_deleted=False)
            dict_type.is_deleted = True
            dict_type.save()
            
            # 同时删除字典数据
            DictData.objects.filter(dict_type=dict_type).update(is_deleted=True)
            
            return Response({
                'code': 200,
                'message': '删除成功',
            })
        except DictType.DoesNotExist:
            return Response({
                'code': 404,
                'message': '字典类型不存在',
            }, status=404)


class IamTenantDictItemCreateView(APIView):
    """
    创建租户字典数据项
    POST /iam/tenant-dict/create
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        data = request.data
        parent_id = data.get('parentId')
        
        if not parent_id:
            return Response({
                'code': 400,
                'message': '缺少 parentId 参数',
            }, status=400)
        
        try:
            dict_type = DictType.objects.get(id=parent_id, is_deleted=False)
            
            dict_data = DictData.objects.create(
                dict_type=dict_type,
                label=data.get('name', ''),
                value=data.get('code', ''),
                sort=data.get('sequence', 0),
                status=data.get('status', 1),
            )
            
            return Response({
                'id': dict_data.id,  # type: ignore
                'name': dict_data.label,
                'code': dict_data.value,
            })
        except DictType.DoesNotExist:
            return Response({
                'code': 404,
                'message': '字典类型不存在',
            }, status=404)


class IamTenantDictItemModifyView(APIView):
    """
    修改租户字典数据项
    PUT /iam/tenant-dict/{id}/modify
    """
    permission_classes = [IsAuthenticated]

    def put(self, request, pk):
        try:
            dict_data = DictData.objects.get(pk=pk, is_deleted=False)
        except DictData.DoesNotExist:
            return Response({
                'code': 404,
                'message': '字典数据不存在',
            }, status=404)
        
        data = request.data
        
        if 'name' in data:
            dict_data.label = data['name']
        if 'code' in data:
            dict_data.value = data['code']
        if 'sequence' in data:
            dict_data.sort = data['sequence']
        if 'status' in data:
            dict_data.status = data['status']
        
        dict_data.save()
        
        return Response({
            'id': dict_data.id,  # type: ignore
        })


class IamTenantDictItemDeleteView(APIView):
    """
    删除租户字典数据项
    DELETE /iam/tenant-dict/{id}
    """
    permission_classes = [IsAuthenticated]

    def delete(self, request, pk):
        try:
            dict_data = DictData.objects.get(pk=pk, is_deleted=False)
            dict_data.is_deleted = True
            dict_data.save()
            
            return Response({
                'code': 200,
                'message': '删除成功',
            })
        except DictData.DoesNotExist:
            return Response({
                'code': 404,
                'message': '字典数据不存在',
            }, status=404)


# ==================== 数据库实例接口 ====================

class IamDbInstancesPageView(APIView):
    """
    数据库实例分页列表
    GET /iam/db-instances/page
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        current = int(request.query_params.get('current', 1))
        size = int(request.query_params.get('size', 10))
        name = request.query_params.get('name', '')
        db_type = request.query_params.get('dbType', '')
        
        # 模拟数据（实际项目中应该从数据库查询）
        all_items = [
            {
                'id': 1,
                'name': '本地MySQL',
                'dbType': 'mysql',
                'jdbcUrl': 'jdbc:mysql://localhost:3306/wemirr?useUnicode=true&characterEncoding=utf8',
                'username': 'root',
                'driverClassName': 'com.mysql.cj.jdbc.Driver',
                'status': True,
                'description': '本地开发数据库',
                'createdTime': '2024-01-01 00:00:00',
            },
            {
                'id': 2,
                'name': '本地PostgreSQL',
                'dbType': 'postgresql',
                'jdbcUrl': 'jdbc:postgresql://localhost:5432/wemirr',
                'username': 'postgres',
                'driverClassName': 'org.postgresql.Driver',
                'status': True,
                'description': 'PostgreSQL测试数据库',
                'createdTime': '2024-01-02 00:00:00',
            },
        ]
        
        # 过滤
        if name:
            all_items = [item for item in all_items if name.lower() in item['name'].lower()]
        if db_type:
            all_items = [item for item in all_items if item['dbType'] == db_type]
        
        total = len(all_items)
        start = (current - 1) * size
        end = start + size
        records = all_items[start:end]
        
        return Response({
            'code': 200,
            'message': 'success',
            'data': {
                'current': current,
                'size': size,
                'total': total,
                'records': records,
            },
        })


class IamDbInstancesActiveView(APIView):
    """
    活跃的数据库实例列表
    GET /iam/db-instances/active
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        # 返回活跃的数据库实例
        items = [
            {'id': 1, 'name': '本地MySQL'},
            {'id': 2, 'name': '本地PostgreSQL'},
        ]
        return Response({
            'code': 200,
            'message': 'success',
            'data': items,
        })


class IamDbInstancesCreateView(APIView):
    """
    创建数据库实例
    POST /iam/db-instances/create
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        # 模拟创建（实际项目中应该保存到数据库）
        return Response({
            'id': 3,
            'name': request.data.get('name', ''),
        })


class IamDbInstancesModifyView(APIView):
    """
    修改数据库实例
    PUT /iam/db-instances/{id}/modify
    """
    permission_classes = [IsAuthenticated]

    def put(self, request, pk):
        return Response({
            'id': pk,
            'name': request.data.get('name', ''),
        })


class IamDbInstancesDeleteView(APIView):
    """
    删除数据库实例
    DELETE /iam/db-instances/{id}
    """
    permission_classes = [IsAuthenticated]

    def delete(self, request, pk):
        return Response({
            'code': 200,
            'message': '删除成功',
        })


# ==================== AI 图像识别接口 ====================

class OssFileSearchByImageView(APIView):
    """
    AI 以图搜图接口
    POST /api/suite/oss/files/search-by-image

    参数:
    - image: 上传的图片文件（必填）
    - min_similarity: 最小相似度阈值（默认 0.3）
    - max_results: 最大返回结果数（默认 20）
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        import os
        import tempfile

        image_file = request.FILES.get('image')
        if not image_file:
            return Response({
                'code': 400,
                'message': '请上传图片文件',
                'data': None,
            }, status=400)

        # 获取搜索参数
        min_similarity = float(request.data.get('min_similarity', 0.3))
        max_results = int(request.data.get('max_results', 20))

        # 保存到临时文件
        with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(image_file.name)[1]) as temp_file:
            for chunk in image_file.chunks():
                temp_file.write(chunk)
            temp_path = temp_file.name

        try:
            # 提取查询图片的特征
            from apps.ai.image_features import get_extractor
            from apps.ai.similarity_matcher import get_matcher

            extractor = get_extractor()
            if not extractor.is_available():
                return Response({
                    'code': 503,
                    'message': 'AI 模型不可用，请检查 CLIP 模型是否正确安装',
                    'data': None,
                }, status=503)

            query_features = extractor.extract_all_features(temp_path)

            if not query_features or not query_features.get('feature_vector'):
                return Response({
                    'code': 400,
                    'message': '无法提取图片特征',
                    'data': None,
                }, status=400)

            # 获取数据库中已有特征的图片
            queryset = OssFile.objects.filter(
                feature_vector__isnull=False,
                is_deleted=False,
                category='IMAGE'
            )

            # 计算相似度
            matcher = get_matcher()
            scored_files = []

            for oss_file in queryset:
                file_features = {
                    'id': oss_file.id,  # type: ignore  # type: ignore
                    'feature_vector': oss_file.feature_vector,
                    'dominant_colors': oss_file.dominant_colors,
                    'shape_features': oss_file.shape_features,
                    'texture_features': oss_file.texture_features
                }

                # 使用加权相似度计算
                weights = {
                    'clip': 0.5,
                    'color': 0.2,
                    'shape': 0.15,
                    'texture': 0.15
                }

                similarity_result = matcher.overall_similarity(
                    query_features,
                    file_features,
                    weights=weights
                )

                overall_score = similarity_result['overall']

                if overall_score >= min_similarity:
                    # 构建文件 URL
                    file_url = build_absolute_media_url(oss_file.path, request)
                    
                    scored_files.append({
                        'id': oss_file.id,  # type: ignore  # type: ignore
                        'name': oss_file.name,
                        'url': file_url,
                        'size': oss_file.size,
                        'formatSize': oss_file.format_size,
                        'width': oss_file.width,
                        'height': oss_file.height,
                        'category': oss_file.category,
                        'similarityScore': overall_score,
                        'similarityDetails': similarity_result['details'],
                        'dominantColors': oss_file.dominant_colors,
                        'createTime': oss_file.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                    })

            # 按相似度排序
            scored_files.sort(key=lambda x: x['similarityScore'], reverse=True)
            scored_files = scored_files[:max_results]

            return Response({
                'code': 200,
                'message': f'找到 {len(scored_files)} 个相似的图片',
                'data': scored_files,
            })

        except Exception as e:
            import logging
            logging.getLogger(__name__).error(f'以图搜图失败: {e}')
            return Response({
                'code': 500,
                'message': f'搜索失败: {str(e)}',
                'data': None,
            }, status=500)
        finally:
            # 清理临时文件
            if os.path.exists(temp_path):
                os.unlink(temp_path)


class OssFileExtractFeaturesView(APIView):
    """
    为指定文件提取 AI 特征
    POST /api/suite/oss/files/{id}/extract-features
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        import os
        from django.conf import settings

        try:
            oss_file = OssFile.objects.get(pk=pk, is_deleted=False)
        except OssFile.DoesNotExist:
            return Response({
                'code': 404,
                'message': '文件不存在',
                'data': None,
            }, status=404)

        # 只处理图片文件
        if oss_file.category != 'IMAGE' and not oss_file.content_type.startswith('image/'):
            return Response({
                'code': 400,
                'message': '只支持图片文件',
                'data': None,
            }, status=400)

        # 获取本地文件路径
        local_path = os.path.join(settings.MEDIA_ROOT, oss_file.path)
        if not os.path.exists(local_path):
            return Response({
                'code': 404,
                'message': '文件不存在',
                'data': None,
            }, status=404)

        try:
            from apps.ai.image_features import get_extractor

            extractor = get_extractor()
            if not extractor.is_available():
                return Response({
                    'code': 503,
                    'message': 'AI 模型不可用',
                    'data': None,
                }, status=503)

            features = extractor.extract_all_features(local_path)

            if features:
                oss_file.feature_vector = features.get('feature_vector')
                oss_file.feature_vector_dim = features.get('feature_vector_dim')
                oss_file.dominant_colors = features.get('dominant_colors')
                oss_file.shape_features = features.get('shape_features')
                oss_file.texture_features = features.get('texture_features')
                oss_file.feature_extracted_at = timezone.now()
                oss_file.save()

                return Response({
                    'code': 200,
                    'message': '特征提取成功',
                    'data': {
                        'id': oss_file.id,  # type: ignore  # type: ignore
                        'hasFeatures': True,
                        'featureVectorDim': oss_file.feature_vector_dim,
                        'dominantColors': oss_file.dominant_colors,
                    },
                })
            else:
                return Response({
                    'code': 500,
                    'message': '特征提取失败',
                    'data': None,
                }, status=500)

        except Exception as e:
            return Response({
                'code': 500,
                'message': f'特征提取失败: {str(e)}',
                'data': None,
            }, status=500)


class OssFileBatchExtractFeaturesView(APIView):
    """
    批量提取图片特征
    POST /api/suite/oss/files/batch-extract-features
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        import os
        from django.conf import settings

        batch_size = int(request.data.get('batch_size', 50))

        queryset = OssFile.objects.filter(
            feature_vector__isnull=True,
            is_deleted=False,
            category='IMAGE'
        )[:batch_size]

        success_count = 0
        failed_count = 0
        failed_files = []

        from apps.ai.image_features import get_extractor
        extractor = get_extractor()

        if not extractor.is_available():
            return Response({
                'code': 503,
                'message': 'AI 模型不可用',
                'data': None,
            }, status=503)

        for oss_file in queryset:
            try:
                local_path = os.path.join(settings.MEDIA_ROOT, oss_file.path)

                if not os.path.exists(local_path):
                    failed_count += 1
                    failed_files.append(oss_file.name)
                    continue

                features = extractor.extract_all_features(local_path)

                if features:
                    oss_file.feature_vector = features.get('feature_vector')
                    oss_file.feature_vector_dim = features.get('feature_vector_dim')
                    oss_file.dominant_colors = features.get('dominant_colors')
                    oss_file.shape_features = features.get('shape_features')
                    oss_file.texture_features = features.get('texture_features')
                    oss_file.feature_extracted_at = timezone.now()
                    oss_file.save()
                    success_count += 1
                else:
                    failed_count += 1
                    failed_files.append(oss_file.name)

            except Exception as e:
                failed_count += 1
                failed_files.append(oss_file.name)

        total_count = OssFile.objects.filter(
            feature_vector__isnull=True,
            is_deleted=False,
            category='IMAGE'
        ).count()

        return Response({
            'code': 200,
            'message': f'批量提取完成：成功 {success_count} 个，失败 {failed_count} 个',
            'data': {
                'total': total_count,
                'remaining': total_count - (success_count + failed_count),
                'totalProcessed': success_count + failed_count,
                'successCount': success_count,
                'failedCount': failed_count,
                'failedFiles': failed_files
            },
        })


class OssFileClipStatusView(APIView):
    """
    CLIP 模型状态
    GET /api/suite/oss/files/clip-status
    """
    permission_classes = []  # 无需认证，允许公开访问

    def get(self, request):
        from apps.ai.clip_loader import get_clip_status
        status_info = get_clip_status()
        return Response({
            'code': 200,
            'message': 'success',
            'data': status_info,
        })


class OssFileGenerateThumbnailView(APIView):
    """
    为指定文件生成缩略图
    POST /api/suite/oss/files/{id}/generate-thumbnail
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        import os
        from django.conf import settings
        from PIL import Image as PILImage

        try:
            oss_file = OssFile.objects.get(pk=pk, is_deleted=False)
        except OssFile.DoesNotExist:
            return Response({
                'code': 404,
                'message': '文件不存在',
                'data': None,
            }, status=404)

        # 只处理图片文件
        if not oss_file.is_image:
            return Response({
                'code': 400,
                'message': '只支持图片文件',
                'data': None,
            }, status=400)

        # 获取本地文件路径
        local_path = os.path.join(settings.MEDIA_ROOT, oss_file.path)
        if not os.path.exists(local_path):
            return Response({
                'code': 404,
                'message': '文件不存在',
                'data': None,
            }, status=404)

        try:
            with PILImage.open(local_path) as img:
                # 生成缩略图
                thumbnail_size = (200, 200)
                img_thumb = img.copy()
                img_thumb.thumbnail(thumbnail_size, PILImage.Resampling.LANCZOS)

                # 生成缩略图文件名
                thumb_filename = f"thumb_{oss_file.filename}"
                thumb_dir = os.path.dirname(local_path)
                thumb_path = os.path.join(thumb_dir, thumb_filename)

                # 保存缩略图
                if img_thumb.mode in ('RGBA', 'P'):
                    img_thumb = img_thumb.convert('RGB')

                img_thumb.save(thumb_path, quality=85, optimize=True)

                # 更新数据库
                upload_dir = os.path.dirname(oss_file.path)
                oss_file.thumbnail_path = os.path.join(upload_dir, thumb_filename)
                oss_file.thumbnail_width, oss_file.thumbnail_height = img_thumb.size
                oss_file.save()

                return Response({
                    'code': 200,
                    'message': '缩略图生成成功',
                    'data': {
                        'id': oss_file.id,  # type: ignore  # type: ignore
                        'thumbnailUrl': build_absolute_media_url(oss_file.thumbnail_path or '', request),
                        'thumbnailWidth': oss_file.thumbnail_width,
                        'thumbnailHeight': oss_file.thumbnail_height,
                    },
                })

        except Exception as e:
            return Response({
                'code': 500,
                'message': f'缩略图生成失败: {str(e)}',
                'data': None,
            }, status=500)


class OssFileBatchGenerateThumbnailsView(APIView):
    """
    批量生成图片缩略图
    POST /api/suite/oss/files/batch-generate-thumbnails
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        import os
        from django.conf import settings
        from PIL import Image as PILImage

        batch_size = int(request.data.get('batch_size', 50))

        # 获取没有缩略图的图片文件
        queryset = OssFile.objects.filter(
            thumbnail_path__isnull=True,
            is_deleted=False,
            category='IMAGE'
        )[:batch_size]

        success_count = 0
        failed_count = 0
        failed_files = []

        for oss_file in queryset:
            try:
                local_path = os.path.join(settings.MEDIA_ROOT, oss_file.path)

                if not os.path.exists(local_path):
                    failed_count += 1
                    failed_files.append(oss_file.name)
                    continue

                with PILImage.open(local_path) as img:
                    thumbnail_size = (200, 200)
                    img_thumb = img.copy()
                    img_thumb.thumbnail(thumbnail_size, PILImage.Resampling.LANCZOS)

                    thumb_filename = f"thumb_{oss_file.filename}"
                    thumb_dir = os.path.dirname(local_path)
                    thumb_path = os.path.join(thumb_dir, thumb_filename)

                    if img_thumb.mode in ('RGBA', 'P'):
                        img_thumb = img_thumb.convert('RGB')

                    img_thumb.save(thumb_path, quality=85, optimize=True)

                    upload_dir = os.path.dirname(oss_file.path)
                    oss_file.thumbnail_path = os.path.join(upload_dir, thumb_filename)
                    oss_file.thumbnail_width, oss_file.thumbnail_height = img_thumb.size
                    oss_file.save()
                    success_count += 1

            except Exception as e:
                failed_count += 1
                failed_files.append(oss_file.name)

        return Response({
            'code': 200,
            'message': f'批量生成完成：成功 {success_count} 个，失败 {failed_count} 个',
            'data': {
                'totalProcessed': success_count + failed_count,
                'successCount': success_count,
                'failedCount': failed_count,
                'failedFiles': failed_files
            },
        })


class OssFileUpdateThumbnailView(APIView):
    """
    更新文件预览图（缩略图）
    POST /api/suite/oss/files/{id}/update-thumbnail

    允许用户上传自定义图片作为文件的预览图
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        import os
        from django.conf import settings
        from PIL import Image as PILImage

        try:
            oss_file = OssFile.objects.get(pk=pk, is_deleted=False)
        except OssFile.DoesNotExist:
            return Response({
                'code': 404,
                'message': '文件不存在',
                'data': None,
            }, status=404)

        # 获取上传的预览图文件
        thumbnail_file = request.FILES.get('thumbnail')
        if not thumbnail_file:
            return Response({
                'code': 400,
                'message': '请上传预览图文件',
                'data': None,
            }, status=400)

        # 验证文件类型
        content_type = thumbnail_file.content_type or ''
        if not content_type.startswith('image/'):
            return Response({
                'code': 400,
                'message': '预览图必须是图片文件',
                'data': None,
            }, status=400)

        try:
            # 读取上传的图片
            img = PILImage.open(thumbnail_file)
            if img.mode in ('RGBA', 'P'):
                img = img.convert('RGB')

            # 生成缩略图尺寸
            thumbnail_size = (200, 200)
            img_thumb = img.copy()
            img_thumb.thumbnail(thumbnail_size, PILImage.Resampling.LANCZOS)

            # 确定存储路径 - 缩略图始终使用 .jpg 扩展名
            upload_dir = os.path.dirname(oss_file.path)
            # 使用原文件名（去掉扩展名）+ _thumb.jpg
            base_name = os.path.splitext(oss_file.filename)[0]
            thumb_filename = f"{base_name}_thumb.jpg"
            thumb_dir = os.path.join(settings.MEDIA_ROOT, upload_dir)
            thumb_path = os.path.join(thumb_dir, thumb_filename)

            # 确保目录存在
            os.makedirs(thumb_dir, exist_ok=True)

            # 保存缩略图
            img_thumb.save(thumb_path, 'JPEG', quality=85, optimize=True)

            # 更新数据库
            oss_file.thumbnail_path = os.path.join(upload_dir, thumb_filename)
            oss_file.thumbnail_width, oss_file.thumbnail_height = img_thumb.size
            oss_file.save()

            # 计算感知哈希
            perceptual_hash = None
            try:
                from apps.ai.perceptual_hash import get_perceptual_hash_from_pil
                perceptual_hash = get_perceptual_hash_from_pil(img_thumb)
                if perceptual_hash:
                    oss_file.perceptual_hash = perceptual_hash
                    oss_file.save()
            except Exception:
                pass  # 感知哈希计算失败不影响主流程

            return Response({
                'code': 200,
                'message': '预览图更新成功',
                'data': {
                    'id': oss_file.id,  # type: ignore  # type: ignore
                    'thumbnailUrl': build_absolute_media_url(oss_file.thumbnail_path or '', request),
                    'thumbnailWidth': oss_file.thumbnail_width,
                    'thumbnailHeight': oss_file.thumbnail_height,
                },
            })

        except Exception as e:
            return Response({
                'code': 500,
                'message': f'预览图更新失败: {str(e)}',
                'data': None,
            }, status=500)


class OssFileDeleteThumbnailView(APIView):
    """
    删除文件预览图（缩略图）
    DELETE /api/suite/oss/files/{id}/thumbnail
    """
    permission_classes = [IsAuthenticated]

    def delete(self, request, pk):
        import os
        from django.conf import settings

        try:
            oss_file = OssFile.objects.get(pk=pk, is_deleted=False)
        except OssFile.DoesNotExist:
            return Response({
                'code': 404,
                'message': '文件不存在',
                'data': None,
            }, status=404)

        if not oss_file.thumbnail_path:
            return Response({
                'code': 400,
                'message': '该文件没有预览图',
                'data': None,
            }, status=400)

        try:
            # 删除物理文件
            thumb_path = os.path.join(settings.MEDIA_ROOT, oss_file.thumbnail_path)
            if os.path.exists(thumb_path):
                os.remove(thumb_path)

            # 更新数据库
            oss_file.thumbnail_path = None
            oss_file.thumbnail_width = None
            oss_file.thumbnail_height = None
            oss_file.save()

            return Response({
                'code': 200,
                'message': '预览图删除成功',
                'data': None,
            })

        except Exception as e:
            return Response({
                'code': 500,
                'message': f'预览图删除失败: {str(e)}',
                'data': None,
            }, status=500)


print("Compat views loaded successfully!")