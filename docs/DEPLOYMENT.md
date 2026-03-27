# WeMirr Platform 生产部署指南

> 本文档详细说明了如何将 WeMirr Platform 部署到生产环境。

## 📋 目录

- [环境要求](#环境要求)
- [部署方式](#部署方式)
- [Docker 部署 (推荐)](#docker-部署推荐)
- [手动部署](#手动部署)
- [配置检查清单](#配置检查清单)
- [常见问题](#常见问题)

---

## 环境要求

### 硬件要求

| 组件 | 最低配置 | 推荐配置 |
|------|---------|---------|
| CPU | 2 核心 | 4 核心 + |
| 内存 | 4GB | 8GB+ |
| 磁盘 | 20GB | 50GB+ SSD |
| 带宽 | 10Mbps | 100Mbps+ |

### 软件要求

| 软件 | 版本 | 说明 |
|------|------|------|
| Docker | 20.10+ | 容器运行时 |
| Docker Compose | 2.0+ | 容器编排 |
| MySQL | 8.0+ | 数据库 (可容器化) |
| Redis | 7.0+ | 缓存/队列 (可容器化) |
| Nginx | 1.20+ | 反向代理 (可容器化) |

---

## 部署方式

### 方式一：Docker 部署 (推荐)

适合快速部署，自动化程度高，推荐使用。

### 方式二：手动部署

适合有特殊需求或已有基础设施的场景。

---

## Docker 部署 (推荐)

### 1. 准备工作

```bash
# 克隆项目
git clone <your-repo-url>
cd APexQ-new/WeMirr-Platform-Django

# 复制环境配置
cp .env.example .env.prod
```

### 2. 配置环境变量

编辑 `.env.prod` 文件，修改以下关键配置：

```bash
# 必须修改
SECRET_KEY=生成一个强随机密钥
DB_PASSWORD=设置强数据库密码
REDIS_PASSWORD=设置强 Redis 密码

# 根据实际修改
ALLOWED_HOSTS=your-domain.com
DB_HOST=db
REDIS_HOST=redis
```

生成 SECRET_KEY：
```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

### 3. 启动服务

```bash
# 启动所有服务
docker-compose -f docker-compose.prod.yml --env-file .env.prod up -d

# 查看服务状态
docker-compose -f docker-compose.prod.yml ps

# 查看日志
docker-compose -f docker-compose.prod.yml logs -f web
```

### 4. 创建超级用户

```bash
docker-compose -f docker-compose.prod.yml exec web python manage.py createsuperuser
```

### 5. 验证部署

访问 `http://your-domain.com/health` 应返回 `healthy`

访问 `http://your-domain.com/api/docs/` 查看 API 文档

---

## 手动部署

### 1. 后端部署

#### 1.1 安装依赖

```bash
cd WeMirr-Platform-Django

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/Mac
# .\venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt
```

#### 1.2 配置环境变量

```bash
cp .env.example .env
# 编辑 .env 文件，配置数据库、Redis 等
```

#### 1.3 数据库迁移

```bash
# 执行迁移
python manage.py migrate

# 收集静态文件
python manage.py collectstatic --noinput

# 创建超级用户
python manage.py createsuperuser
```

#### 1.4 启动服务

```bash
# 使用 Gunicorn
gunicorn --bind 0.0.0.0:8000 --workers 4 config.wsgi:application

# 或使用 Supervisor 管理
# /etc/supervisor/conf.d/wemirr.conf
[program:wemirr]
command=/path/to/venv/bin/gunicorn --bind 127.0.0.1:8000 --workers 4 config.wsgi:application
directory=/path/to/WeMirr-Platform-Django
user=www-data
autostart=true
autorestart=true
redirect_stderr=true
stdout_logfile=/var/log/wemirr/out.log
stderr_logfile=/var/log/wemirr/err.log
```

#### 1.5 启动 Celery

```bash
# Worker
celery -A config worker --loglevel=info --concurrency=4

# Beat (定时任务)
celery -A config beat --loglevel=info
```

### 2. 前端部署

#### 2.1 安装依赖

```bash
cd wemirr-platform-ui

# 安装 pnpm
npm install -g pnpm

# 安装依赖
pnpm install
```

#### 2.2 配置环境

```bash
cd apps/web-antd
cp .env.production.example .env.production
# 编辑 .env.production，配置 API 地址
```

#### 2.3 构建

```bash
# 生产构建
pnpm build:antd

# 构建产物在 apps/web-antd/dist 目录
```

#### 2.4 Nginx 配置

```nginx
server {
    listen 80;
    server_name your-domain.com;

    # 前端静态文件
    location / {
        root /path/to/dist;
        try_files $uri $uri/ /index.html;
    }

    # 后端 API 代理
    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }

    # 静态资源
    location /static/ {
        alias /path/to/staticfiles/;
        expires 30d;
    }

    # 媒体文件
    location /media/ {
        alias /path/to/media/;
        expires 7d;
    }
}
```

---

## 配置检查清单

### 部署前检查

- [ ] **DEBUG=False** (生产环境必须关闭)
- [ ] **SECRET_KEY** 已更换为强随机密钥
- [ ] **ALLOWED_HOSTS** 配置了实际域名
- [ ] **数据库** 使用生产实例，密码已修改
- [ ] **Redis** 密码已修改
- [ ] **静态文件** 已收集 (collectstatic)
- [ ] **数据库迁移** 已执行 (migrate)
- [ ] **超级用户** 已创建

### 安全配置

- [ ] HTTPS 证书已配置
- [ ] SECURE_SSL_REDIRECT=True
- [ ] SESSION_COOKIE_SECURE=True
- [ ] CSRF_COOKIE_SECURE=True
- [ ] SECURE_HSTS_SECONDS 已配置

### 性能配置

- [ ] Redis 缓存已启用
- [ ] 静态文件 CDN 已配置 (可选)
- [ ] Gzip/Brotli 压缩已启用
- [ ] 数据库连接池已配置

### 监控配置

- [ ] 日志轮转已配置
- [ ] Sentry 已配置 (可选)
- [ ] 健康检查端点可用 (/health)
- [ ] 监控告警已配置

---

## 常见问题

### 1. 数据库连接失败

```bash
# 检查 MySQL 是否启动
docker-compose -f docker-compose.prod.yml ps db

# 查看数据库日志
docker-compose -f docker-compose.prod.yml logs db

# 验证数据库密码
mysql -h localhost -u wemirr_user -p
```

### 2. 静态文件 404

```bash
# 重新收集静态文件
docker-compose -f docker-compose.prod.yml exec web python manage.py collectstatic --noinput

# 检查 Nginx 配置
docker-compose -f docker-compose.prod.yml exec nginx nginx -t
```

### 3. Celery 任务不执行

```bash
# 检查 Celery Worker 状态
docker-compose -f docker-compose.prod.yml logs celery_worker

# 检查 Redis 连接
docker-compose -f docker-compose.prod.yml exec redis redis-cli -a $REDIS_PASSWORD ping
```

### 4. 前端页面空白

- 检查浏览器控制台错误
- 验证 API 地址配置是否正确
- 检查跨域配置 (CORS)

---

## 附录

### 常用 Docker 命令

```bash
# 启动所有服务
docker-compose -f docker-compose.prod.yml up -d

# 停止所有服务
docker-compose -f docker-compose.prod.yml down

# 重启服务
docker-compose -f docker-compose.prod.yml restart web

# 查看日志
docker-compose -f docker-compose.prod.yml logs -f

# 进入容器
docker-compose -f docker-compose.prod.yml exec web bash

# 执行管理命令
docker-compose -f docker-compose.prod.yml exec web python manage.py <command>
```

### 备份与恢复

```bash
# 备份数据库
docker-compose -f docker-compose.prod.yml exec db mysqldump -u root -p$DB_ROOT_PASSWORD $DB_NAME > backup.sql

# 恢复数据库
docker-compose -f docker-compose.prod.yml exec -T db mysql -u root -p$DB_ROOT_PASSWORD $DB_NAME < backup.sql
```

### 日志位置

| 服务 | 日志位置 |
|------|---------|
| Nginx | `logs/nginx/` |
| Django | `logs/django.log` |
| Celery | `logs/celery.log` |
| MySQL | `logs/mysql/` |
| Redis | `logs/redis/` |

---

## 相关文档

- [后端 README](WeMirr-Platform-Django/README.md)
- [前端 README](wemirr-platform-ui/README.md)
- [技术迁移方案](docs/业务模块技术迁移方案.md)
