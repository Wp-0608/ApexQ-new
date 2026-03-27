"""
WeMirr Platform Django - 兼容 API URL 配置
"""
from django.urls import path
from rest_framework.routers import DefaultRouter

from apps.compat.views import (
    IamTenantsPageView,
    IamTenantsDetailView,
    IamDictListView,
    IamDictDataListView,
    IamDictPageView,
    IamDictItemsView,
    IamDictCreateView,
    IamDictModifyView,
    IamAreasTreesView,
    IamRegisteredClientListView,
    IamRegisteredClientPageView,
    IamRegisteredClientCreateView,
    IamRegisteredClientModifyView,
    IamMenusPageView,
    IamMenusTreeView,
    IamResourcesCreateView,
    IamResourcesModifyView,
    IamResourcesDetailView,
    IamResourcesPageView,
    IamResourcesSyncPermissionsView,
    IamResourcesScanPermissionsView,
    GenericCompatView,
    OssFileUploadView,
    OssFileCheckView,
    OssConfigsPageView,
    OssConfigsCreateView,
    OssConfigsModifyView,
    OssConfigsDeleteView,
    OssFilesPageView,
    OssFilesRenameView,
    OssFilesDeleteView,
    OssFileSearchByImageView,
    OssFileExtractFeaturesView,
    OssFileBatchExtractFeaturesView,
    OssFileClipStatusView,
    OssFileGenerateThumbnailView,
    OssFileBatchGenerateThumbnailsView,
    OssFileUpdateThumbnailView,
    OssFileDeleteThumbnailView,
    IamTenantDictListView,
    IamTenantDictItemsView,
    IamTenantDictCreateView,
    IamTenantDictModifyView,
    IamTenantDictDeleteView,
    IamDbInstancesPageView,
    IamDbInstancesActiveView,
    IamDbInstancesCreateView,
    IamDbInstancesModifyView,
    IamDbInstancesDeleteView,
)

# 导入原有的兼容视图
from apps.users.compat_views import (
    IamTokenLoginView,
    IamTokenLogoutView,
    IamTokenUserinfoView,
    IamTokenPermissionsView,
    IamResourcesRouterView,
    IamResourcesTreesView,
    IamCaptchaSliderView,
    IamCaptchaSliderCheckView,
    IamPlatSiteSettingView,
    IamThirdAuthGiteeView,
)
from apps.rbac.compat_views import (
    IamDeptTreeView,
    IamOrgCreateView,
    IamOrgModifyView,
    IamOrgDeleteView,
    IamUserPageView,
    IamUserDetailView,
    IamUserCreateView,
    IamUserResetPasswordView,
    IamRolePageView,
    IamRoleDetailView,
    IamRoleUsersView,
    IamRoleAssignUsersView,
    IamRolePermissionsView,
    IamRoleAssignResourcesView,
    IamPositionPageView,
    IamPositionListView,
    IamPositionCreateView,
    IamPositionModifyView,
    IamPositionDeleteView,
)

urlpatterns = [
    # ==================== IAM Token 相关 ====================
    # 登录: POST /iam/token/login
    path('iam/token/login', IamTokenLoginView.as_view(), name='compat_login'),
    # 登出: DELETE /iam/token/logout
    path('iam/token/logout', IamTokenLogoutView.as_view(), name='compat_logout'),
    # 用户信息: GET /iam/token/userinfo
    path('iam/token/userinfo', IamTokenUserinfoView.as_view(), name='compat_userinfo'),
    # 权限: GET /iam/token/func_permissions
    path('iam/token/func_permissions', IamTokenPermissionsView.as_view(), name='compat_permissions'),

    # ==================== IAM 资源相关 ====================
    # 菜单路由: GET /iam/resources/router
    path('iam/resources/router', IamResourcesRouterView.as_view(), name='compat_menu_router'),
    # 资源树: GET /iam/resources/trees
    path('iam/resources/trees', IamResourcesTreesView.as_view(), name='compat_resource_trees'),
    # 创建资源: POST /iam/resources/create
    path('iam/resources/create', IamResourcesCreateView.as_view(), name='compat_resource_create'),
    # 更新资源: PUT /iam/resources/{id}/modify
    path('iam/resources/<int:pk>/modify', IamResourcesModifyView.as_view(), name='compat_resource_modify'),
    # 删除资源: DELETE /iam/resources/{id}
    path('iam/resources/<int:pk>', IamResourcesDetailView.as_view(), name='compat_resource_detail'),
    # 资源分页: POST /iam/resources/page
    path('iam/resources/page', IamResourcesPageView.as_view(), name='compat_resource_page'),
    # 批量同步权限: POST /iam/resources/sync-permissions
    path('iam/resources/sync-permissions', IamResourcesSyncPermissionsView.as_view(), name='compat_resource_sync_permissions'),
    # 权限模板: GET /iam/resources/permission-templates
    path('iam/resources/permission-templates', IamResourcesScanPermissionsView.as_view(), name='compat_resource_permission_templates'),

    # ==================== IAM 验证码 ====================
    # 滑块验证码: GET /iam/captcha/slider
    path('iam/captcha/slider', IamCaptchaSliderView.as_view(), name='compat_captcha_slider_get'),
    # 滑块验证: POST /iam/captcha/slider/check
    path('iam/captcha/slider/check', IamCaptchaSliderCheckView.as_view(), name='compat_captcha_slider'),

    # ==================== IAM 平台配置 ====================
    # 站点设置: GET /iam/plat/site-setting
    path('iam/plat/site-setting', IamPlatSiteSettingView.as_view(), name='compat_site_setting'),
    # Gitee 授权: GET /iam/third-auth/gitee
    path('iam/third-auth/gitee', IamThirdAuthGiteeView.as_view(), name='compat_third_auth_gitee'),

    # ==================== IAM 部门相关 ====================
    # 部门树: GET /iam/dept/trees
    path('iam/dept/trees', IamDeptTreeView.as_view(), name='compat_dept_trees'),
    # 机构树: GET /iam/org/trees (兼容前端)
    path('iam/org/trees', IamDeptTreeView.as_view(), name='compat_org_trees'),
    # 创建机构: POST /iam/org/create
    path('iam/org/create', IamOrgCreateView.as_view(), name='compat_org_create'),
    # 更新机构: PUT /iam/org/{id}/modify
    path('iam/org/<int:pk>/modify', IamOrgModifyView.as_view(), name='compat_org_modify'),
    # 删除机构: DELETE /iam/org/{id}
    path('iam/org/<int:pk>', IamOrgDeleteView.as_view(), name='compat_org_delete'),

    # ==================== IAM 用户相关 ====================
    # 用户分页: POST /iam/users/page
    path('iam/users/page', IamUserPageView.as_view(), name='compat_user_page'),
    # 用户详情: GET/PUT/DELETE /iam/users/{id}
    path('iam/users/<int:pk>', IamUserDetailView.as_view(), name='compat_user_detail'),
    # 创建用户: POST /iam/users/create
    path('iam/users/create', IamUserCreateView.as_view(), name='compat_user_create'),
    # 重置密码: PUT /iam/users/{id}/reset-password
    path('iam/users/<int:pk>/reset-password', IamUserResetPasswordView.as_view(), name='compat_user_reset_password'),

    # ==================== IAM 角色相关 ====================
    # 角色分页: POST /iam/roles/page
    path('iam/roles/page', IamRolePageView.as_view(), name='compat_role_page'),
    # 角色详情: GET/PUT/DELETE /iam/roles/{id}
    path('iam/roles/<int:pk>', IamRoleDetailView.as_view(), name='compat_role_detail'),
    # 角色用户列表: GET /iam/roles/{id}/users
    path('iam/roles/<int:pk>/users', IamRoleUsersView.as_view(), name='compat_role_users'),
    # 分配用户: PUT /iam/roles/{id}/assign-users
    path('iam/roles/<int:pk>/assign-users', IamRoleAssignUsersView.as_view(), name='compat_role_assign_users'),
    # 角色权限列表: GET /iam/roles/{id}/permissions
    path('iam/roles/<int:pk>/permissions', IamRolePermissionsView.as_view(), name='compat_role_permissions'),
    # 分配资源: PUT /iam/roles/{id}/assign-resources
    path('iam/roles/<int:pk>/assign-resources', IamRoleAssignResourcesView.as_view(), name='compat_role_assign_resources'),

    # ==================== IAM 岗位相关 ====================
    # 岗位分页: GET /iam/positions/page
    path('iam/positions/page', IamPositionPageView.as_view(), name='compat_position_page'),
    # 岗位列表: GET /iam/positions/list
    path('iam/positions/list', IamPositionListView.as_view(), name='compat_position_list'),
    # 创建岗位: POST /iam/positions/create
    path('iam/positions/create', IamPositionCreateView.as_view(), name='compat_position_create'),
    # 更新岗位: PUT /iam/positions/{id}/modify
    path('iam/positions/<int:pk>/modify', IamPositionModifyView.as_view(), name='compat_position_modify'),
    # 删除岗位: DELETE /iam/positions/{id}
    path('iam/positions/<int:pk>', IamPositionDeleteView.as_view(), name='compat_position_delete'),

    # ==================== IAM 租户相关 ====================
    # 租户分页: POST /iam/tenants/page
    path('iam/tenants/page', IamTenantsPageView.as_view(), name='compat_tenant_page'),
    # 租户详情: GET/PUT/DELETE /iam/tenants/{id}
    path('iam/tenants/<int:pk>', IamTenantsDetailView.as_view(), name='compat_tenant_detail'),
    path('iam/tenants/<str:pk>', IamTenantsDetailView.as_view(), name='compat_tenant_detail_str'),

    # ==================== IAM 字典相关 ====================
    # 字典类型列表: GET /iam/dict/list
    path('iam/dict/list', IamDictListView.as_view(), name='compat_dict_list'),
    # 字典类型分页: POST /iam/dict/page
    path('iam/dict/page', IamDictPageView.as_view(), name='compat_dict_page'),
    # 字典数据项分页: GET /iam/dict/items
    path('iam/dict/items', IamDictItemsView.as_view(), name='compat_dict_items'),
    # 创建字典数据项: POST /iam/dict/create
    path('iam/dict/create', IamDictCreateView.as_view(), name='compat_dict_create'),
    # 更新字典数据项: PUT /iam/dict/{id}
    path('iam/dict/<int:pk>', IamDictModifyView.as_view(), name='compat_dict_modify'),
    # 删除字典数据项: DELETE /iam/dict/{id}
    # 字典数据列表: GET /iam/dict/{code}/list
    path('iam/dict/<str:code>/list', IamDictDataListView.as_view(), name='compat_dict_data_list'),

    # ==================== IAM 地区相关 ====================
    # 地区树: GET /iam/areas/trees
    path('iam/areas/trees', IamAreasTreesView.as_view(), name='compat_areas_trees'),

    # ==================== IAM 应用相关 ====================
    # 应用列表: GET /iam/registered-client/list
    path('iam/registered-client/list', IamRegisteredClientListView.as_view(), name='compat_client_list'),
    # 应用分页: GET /iam/registered-client/page
    path('iam/registered-client/page', IamRegisteredClientPageView.as_view(), name='compat_client_page'),
    # 创建应用: POST /iam/registered-client
    path('iam/registered-client', IamRegisteredClientCreateView.as_view(), name='compat_client_create'),
    # 修改/删除应用: PUT/DELETE /iam/registered-client/{id}
    path('iam/registered-client/<str:pk>', IamRegisteredClientModifyView.as_view(), name='compat_client_modify'),

    # ==================== IAM 菜单相关 ====================
    # 菜单分页: POST /iam/menus/page
    path('iam/menus/page', IamMenusPageView.as_view(), name='compat_menu_page'),
    # 菜单树: GET /iam/menus/tree
    path('iam/menus/tree', IamMenusTreeView.as_view(), name='compat_menu_tree'),

    # ==================== 文件上传 ====================
    # 文件上传: POST /suite/oss/files/upload
    path('suite/oss/files/upload', OssFileUploadView.as_view(), name='compat_oss_upload'),
    # 文件预检（秒传）: POST /suite/oss/files/check
    path('suite/oss/files/check', OssFileCheckView.as_view(), name='compat_oss_check'),

    # ==================== OSS配置 ====================
    # OSS配置分页: POST /suite/oss/configs/page
    path('suite/oss/configs/page', OssConfigsPageView.as_view(), name='compat_oss_configs_page'),
    # 创建OSS配置: POST /suite/oss/configs/create
    path('suite/oss/configs/create', OssConfigsCreateView.as_view(), name='compat_oss_configs_create'),
    # 修改OSS配置: PUT /suite/oss/configs/{id}/modify
    path('suite/oss/configs/<int:pk>/modify', OssConfigsModifyView.as_view(), name='compat_oss_configs_modify'),
    # 删除OSS配置: DELETE /suite/oss/configs/{id}
    path('suite/oss/configs/<int:pk>', OssConfigsDeleteView.as_view(), name='compat_oss_configs_delete'),

    # ==================== OSS文件管理 ====================
    # 文件列表: GET /suite/oss/files
    path('suite/oss/files', OssFilesPageView.as_view(), name='compat_oss_files'),
    # 重命名文件: PUT /suite/oss/files/{id}/name
    path('suite/oss/files/<int:pk>/name', OssFilesRenameView.as_view(), name='compat_oss_files_rename'),
    # 删除文件: DELETE /suite/oss/files/{id}
    path('suite/oss/files/<int:pk>', OssFilesDeleteView.as_view(), name='compat_oss_files_delete'),

    # ==================== AI 图像识别 ====================
    # 以图搜图: POST /suite/oss/files/search-by-image
    path('suite/oss/files/search-by-image', OssFileSearchByImageView.as_view(), name='compat_oss_search_by_image'),
    # 提取特征: POST /suite/oss/files/{id}/extract-features
    path('suite/oss/files/<int:pk>/extract-features', OssFileExtractFeaturesView.as_view(), name='compat_oss_extract_features'),
    # 批量提取特征: POST /suite/oss/files/batch-extract-features
    path('suite/oss/files/batch-extract-features', OssFileBatchExtractFeaturesView.as_view(), name='compat_oss_batch_extract_features'),
    # CLIP 模型状态: GET /suite/oss/files/clip-status
    path('suite/oss/files/clip-status', OssFileClipStatusView.as_view(), name='compat_oss_clip_status'),
    # 生成缩略图: POST /suite/oss/files/{id}/generate-thumbnail
    path('suite/oss/files/<int:pk>/generate-thumbnail', OssFileGenerateThumbnailView.as_view(), name='compat_oss_generate_thumbnail'),
    # 批量生成缩略图: POST /suite/oss/files/batch-generate-thumbnails
    path('suite/oss/files/batch-generate-thumbnails', OssFileBatchGenerateThumbnailsView.as_view(), name='compat_oss_batch_generate_thumbnails'),
    # 更新预览图: POST /suite/oss/files/{id}/update-thumbnail
    path('suite/oss/files/<int:pk>/update-thumbnail', OssFileUpdateThumbnailView.as_view(), name='compat_oss_update_thumbnail'),
    # 删除预览图: DELETE /suite/oss/files/{id}/thumbnail
    path('suite/oss/files/<int:pk>/thumbnail', OssFileDeleteThumbnailView.as_view(), name='compat_oss_delete_thumbnail'),

    # ==================== 租户字典 ====================
    # 租户字典列表: GET /iam/tenant-dict/list
    path('iam/tenant-dict/list', IamTenantDictListView.as_view(), name='compat_tenant_dict_list'),
    # 租户字典数据项: GET /iam/tenant-dict/items
    path('iam/tenant-dict/items', IamTenantDictItemsView.as_view(), name='compat_tenant_dict_items'),
    # 创建租户字典: POST /iam/tenant-dict/create
    path('iam/tenant-dict/create', IamTenantDictCreateView.as_view(), name='compat_tenant_dict_create'),
    # 修改租户字典: PUT /iam/tenant-dict/{id}/modify
    path('iam/tenant-dict/<int:pk>/modify', IamTenantDictModifyView.as_view(), name='compat_tenant_dict_modify'),
    # 删除租户字典: DELETE /iam/tenant-dict/{id}
    path('iam/tenant-dict/<int:pk>', IamTenantDictDeleteView.as_view(), name='compat_tenant_dict_delete'),

    # ==================== 数据库实例 ====================
    # 数据库实例分页: GET /iam/db-instances/page
    path('iam/db-instances/page', IamDbInstancesPageView.as_view(), name='compat_db_instances_page'),
    # 活跃数据库实例: GET /iam/db-instances/active
    path('iam/db-instances/active', IamDbInstancesActiveView.as_view(), name='compat_db_instances_active'),
    # 创建数据库实例: POST /iam/db-instances/create
    path('iam/db-instances/create', IamDbInstancesCreateView.as_view(), name='compat_db_instances_create'),
    # 修改数据库实例: PUT /iam/db-instances/{id}/modify
    path('iam/db-instances/<int:pk>/modify', IamDbInstancesModifyView.as_view(), name='compat_db_instances_modify'),
    # 删除数据库实例: DELETE /iam/db-instances/{id}
    path('iam/db-instances/<int:pk>', IamDbInstancesDeleteView.as_view(), name='compat_db_instances_delete'),

    # ==================== 通用兼容（放在最后） ====================
    # 分页接口: POST /iam/{path}/page
    path('iam/<path:path>/page', GenericCompatView.as_view(), name='compat_generic_page'),
    # 列表接口: GET /iam/{path}/list
    path('iam/<path:path>/list', GenericCompatView.as_view(), name='compat_generic_list'),
    # 树接口: GET /iam/{path}/trees
    path('iam/<path:path>/trees', GenericCompatView.as_view(), name='compat_generic_trees'),
    # 树接口: GET /iam/{path}/tree
    path('iam/<path:path>/tree', GenericCompatView.as_view(), name='compat_generic_tree'),
    # 其他接口
    path('iam/<path:path>', GenericCompatView.as_view(), name='compat_generic'),
]