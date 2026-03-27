# WeMirr Platform Django

基于 Spring Cloud wemirr-platform 迁移的多租户 SaaS 平台 Django 版本。

## 技术栈

- **后端**: Django 5.0+ / Django REST Framework
- **数据库**: MySQL 8.0
- **缓存**: Redis 7
- **异步任务**: Celery
- **认证**: JWT (SimpleJWT)
- **多租户**: django-tenants
- **API文档**: drf-spectacular (OpenAPI/Swagger)

## 项目结构

```
WeMirr-Platform-Django/
├── apps/                    # 应用模块
│   ├── core/               # 核心模块（基础模型、中间件、工具类）
│   ├── tenants/            # 多租户管理
│   ├── users/              # 用户认证与管理
│   ├── rbac/               # RBAC 权限系统
│   ├── system/             # 系统管理（字典、日志、配置）
│   └── ai/                 # AI 功能模块
├── config/                  # 项目配置
│   ├── settings/           # 多环境配置
│   ├── urls.py             # URL 路由
│   ├── wsgi.py             # WSGI 配置
│   ├── asgi.py             # ASGI 配置
│   └── celery.py           # Celery 配置
├── static/                  # 静态文件
├── media/                   # 媒体文件
├── logs/                    # 日志文件
├── manage.py                # Django 管理脚本
├── requirements.txt         # Python 依赖
├── Dockerfile              # Docker 镜像配置
├── docker-compose.yml      # Docker Compose 配置
└── nginx.conf              # Nginx 配置
```

## 快速开始

### 1. 环境要求

- Python 3.11+
- MySQL 8.0+
- Redis 7+
- Node.js 18+ (前端开发)

### 2. 本地开发

```bash
# 克隆项目
git clone https://github.com/your-repo/WeMirr-Platform-Django.git
cd WeMirr-Platform-Django

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 或
.\venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt

# 复制环境配置
cp .env.example .env
# 编辑 .env 文件，配置数据库等信息

# 数据库迁移
python manage.py makemigrations
python manage.py migrate

# 创建超级用户
python manage.py createsuperuser

# 运行开发服务器
python manage.py runserver
```

### 3. Docker 部署

```bash
# 构建并启动所有服务
docker-compose up -d

# 查看日志
docker-compose logs -f web

# 执行数据库迁移
docker-compose exec web python manage.py migrate

# 创建超级用户
docker-compose exec web python manage.py createsuperuser
```

## API 文档

启动服务后访问：

- Swagger UI: http://localhost:8000/api/docs/
- ReDoc: http://localhost:8000/api/redoc/
- OpenAPI Schema: http://localhost:8000/api/schema/

## 核心功能

### 多租户

- 基于 django-tenants 实现 Schema 级别隔离
- 支持租户自定义配置
- 租户域名绑定

### 用户认证

- JWT Token 认证
- 支持用户名/手机号/邮箱登录
- 社交账号绑定（微信、钉钉等）

### RBAC 权限

- 用户-角色-权限模型
- 菜单权限控制
- 数据权限（部门级）

### 系统管理

- 字典管理
- 操作日志
- 登录日志
- 系统配置

### AI 功能

- 多模型支持（OpenAI、Claude、国产模型）
- 对话管理
- 任务记录

## API 响应格式

所有 API 响应遵循统一格式：

```json
{
  "code": 200,
  "message": "success",
  "data": { ... },
  "timestamp": 1710662400000
}
```

## 分页参数

| 参数 | 类型 | 说明 | 默认值 |
|------|------|------|--------|
| pageNum | int | 页码 | 1 |
| pageSize | int | 每页数量 | 10 |
| sortBy | string | 排序字段 | - |
| sortOrder | string | 排序方向 (asc/desc) | desc |

## 开发指南

### 代码规范

- 遵循 PEP8 规范
- 使用 Black 格式化
- 使用 Ruff 进行代码检查

```bash
# 格式化代码
black .

# 代码检查
ruff check .
```

### 运行测试

```bash
# 运行所有测试
pytest

# 运行测试并生成覆盖率报告
pytest --cov=apps --cov-report=html
```

## 迁移说明

本项目从 Spring Cloud 版本迁移，主要变更：

| Spring Cloud | Django |
|--------------|--------|
| Spring Web MVC | Django REST Framework |
| Spring Security | Django + SimpleJWT |
| MyBatis-Plus | Django ORM |
| Spring Cloud Gateway | Django Middleware |
| Nacos | Django Settings |
| Redis Template | django-redis |
| RabbitMQ/Kafka | Celery + Redis |

## 许可证

MIT License

## 相关项目

- 原项目（Spring Cloud）: https://gitee.com/battcn/wemirr-platform
- 前端项目: https://gitee.com/battcn/wemirr-platform-ui
- 参考项目: https://gitee.com/huge-dream/django-vue3-admin