# APexQ-new 项目上下文

## 项目概述

APexQ-new 是一个多租户 SaaS 企业管理平台，从 Spring Cloud 架构迁移至 Django + Vue3 技术栈。项目包含完整的后端 API 服务和前端 Web 应用，支持客户管理、产品管理、销售管理、生产管理等核心业务模块。

### 技术架构

```
┌─────────────────────────────────────────────────────────────┐
│                    前端 (wemirr-platform-ui)                 │
│   Vue 3 + TypeScript + Vite + Ant Design Vue + Pinia       │
│   基于 Vben Admin 5.x 框架                                   │
└─────────────────────────────────────────────────────────────┘
                              │ REST API (JWT)
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                   后端 (WeMirr-Platform-Django)              │
│   Django 5.0 + DRF + SimpleJWT + Celery + Redis            │
│   多租户字段级隔离                                           │
└─────────────────────────────────────────────────────────────┘
                              │
        ┌─────────────────────┼─────────────────────┐
        ▼                     ▼                     ▼
   MySQL 8.0             Redis 7.0            文件存储
   (主数据库)            (缓存/队列)           (Media)
```

## 目录结构

```
APexQ-new/
├── WeMirr-Platform-Django/     # 后端 Django 项目
│   ├── apps/                   # 业务应用模块
│   │   ├── core/              # 核心模块（基础模型、工具类）
│   │   ├── tenants/           # 多租户管理
│   │   ├── users/             # 用户认证与管理
│   │   ├── rbac/              # RBAC 权限系统
│   │   ├── system/            # 系统管理（字典、日志、配置）
│   │   ├── ai/                # AI 功能模块
│   │   ├── customer_management/  # 客户管理
│   │   ├── product_management/   # 产品管理
│   │   ├── sales_management/     # 销售管理
│   │   └── production_management/ # 生产管理
│   ├── config/                # 项目配置
│   │   └── settings/          # 多环境配置 (base/dev/prod/testing)
│   ├── tests/                 # 测试用例
│   ├── manage.py              # Django 管理脚本
│   ├── requirements.txt       # Python 依赖
│   ├── pytest.ini             # Pytest 配置
│   ├── Makefile               # 常用命令
│   ├── docker-compose.yml     # Docker 编排
│   └── .env.example           # 环境变量模板
│
├── wemirr-platform-ui/         # 前端 Vue3 项目
│   ├── apps/web-antd/         # 主应用 (Ant Design Vue)
│   │   └── src/
│   │       ├── api/           # API 接口定义
│   │       ├── store/         # Pinia 状态管理
│   │       ├── router/        # 路由配置
│   │       ├── views/         # 页面组件
│   │       └── components/    # 公共组件
│   ├── packages/              # 共享包
│   │   ├── stores/            # 共享 Store
│   │   ├── types/             # TypeScript 类型
│   │   └── locales/           # 国际化
│   ├── package.json           # npm 配置
│   └── pnpm-workspace.yaml    # pnpm monorepo 配置
│
├── plugins/                    # 业务插件模块
│   ├── customerManagement/    # 客户管理插件
│   ├── productManagement/     # 产品管理插件
│   ├── salesManagement/       # 销售管理插件
│   ├── productionManagement/  # 生产管理插件
│   └── financialManagement/   # 财务管理插件
│
└── 业务模块技术迁移方案.md      # 详细技术迁移文档
```

## 构建与运行命令

### 后端 (Django)

```bash
cd WeMirr-Platform-Django

# 环境准备
python -m venv venv
.\venv\Scripts\activate          # Windows
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env             # 编辑配置数据库等

# 数据库迁移
python manage.py makemigrations
python manage.py migrate

# 创建超级用户
python manage.py createsuperuser

# 启动开发服务器
python manage.py runserver 0.0.0.0:8000

# 运行测试
pytest                           # 全部测试
pytest -x -v                     # 快速测试
pytest --cov=apps --cov-report=html  # 带覆盖率

# 代码质量
black .                          # 格式化
ruff check .                     # 代码检查
mypy apps/                       # 类型检查

# Docker 部署
docker-compose up -d
docker-compose exec web python manage.py migrate
```

### 前端 (Vue3)

```bash
cd wemirr-platform-ui

# 安装依赖 (需要 pnpm)
pnpm install

# 启动开发服务器
pnpm dev:antd                    # Ant Design 版本

# 构建
pnpm build:antd                  # 生产构建

# 代码检查
pnpm lint                        # ESLint 检查
pnpm check:type                  # TypeScript 类型检查

# 测试
pnpm test:unit                   # 单元测试
```

## 开发规范

### 后端规范

- **代码风格**: PEP8，使用 Black 格式化，Ruff 检查
- **API 响应格式**:
  ```json
  {
    "code": 200,
    "message": "success",
    "data": { ... },
    "timestamp": 1710662400000
  }
  ```
- **分页参数**: `pageNum`, `pageSize`, `sortBy`, `sortOrder`
- **认证**: JWT (djangorestframework-simplejwt)
  - Access Token: 60分钟 (环境变量 `JWT_ACCESS_TOKEN_LIFETIME`)
  - Refresh Token: 1天 (环境变量 `JWT_REFRESH_TOKEN_LIFETIME`)
- **多租户**: 字段级隔离 (tenant_code)，非 Schema 隔离

### 前端规范

- **包管理器**: pnpm (monorepo 结构)
- **UI 框架**: Ant Design Vue
- **状态管理**: Pinia
- **HTTP 客户端**: Axios (封装在 `@vben/request`)
- **Token 刷新**: 已启用 `enableRefreshToken: true`

### 提交规范

```
feat: 新功能
fix: 修复 bug
docs: 文档更新
style: 代码格式
refactor: 重构
test: 测试
chore: 构建/工具
```

## API Development

### Response Format Standard
All Django API responses must use this format:
```python
return Response({
    'code': 200,
    'message': 'success',
    'data': {
        'items': queryset,
        'total': total_count,
        'currentPage': page_number  # Note: frontend expects currentPage, not page
    }
})
```

## Code Quality

### Pre-Commit Checklist
Before marking any fix as complete:
- [ ] All imports present (especially F, Q from django.db.models)
- [ ] tenant_id included in all model queries
- [ ] Response format matches frontend expectations
- [ ] No hardcoded URLs - use utility functions

## Debugging

### Error Investigation Protocol
When encountering 500/401/404/405 errors:
1. Check Django logs for exact error message and stack trace
2. Identify the specific file and line number
3. Verify the API endpoint exists and method is allowed
4. Check authentication headers and token validity
5. Test the fix with curl or Postman before confirming resolution

## 关键配置文件

| 文件 | 用途 |
|------|------|
| `WeMirr-Platform-Django/config/settings/base.py` | Django 基础配置 |
| `WeMirr-Platform-Django/.env` | 环境变量 (数据库、Redis、JWT等) |
| `WeMirr-Platform-Django/requirements.txt` | Python 依赖 |
| `wemirr-platform-ui/package.json` | 前端依赖和脚本 |
| `wemirr-platform-ui/apps/web-antd/src/api/request.ts` | Axios 请求配置 |
| `wemirr-platform-ui/packages/@core/preferences/src/config.ts` | 前端全局配置 |

## API 端点

| 端点 | 说明 |
|------|------|
| `/api/auth/login` | 用户登录 |
| `/api/auth/refresh` | Token 刷新 |
| `/api/auth/logout` | 用户登出 |
| `/api/iam/token/login` | 兼容登录接口 |
| `/api/iam/token/userinfo` | 获取用户信息 |
| `/api/docs/` | Swagger API 文档 |
| `/api/redoc/` | ReDoc API 文档 |

## 环境要求

- Python 3.11+
- Node.js 20.12+
- pnpm 10.0+
- MySQL 8.0+
- Redis 7.0+

## 自主测试驱动开发工作流

### Test-First Implementation Protocol
在实现任何功能或修复前，必须遵循以下流程：

1. **ANALYZE**: 读取相关文件，理解当前状态
2. **SPECIFY**: 编写详细的测试规格文档，列出预期行为、边界情况和失败模式
3. **IMPLEMENT TESTS**: 创建全面的测试文件（pytest/vitest）覆盖所有场景
4. **RUN TESTS**: 在隔离环境中执行测试，记录失败
5. **ITERATE**: 修复代码直到所有测试通过且无异常
6. **VALIDATE**: 在受影响模块上运行集成测试
7. **REPORT**: 仅在提供测试通过率、覆盖率指标和任何剩余警告后呈现解决方案

**重要**: 绝不要展示未通过自身测试的代码。如果遇到错误，静默修复并重新运行直到成功。

### Backend Test Commands
```bash
# 运行单个模块测试
pytest apps/sales_management/tests/ -v
pytest apps/product_management/tests/ -v

# 带覆盖率的测试
pytest --cov=apps --cov-report=html --cov-fail-under=80

# 快速失败模式
pytest -x -v --tb=short
```

### Frontend Test Commands
```bash
pnpm test:unit                   # 运行单元测试
pnpm test:unit --coverage        # 带覆盖率
```

## 多文件变更验证清单

在进行跨多个文件的修改时（如创建 19+ Vue 组件、迁移后端架构），必须完成以下验证：

### Pre-Change Verification
- [ ] 已识别所有受影响的文件列表
- [ ] 已理解文件间的依赖关系
- [ ] 已备份关键配置文件

### During Change
- [ ] 保持统一的代码风格和命名规范
- [ ] 每个文件的导入语句完整且正确
- [ ] 类型定义与实际实现一致

### Post-Change Verification
- [ ] 后端：运行 `pytest` 确保无回归
- [ ] 前端：运行 `pnpm lint` 和 `pnpm check:type`
- [ ] 验证 API 响应格式与前端期望匹配
- [ ] 检查 tenant_id 在所有查询中正确使用

## 迭代调试协议

### 系统化调试流程
当遇到复杂 bug 时，遵循以下步骤：

1. **收集信息**:
   - 读取完整的错误堆栈和日志
   - 确定具体的文件位置和行号
   - 记录复现步骤

2. **假设验证**:
   - 提出可能的根本原因假设
   - 逐个验证假设，从最可能的开始
   - 记录每次验证的结果

3. **修复与验证**:
   - 实施最小化修复
   - 运行相关测试验证修复
   - 检查是否有副作用

4. **文档化**:
   - 记录根本原因
   - 更新相关文档防止再犯

### 常见错误排查

| 错误类型 | 排查步骤 |
|---------|---------|
| 500 Error | 检查 Django logs → 定位异常行 → 验证数据完整性 |
| 401 Error | 验证 JWT token → 检查过期时间 → 测试刷新机制 |
| 404 Error | 确认 URL 路由 → 检查 HTTP 方法 → 验证权限 |
| 405 Error | 检查允许的 HTTP 方法 → 验证 CORS 配置 |
| Vue Prop 警告 | 检查组件 props 定义 → 验证传递数据类型 |
| Database Constraint | 检查外键约束 → 验证 tenant_id → 查看唯一索引 |

## API 响应格式一致性

### 标准响应格式
所有 Django API 响应必须使用此格式：

```python
return Response({
    'code': 200,
    'message': 'success',
    'data': {
        'items': queryset,
        'total': total_count,
        'currentPage': page_number  # 注意：前端期望 currentPage，不是 page
    }
})
```

### 分页参数映射
```python
# 后端接收
pageNum = request.query_params.get('pageNum', 1)
pageSize = request.query_params.get('pageSize', 10)
sortBy = request.query_params.get('sortBy', 'created_at')
sortOrder = request.query_params.get('sortOrder', 'desc')

# 前端期望响应
{
    "data": {
        "items": [...],
        "total": 100,
        "currentPage": 1
    }
}
```

### 响应格式验证测试
```python
def test_api_response_format(self):
    response = self.client.get('/api/sales/orders/')
    data = response.json()
    
    assert 'code' in data
    assert 'message' in data
    assert 'data' in data
    assert 'items' in data['data']
    assert 'total' in data['data']
    assert 'currentPage' in data['data']  # 不是 'page'
```

## 关键业务模块上下文

### 支付账单系统 (Payment & Billing)
- **核心功能**: 销售账单、支付记录、应收账款、账单生成
- **关键文件**: 
  - `apps/sales_management/models/statement.py`
  - `apps/sales_management/api/views.py`
  - `apps/sales_management/services/billing_service.py`
- **常见问题**: 日期处理、API 响应格式、下拉框行为

### 销售订单管理 (Sales Order)
- **核心功能**: 销售订单、生产订单协调、取消处理
- **关键文件**:
  - `apps/sales_management/models/order.py`
  - `apps/sales_management/services/order_service.py`
  - `apps/production_management/models/production_order.py`
- **常见问题**: 字段不匹配、DatePicker 问题、状态同步

### 客户与产品管理
- **核心功能**: 客户管理、产品管理、快速创建、合并功能
- **关键文件**:
  - `apps/customer_management/models/customer.py`
  - `apps/product_management/models/product.py`
  - `apps/product_management/services/merge_service.py`
- **常见问题**: tenant_id 约束、响应格式、自动生成代码

### 文件与图片管理
- **核心功能**: OSS 文件管理、AI 图像识别 (CLIP)、缩略图
- **关键文件**:
  - `apps/core/services/file_service.py`
  - `apps/ai/services/image_recognition.py`
  - `apps/ai/services/thumbnail_service.py`
- **常见问题**: 网络问题、认证要求、类别逻辑

## 相关文档

- 详细技术迁移方案见 `业务模块技术迁移方案.md`
- 后端 README: `WeMirr-Platform-Django/README.md`
- 前端 README: `wemirr-platform-ui/README.md`
- 金额管理流程方案：`金额管理流程方案.md`
- 销售订单金额管理：`销售订单金额管理开发方案.md`