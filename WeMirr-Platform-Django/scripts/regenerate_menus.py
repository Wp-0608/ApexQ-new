"""
WeMirr Platform Django - 重新生成菜单数据
根据前端页面结构生成完整的菜单
"""
import os
import sys

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.development')

import django
django.setup()

from django.db import transaction
from apps.rbac.models import Menu


# 完整的菜单数据结构
MENUS_DATA = [
    # ==================== 平台管理 ====================
    {
        'id': '1',
        'name': '平台管理',
        'code': '/plat',
        'path': '/plat',
        'component': 'BasicLayout',
        'icon': 'clarity:thin-client-line',
        'sort': 0,
        'menu_type': 0,
        'children': [
            {
                'id': '104',
                'name': '租户管理',
                'code': '/plat/tenant',
                'path': '/plat/tenant',
                'component': '',
                'icon': 'ant-design:code-sandbox-outlined',
                'sort': 104,
                'menu_type': 0,
                'children': [
                    {'id': '10401', 'name': '租户中心', 'code': '/plat/tenant/list', 'path': '/plat/tenant/list', 'component': 'wemirr/platform/tenant/index', 'icon': 'ant-design:code-sandbox-outlined', 'sort': 10401, 'menu_type': 1, 'permission': 'tenant:list'},
                    {'id': '10402', 'name': '多数据源', 'code': '/plat/db/list', 'path': '/plat/db/list', 'component': 'wemirr/platform/db/index', 'icon': 'ant-design:database-filled', 'sort': 10402, 'menu_type': 1},
                ]
            },
            {
                'id': '105',
                'name': '套餐管理',
                'code': '/plat/plan',
                'path': '/plat/plan',
                'component': '',
                'icon': 'icon-park-outline:ad-product',
                'sort': 105,
                'menu_type': 0,
                'children': [
                    {'id': '10501', 'name': '套餐定义', 'code': '/platform/plan/definition', 'path': '/platform/plan/definition', 'component': 'wemirr/platform/plan/definition/index', 'icon': 'fluent-mdl2:product-list', 'sort': 1, 'menu_type': 1, 'permission': 'plat:plan:definition'},
                    {'id': '10503', 'name': '套餐订阅', 'code': '/platform/plan/subscribe', 'path': '/platform/plan/subscribe', 'component': 'wemirr/platform/plan/subscribe/index', 'icon': 'material-symbols:package-2-sharp', 'sort': 3, 'menu_type': 1, 'permission': 'plat:plan:subscribe'},
                ]
            },
            {
                'id': '107',
                'name': '数据配置',
                'code': '/plat/setting',
                'path': '/plat/setting',
                'component': '',
                'icon': 'file-icons:config-coffeescript',
                'sort': 107,
                'menu_type': 0,
                'children': [
                    {'id': '10706', 'name': '数据字典', 'code': '/plat/setting/dict', 'path': '/plat/setting/dict', 'component': 'wemirr/platform/basic/dict/index', 'icon': 'bx-bxs-data', 'sort': 10706, 'menu_type': 1, 'permission': 'dict:list'},
                    {'id': '10707', 'name': '地区信息', 'code': '/plat/setting/area', 'path': '/plat/setting/area', 'component': 'wemirr/platform/basic/area/index', 'icon': 'ant-design:area-chart-outlined', 'sort': 10707, 'menu_type': 1},
                ]
            },
            {
                'id': '350',
                'name': '安全中心',
                'code': '/plat/security',
                'path': '/plat/security',
                'component': '',
                'icon': 'carbon-application',
                'sort': 350,
                'menu_type': 0,
                'children': [
                    {'id': '35003', 'name': '应用管理', 'code': '/plat/app', 'path': '/plat/app', 'component': 'wemirr/platform/security/app/index', 'icon': 'streamline:application-add-solid', 'sort': 35003, 'menu_type': 1, 'permission': 'plat:app:page'},
                    {'id': '35005', 'name': '菜单管理', 'code': '/plat/menu', 'path': '/plat/menu', 'component': 'wemirr/platform/security/menu/index', 'icon': 'ant-design:menu-unfold-outlined', 'sort': 35005, 'menu_type': 1, 'permission': 'sys:menu:page'},
                ]
            },
        ]
    },
    # ==================== 系统管理 ====================
    {
        'id': '3',
        'name': '系统管理',
        'code': '/sys',
        'path': '/sys',
        'component': 'BasicLayout',
        'icon': 'ant-design:dashboard-filled',
        'sort': 3,
        'menu_type': 0,
        'children': [
            {
                'id': '301',
                'name': '组织架构',
                'code': '/sys/structure',
                'path': '/sys/structure',
                'component': '',
                'icon': 'ant-design:user-outlined',
                'sort': 301,
                'menu_type': 0,
                'children': [
                    {'id': '30101', 'name': '用户管理', 'code': '/sys/user', 'path': '/sys/user', 'component': 'wemirr/system/user/index', 'icon': 'heroicons-outline:user-group', 'sort': 30101, 'menu_type': 1, 'permission': 'sys:user:page'},
                    {'id': '30102', 'name': '机构管理', 'code': '/sys/org', 'path': '/sys/org', 'component': 'wemirr/system/org/index', 'icon': 'codicon-organization', 'sort': 30102, 'menu_type': 1, 'permission': 'sys:org:page'},
                    {'id': '30103', 'name': '岗位管理', 'code': '/sys/position', 'path': '/sys/position', 'component': 'wemirr/system/position/index', 'icon': 'ant-design:usergroup-add-outlined', 'sort': 30103, 'menu_type': 1, 'permission': 'sys:position:page'},
                ]
            },
            {
                'id': '302',
                'name': '权限管理',
                'code': '/sys/auth',
                'path': '/sys/auth',
                'component': '',
                'icon': 'ant-design:security-scan-outlined',
                'sort': 302,
                'menu_type': 0,
                'children': [
                    {'id': '30202', 'name': '角色管理', 'code': '/system/role', 'path': '/system/role', 'component': 'wemirr/system/auth/role/index', 'icon': 'eos-icons:role-binding-outlined', 'sort': 30202, 'menu_type': 1, 'permission': 'sys:role:page'},
                ]
            },
            {
                'id': '303',
                'name': '设置中心',
                'code': '/sys/setting',
                'path': '/sys/setting',
                'component': '',
                'icon': 'file-icons:config-coffeescript',
                'sort': 303,
                'menu_type': 0,
                'children': [
                    {'id': '30301', 'name': '租户字典', 'code': '/sys/basic-dict', 'path': '/sys/basic-dict', 'component': 'wemirr/system/basic/dict/index', 'icon': 'bx-bxs-data', 'sort': 30301, 'menu_type': 1, 'permission': 'tenant:dict:list'},
                    {'id': '30303', 'name': '语言管理', 'code': '/sys/basic-i18n', 'path': '/sys/basic-i18n', 'component': 'wemirr/system/basic/i18n/index', 'icon': 'cil:language', 'sort': 30303, 'menu_type': 1, 'permission': 'i18n:page'},
                ]
            },
            {
                'id': '306',
                'name': '消息管理',
                'code': '/sys/message',
                'path': '/sys/message',
                'component': '',
                'icon': 'mi:message',
                'sort': 306,
                'menu_type': 0,
                'children': [
                    {'id': '30604', 'name': '通道设置', 'code': '/sys/message/channel-setting', 'path': '/sys/message/channel-setting', 'component': 'wemirr/system/message/setting/index', 'icon': 'fluent:channel-48-regular', 'sort': 30604, 'menu_type': 1, 'permission': 'message:channel:setting'},
                    {'id': '30605', 'name': '消息模板', 'code': '/sys/message/template', 'path': '/sys/message/template', 'component': 'wemirr/system/message/template', 'icon': 'fluent:mail-template-24-regular', 'sort': 30605, 'menu_type': 1, 'permission': 'message:template:page'},
                    {'id': '30606', 'name': '消息列表', 'code': '/sys/message/list', 'path': '/sys/message/list', 'component': 'wemirr/system/message/message-list', 'icon': 'mdi:envelope-outline', 'sort': 30606, 'menu_type': 1, 'permission': 'message:list'},
                    {'id': '30607', 'name': '消息推送', 'code': '/sys/message/publish', 'path': '/sys/message/publish', 'component': 'wemirr/system/message/publish', 'icon': 'arcticons:efa-publish', 'sort': 30607, 'menu_type': 1, 'permission': 'message:publish', 'visible': False},
                    {'id': '30608', 'name': '我的消息', 'code': '/sys/message/subscribe-list', 'path': '/sys/message/subscribe-list', 'component': 'wemirr/system/message/subscribe-list', 'icon': 'ant-design:comment-outlined', 'sort': 30608, 'menu_type': 1, 'permission': 'message:subscribe-list'},
                ]
            },
            {
                'id': '310',
                'name': '运维监控',
                'code': '/sys/monitor',
                'path': '/sys/monitor',
                'component': '',
                'icon': 'lucide:monitor-cog',
                'sort': 310,
                'menu_type': 0,
                'children': [
                    {'id': '31003', 'name': '在线用户', 'code': '/sys/monitor/online', 'path': '/sys/monitor/online', 'component': 'wemirr/system/monitor/online/index', 'icon': 'mdi:account-online-outline', 'sort': 31003, 'menu_type': 1, 'permission': 'monitor:online:token-list'},
                    {'id': '31005', 'name': '登录日志', 'code': '/sys/monitor/login-log', 'path': '/sys/monitor/login-log', 'component': 'wemirr/system/log/login-log', 'icon': 'mdi:account-security-outline', 'sort': 31005, 'menu_type': 1, 'permission': 'monitor:log:login'},
                    {'id': '31006', 'name': '操作日志', 'code': '/sys/monitor/opt-log', 'path': '/sys/monitor/opt-log', 'component': 'wemirr/system/log/opt-log', 'icon': 'carbon-operation', 'sort': 31006, 'menu_type': 1, 'permission': 'monitor:log:opt'},
                ]
            },
            {
                'id': '320',
                'name': '存储管理',
                'code': '/sys/oss',
                'path': '/sys/oss',
                'component': '',
                'icon': 'carbon:ibm-cloud-vpc-file-storage',
                'sort': 320,
                'menu_type': 0,
                'children': [
                    {'id': '32002', 'name': '文件管理', 'code': '/sys/oss/file', 'path': '/sys/oss/file', 'component': 'wemirr/system/oss/file/index', 'icon': 'hugeicons:folder-attachment', 'sort': 32002, 'menu_type': 1},
                    {'id': '32003', 'name': '配置管理', 'code': '/sys/oss/setting', 'path': '/sys/oss/setting', 'component': 'wemirr/system/oss/config/index', 'icon': 'ep:setting', 'sort': 32003, 'menu_type': 1},
                ]
            },
        ]
    },
    # ==================== 运输管理 ====================
    {
        'id': '15',
        'name': '运输管理',
        'code': '/tms/management',
        'path': '/tms/management',
        'component': 'BasicLayout',
        'icon': 'ant-design:dropbox-outlined',
        'sort': 10,
        'menu_type': 0,
        'children': [
            {
                'id': '151',
                'name': '运输资源',
                'code': '/tms/resource',
                'path': '/tms/resource',
                'component': '',
                'icon': 'ant-design:control-filled',
                'sort': 0,
                'menu_type': 0,
                'children': [
                    {'id': '15101', 'name': '司机管理', 'code': '/tms/resource/driver', 'path': '/tms/resource/driver', 'component': 'wemirr/tms/resource/driver/index', 'icon': 'ant-design:dribbble-outlined', 'sort': 0, 'menu_type': 1},
                    {'id': '15102', 'name': '车辆管理', 'code': '/tms/resource/truck', 'path': '/tms/resource/truck', 'component': 'wemirr/tms/resource/truck/index', 'icon': 'ant-design:car-twotone', 'sort': 0, 'menu_type': 1},
                    {'id': '15103', 'name': '车队管理', 'code': '/tms/resource/fleet', 'path': '/tms/resource/fleet', 'component': 'wemirr/tms/resource/fleet/index', 'icon': 'ant-design:safety-certificate-twotone', 'sort': 0, 'menu_type': 1},
                ]
            },
            {
                'id': '153',
                'name': '订单管理',
                'code': '/tms/order',
                'path': '/tms/order',
                'component': '',
                'icon': 'material-symbols:order-approve-sharp',
                'sort': 1,
                'menu_type': 0,
                'children': [
                    {'id': '15301', 'name': '订单中心', 'code': '/tms/order/list', 'path': '/tms/order/list', 'component': 'wemirr/tms/order/index', 'icon': 'icon-park-outline:transaction-order', 'sort': 0, 'menu_type': 1},
                ]
            },
            {
                'id': '152',
                'name': '车辆维保',
                'code': '/tms/maintenance',
                'path': '/tms/maintenance',
                'component': '',
                'icon': 'ant-design:mail-twotone',
                'sort': 1,
                'menu_type': 0,
                'children': [
                    {'id': '15201', 'name': '配件采购', 'code': '/tms/maintenance/purchase', 'path': '/tms/maintenance/purchase', 'component': 'wemirr/tms/maintenance/purchase/index', 'icon': 'ant-design:delivered-procedure-outlined', 'sort': 0, 'menu_type': 1},
                    {'id': '15202', 'name': '车辆维修', 'code': '/tms/maintenance/repair', 'path': '/tms/maintenance/repair', 'component': 'wemirr/tms/maintenance/repair/index', 'icon': 'ant-design:dribbble-square-filled', 'sort': 0, 'menu_type': 1},
                    {'id': '15203', 'name': '车辆保养', 'code': '/tms/maintenance/maintenance', 'path': '/tms/maintenance/maintenance', 'component': 'wemirr/tms/maintenance/maintenance/index', 'icon': 'ant-design:mail-outlined', 'sort': 0, 'menu_type': 1},
                    {'id': '15204', 'name': '车辆违章', 'code': '/tms/maintenance/peccancy', 'path': '/tms/maintenance/peccancy', 'component': 'wemirr/tms/maintenance/peccancy/index', 'icon': 'ant-design:snippets-filled', 'sort': 0, 'menu_type': 1},
                    {'id': '15205', 'name': '车辆规费', 'code': '/tms/maintenance/expense', 'path': '/tms/maintenance/expense', 'component': 'wemirr/tms/maintenance/expense/index', 'icon': 'ant-design:experiment-twotone', 'sort': 0, 'menu_type': 1},
                    {'id': '15206', 'name': '车辆事故', 'code': '/tms/maintenance/accident', 'path': '/tms/maintenance/accident', 'component': 'wemirr/tms/maintenance/accident/index', 'icon': 'ant-design:warning-twotone', 'sort': 0, 'menu_type': 1},
                    {'id': '15207', 'name': '配件库存', 'code': '/tms/maintenance/inventory', 'path': '/tms/maintenance/inventory', 'component': 'wemirr/tms/maintenance/inventory/index', 'icon': 'ant-design:compass-filled', 'sort': 0, 'menu_type': 1},
                ]
            },
        ]
    },
    # ==================== 审批管理 ====================
    {
        'id': '11',
        'name': '审批管理',
        'code': '/workflow',
        'path': '/workflow',
        'component': 'BasicLayout',
        'icon': 'ant-design:appstore-twotone',
        'sort': 11,
        'menu_type': 0,
        'children': [
            {
                'id': '1102',
                'name': '审批办公',
                'code': '/workflow/approval',
                'path': '/workflow/approval',
                'component': '',
                'icon': 'ant-design:appstore-add-outlined',
                'sort': 10,
                'menu_type': 0,
                'children': [
                    {'id': '110201', 'name': '发起审批', 'code': '/workflow/process/launch', 'path': '/workflow/process/launch', 'component': 'wemirr/workflow/process/launch/index', 'icon': 'gridicons:create', 'sort': 0, 'menu_type': 1},
                ]
            },
            {
                'id': '1104',
                'name': '我的任务',
                'code': '/workflow/task',
                'path': '/workflow/task',
                'component': '',
                'icon': 'ant-design:appstore-add-outlined',
                'sort': 1104,
                'menu_type': 0,
                'children': [
                    {'id': '110401', 'name': '我发起的', 'code': '/workflow/task/me-start', 'path': '/workflow/task/me-start', 'component': 'wemirr/workflow/task/me-start', 'icon': 'ant-design:shake-outlined', 'sort': 110401, 'menu_type': 1},
                    {'id': '110402', 'name': '我的待办', 'code': '/workflow/task/todo', 'path': '/workflow/task/todo', 'component': 'wemirr/workflow/task/todo', 'icon': 'ant-design:shake-outlined', 'sort': 110402, 'menu_type': 1},
                    {'id': '110403', 'name': '我的已办', 'code': '/workflow/task/done', 'path': '/workflow/task/done', 'component': 'wemirr/workflow/task/done', 'icon': 'ant-design:shake-outlined', 'sort': 110403, 'menu_type': 1},
                ]
            },
            {
                'id': '1106',
                'name': '流程监控',
                'code': '/workflow/monitor',
                'path': '/workflow/monitor',
                'component': '',
                'icon': 'ant-design:appstore-add-outlined',
                'sort': 1106,
                'menu_type': 0,
                'children': [
                    {'id': '110601', 'name': '流程列表', 'code': '/workflow/process/list', 'path': '/workflow/process/list', 'component': 'wemirr/workflow/process/list/index', 'icon': 'ant-design:shake-outlined', 'sort': 10, 'menu_type': 1},
                ]
            },
            {
                'id': '1101',
                'name': '流程设置',
                'code': '/workflow/setting',
                'path': '/workflow/setting',
                'component': '',
                'icon': 'ant-design:delivered-procedure-outlined',
                'sort': 1109,
                'menu_type': 0,
                'children': [
                    {'id': '110101', 'name': '模型管理', 'code': '/workflow/process/model', 'path': '/workflow/process/model', 'component': 'wemirr/workflow/process/model/index', 'icon': 'ant-design:align-center-outlined', 'sort': 0, 'menu_type': 1},
                    {'id': '110102', 'name': '流程类别', 'code': '/workflow/process/category', 'path': '/workflow/process/category', 'component': 'wemirr/workflow/process/category/index', 'icon': 'ant-design:ant-design-outlined', 'sort': 0, 'menu_type': 1},
                    {'id': '110107', 'name': '创建模型', 'code': '/workflow/process/design', 'path': '/workflow/process/design', 'component': 'wemirr/workflow/process/model/workflow', 'icon': 'arcticons:efa-publish', 'sort': 110107, 'menu_type': 1, 'permission': 'process:design:add', 'visible': False},
                    {'id': '110108', 'name': '表单设计', 'code': '/workflow/process/form-design', 'path': '/workflow/process/form-design', 'component': 'wemirr/workflow/process/model/form-design', 'icon': 'arcticons:efa-publish', 'sort': 110107, 'menu_type': 1, 'permission': 'process:design:form', 'visible': False},
                ]
            },
        ]
    },
    # ==================== 仓储管理 ====================
    {
        'id': '16',
        'name': '仓储管理',
        'code': '/wms',
        'path': '/wms',
        'component': 'BasicLayout',
        'icon': 'ant-design:home-twotone',
        'sort': 16,
        'menu_type': 0,
        'children': [
            {
                'id': '160',
                'name': '基础管理',
                'code': '/wms/basic',
                'path': '/wms/basic',
                'component': '',
                'icon': 'ant-design:mac-command-outlined',
                'sort': 160,
                'menu_type': 0,
                'children': [
                    {'id': '160001', 'name': '巷道管理', 'code': '/wms/basis/aisle', 'path': '/wms/basis/aisle', 'component': 'wemirr/wms/basic/aisle/index', 'icon': 'ant-design:borderless-table-outlined', 'sort': 160001, 'menu_type': 1, 'permission': 'wms:aisle:view'},
                    {'id': '160002', 'name': '容器管理', 'code': '/wms/basis/container', 'path': '/wms/basis/container', 'component': 'wemirr/wms/basic/container/index', 'icon': 'ant-design:code-sandbox-outlined', 'sort': 160002, 'menu_type': 1, 'permission': 'wms:container:view'},
                    {'id': '160005', 'name': '月台管理', 'code': '/wms/basis/dock', 'path': '/wms/basis/dock', 'component': 'wemirr/wms/basic/dock/index', 'icon': 'ant-design:car-filled', 'sort': 160005, 'menu_type': 1, 'permission': 'wms:dock:view'},
                    {'id': '160006', 'name': '储位管理', 'code': '/wms/basis/location', 'path': '/wms/basis/location', 'component': 'wemirr/wms/basic/location/index', 'icon': 'ant-design:database-twotone', 'sort': 160006, 'menu_type': 1, 'permission': 'wms:location:view'},
                    {'id': '160010', 'name': '库区管理', 'code': '/wms/basis/storage-area', 'path': '/wms/basis/storage-area', 'component': 'wemirr/wms/basic/storage-area/index', 'icon': 'ant-design:apartment-outlined', 'sort': 160010, 'menu_type': 1, 'permission': 'wms:storageArea:view'},
                    {'id': '160011', 'name': '仓库管理', 'code': '/wms/basis/warehouse', 'path': '/wms/basis/warehouse', 'component': 'wemirr/wms/basic/warehouse/index', 'icon': 'ant-design:bank-filled', 'sort': 160011, 'menu_type': 1, 'permission': 'wms:warehouse:view'},
                    {'id': '160012', 'name': '工作台管理', 'code': '/wms/basis/workbench', 'path': '/wms/basis/workbench', 'component': 'wemirr/wms/basic/workbench/index', 'icon': 'ant-design:desktop-outlined', 'sort': 160012, 'menu_type': 1, 'permission': 'wms:workbench:view'},
                ]
            },
            {
                'id': '161',
                'name': '数据管理',
                'code': '/wms/metadata',
                'path': '/wms/metadata',
                'component': '',
                'icon': 'ant-design:calendar-twotone',
                'sort': 161,
                'menu_type': 0,
                'children': [
                    {'id': '161001', 'name': '品牌管理', 'code': '/wms/metadata/brand', 'path': '/wms/metadata/brand', 'component': 'wemirr/wms/metadata/brand/index', 'icon': 'ant-design:crown-filled', 'sort': 161001, 'menu_type': 1},
                    {'id': '161002', 'name': '物料类别', 'code': '/wms/metadata/material/category', 'path': '/wms/metadata/material/category', 'component': 'wemirr/wms/metadata/material/category/index', 'icon': 'ant-design:copy-filled', 'sort': 161002, 'menu_type': 1},
                    {'id': '161003', 'name': '物料管理', 'code': '/wms/metadata/material', 'path': '/wms/metadata/material', 'component': 'wemirr/wms/metadata/material/index', 'icon': 'ant-design:compass-twotone', 'sort': 161003, 'menu_type': 1},
                    {'id': '16102', 'name': '单位转换', 'code': '/wms/metadata/unit-conv', 'path': '/wms/metadata/unit-conv', 'component': 'wemirr/wms/metadata/unit/conv/index', 'icon': 'ant-design:block-outlined', 'sort': 16102, 'menu_type': 1},
                    {'id': '16103', 'name': '供应商管理', 'code': '/wms/metadata/supplier', 'path': '/wms/metadata/supplier', 'component': 'wemirr/wms/metadata/supplier/index', 'icon': 'ant-design:aliwangwang-filled', 'sort': 16103, 'menu_type': 1},
                    {'id': '16108', 'name': '承运商管理', 'code': '/wms/metadata/carrier', 'path': '/wms/metadata/carrier', 'component': 'wemirr/wms/metadata/carrier/index', 'icon': 'ant-design:car-twotone', 'sort': 16108, 'menu_type': 1},
                ]
            },
            {
                'id': '162',
                'name': '入库管理',
                'code': '/wms/inbound',
                'path': '/wms/inbound',
                'component': '',
                'icon': 'uiw:login',
                'sort': 162,
                'menu_type': 0,
                'children': [
                    {'id': '16201', 'name': '收货计划', 'code': '/wms/inbound/receivingPlan', 'path': '/wms/inbound/receivingPlan', 'component': 'wemirr/wms/inbound/receivingPlan/index', 'icon': 'ant-design:calendar-twotone', 'sort': 16201, 'menu_type': 1},
                    {'id': '162002', 'name': '入库订单', 'code': '/wms/inbound/receipt', 'path': '/wms/inbound/receipt', 'component': 'wemirr/wms/inbound/receipt/index', 'icon': 'ant-design:delivered-procedure-outlined', 'sort': 162002, 'menu_type': 1},
                ]
            },
            {
                'id': '166',
                'name': '出库管理',
                'code': '/wms/outbound',
                'path': '/wms/outbound',
                'component': '',
                'icon': 'uiw:logout',
                'sort': 166,
                'menu_type': 0,
                'children': [
                    {'id': '16601', 'name': '发货订单', 'code': '/wms/outbound/outboundPlan', 'path': '/wms/outbound/outboundPlan', 'component': 'wemirr/wms/outbound/outboundPlan/index', 'icon': 'material-symbols-light:order-approve-outline-sharp', 'sort': 16601, 'menu_type': 1},
                ]
            },
            {
                'id': '163',
                'name': '库存管理',
                'code': '/wms/stock',
                'path': '/wms/stock',
                'component': '',
                'icon': 'ant-design:calendar-twotone',
                'sort': 200,
                'menu_type': 0,
                'children': [
                    {'id': '163001', 'name': '库存余额', 'code': '/wms/stock/detail', 'path': '/wms/stock/detail', 'component': 'wemirr/wms/stock/detail/index', 'icon': 'ant-design:ant-design-outlined', 'sort': 163001, 'menu_type': 1, 'permission': 'wms:physicalInventory:view'},
                    {'id': '163002', 'name': '变动记录', 'code': '/wms/stock/change', 'path': '/wms/stock/change', 'component': 'wemirr/wms/stock/change/index', 'icon': 'ant-design:exception-outlined', 'sort': 163002, 'menu_type': 1},
                ]
            },
        ]
    },
    # ==================== 开发平台 ====================
    {
        'id': '50',
        'name': '开发平台',
        'code': '/dev',
        'path': '/dev',
        'component': 'BasicLayout',
        'icon': 'ant-design:appstore-add-outlined',
        'sort': 50,
        'menu_type': 0,
        'children': [
            {
                'id': '5069',
                'name': '代码生成',
                'code': '/develop/gen',
                'path': '/develop/gen',
                'component': '',
                'icon': 'ant-design:appstore-filled',
                'sort': 0,
                'menu_type': 0,
                'children': [
                    {'id': '506901', 'name': '生成配置', 'code': '/develop/gen/table', 'path': '/develop/gen/table', 'component': 'wemirr/develop/gen/table/index', 'icon': 'tabler:table', 'sort': 0, 'menu_type': 1},
                    {'id': '506902', 'name': '模板配置', 'code': '/develop/gen/template', 'path': '/develop/gen/template', 'component': 'wemirr/develop/gen/template/index', 'icon': 'tabler:template', 'sort': 0, 'menu_type': 1},
                    {'id': '506903', 'name': '列配置', 'code': '/develop/gen/column', 'path': '/develop/gen/column', 'component': 'wemirr/develop/gen/table-column/index', 'icon': 'tabler:table-column', 'sort': 0, 'menu_type': 1},
                    {'id': '506904', 'name': '模板组', 'code': '/develop/gen/template-group', 'path': '/develop/gen/template-group', 'component': 'wemirr/develop/gen/template-group/index', 'icon': 'tabler:template', 'sort': 0, 'menu_type': 1},
                ]
            },
            {
                'id': '5003',
                'name': '在线开发',
                'code': '/dev/online',
                'path': '/dev/online',
                'component': '',
                'icon': 'material-symbols:home-work-outline-rounded',
                'sort': 5003,
                'menu_type': 0,
                'children': [
                    {'id': '500301', 'name': '表单模型', 'code': '/dev/online/list', 'path': '/dev/online/list', 'component': 'wemirr/develop/online/index', 'icon': 'file-icons:3d-model', 'sort': 500301, 'menu_type': 1},
                    {'id': '500302', 'name': '表单设计', 'code': '/dev/online/form-design', 'path': '/dev/online/form-design', 'component': 'wemirr/develop/online/form-design', 'icon': 'arcticons:efa-publish', 'sort': 500302, 'menu_type': 1, 'permission': 'dev:online:form-design', 'visible': False},
                    {'id': '500304', 'name': '在线打印', 'code': '/dev/online/print', 'path': '/dev/online/print', 'component': 'wemirr/develop/print/index', 'icon': 'mi:print', 'sort': 500304, 'menu_type': 1},
                ]
            },
            {
                'id': '5005',
                'name': '网关管理',
                'code': '/dev/gateway',
                'path': '/dev/gateway',
                'component': '',
                'icon': 'ant-design:gateway-outlined',
                'sort': 5005,
                'menu_type': 0,
                'children': [
                    {'id': '500501', 'name': '限流规则', 'code': '/dev/gateway/limit', 'path': '/dev/gateway/limit', 'component': 'wemirr/develop/gateway/limit/index', 'icon': 'carbon-rule', 'sort': 500501, 'menu_type': 1, 'permission': 'dev:gateway:limit'},
                    {'id': '500502', 'name': '限访名单', 'code': '/dev/gateway/blacklist', 'path': '/dev/gateway/blacklist', 'component': 'wemirr/develop/gateway/blacklist/index', 'icon': 'carbon-ai-status-rejected', 'sort': 500502, 'menu_type': 1, 'permission': 'dev:gateway:blacklist'},
                    {'id': '500503', 'name': '网关路由', 'code': '/dev/gateway/route', 'path': '/dev/gateway/route', 'component': 'wemirr/develop/gateway/route/index', 'icon': 'mdi:router-wireless-settings', 'sort': 500503, 'menu_type': 1, 'permission': 'dev:gateway:route'},
                ]
            },
        ]
    },
    # ==================== 人工智能 ====================
    {
        'id': '60',
        'name': '人工智能',
        'code': '/ai',
        'path': '/ai',
        'component': 'BasicLayout',
        'icon': 'carbon:ai-recommend',
        'sort': 60,
        'menu_type': 0,
        'children': [
            {
                'id': '6004',
                'name': '智能体',
                'code': '/ai/agent',
                'path': '/ai/agent',
                'component': '',
                'icon': 'mingcute:robot-line',
                'sort': 6004,
                'menu_type': 0,
                'children': [
                    {'id': '600401', 'name': '智能体配置', 'code': '/ai/agent/config', 'path': '/ai/agent/config', 'component': 'wemirr/ai/agent/config/index', 'icon': 'mingcute:settings-2-line', 'sort': 600401, 'menu_type': 1},
                    {'id': '600402', 'name': 'MCP 协议', 'code': '/ai/agent/mcp', 'path': '/ai/agent/mcp', 'component': 'wemirr/ai/agent/mcp/index', 'icon': 'mingcute:plugin-line', 'sort': 600402, 'menu_type': 1},
                ]
            },
            {
                'id': '6005',
                'name': '知识库',
                'code': '/ai/rag',
                'path': '/ai/rag',
                'component': '',
                'icon': 'mingcute:book-line',
                'sort': 6005,
                'menu_type': 0,
                'children': [
                    {'id': '600502', 'name': '文档管理', 'code': '/ai/rag/doc', 'path': '/ai/rag/doc', 'component': 'wemirr/ai/rag/doc/index', 'icon': 'mingcute:file-check-line', 'sort': 600502, 'menu_type': 1},
                ]
            },
            {
                'id': '6006',
                'name': '模型中心',
                'code': '/ai/model',
                'path': '/ai/model',
                'component': '',
                'icon': 'mingcute:box-3-line',
                'sort': 6006,
                'menu_type': 0,
                'children': [
                    {'id': '600601', 'name': '模型接入', 'code': '/ai/model/config', 'path': '/ai/model/config', 'component': 'wemirr/ai/model/config/index', 'icon': 'mingcute:box-3-line', 'sort': 600601, 'menu_type': 1},
                ]
            },
            {
                'id': '6008',
                'name': 'AI对话',
                'code': '/ai/chat',
                'path': '/ai/chat',
                'component': '',
                'icon': 'mingcute:message-4-line',
                'sort': 6008,
                'menu_type': 0,
                'children': [
                    {'id': '600801', 'name': '普通对话', 'code': '/ai/chat/index', 'path': '/ai/chat/index', 'component': 'wemirr/ai/chat/index', 'icon': 'mingcute:chat-1-line', 'sort': 600801, 'menu_type': 1},
                    {'id': '600802', 'name': '智能体对话', 'code': '/ai/chat/agent', 'path': '/ai/chat/agent', 'component': 'wemirr/ai/chat/agent/index', 'icon': 'mingcute:robot-line', 'sort': 600802, 'menu_type': 1},
                    {'id': '600803', 'name': '知识库对话', 'code': '/ai/chat/rag', 'path': '/ai/chat/rag', 'component': 'wemirr/ai/chat/rag/index', 'icon': 'mingcute:book-5-line', 'sort': 600803, 'menu_type': 1},
                ]
            },
        ]
    },
]


def create_menu_tree(data, parent=None):
    """递归创建菜单树"""
    children_data = data.pop('children', [])
    menu_id = data.pop('id')
    visible = data.pop('visible', True)

    menu, created = Menu.objects.update_or_create(
        id=menu_id,
        defaults={
            **data,
            'parent': parent,
            'status': 1,
            'visible': 1 if visible else 0,
        }
    )

    count = 1 if created else 0

    for child_data in children_data:
        count += create_menu_tree(child_data, menu)

    return count


@transaction.atomic
def regenerate_menus():
    """重新生成菜单"""
    print("=" * 50)
    print("Regenerating Menus")
    print("=" * 50)

    # 清除现有菜单
    print("Clearing existing menus...")
    Menu.objects.all().delete()
    print("  Done!")

    # 创建新菜单
    print("Creating new menus...")
    total = 0
    for menu_data in MENUS_DATA:
        total += create_menu_tree(menu_data)

    print(f"  Created {total} menus")
    print("\n" + "=" * 50)
    print("Complete!")
    print("=" * 50)


if __name__ == '__main__':
    regenerate_menus()