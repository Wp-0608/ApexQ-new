# ============================================
# WeMirr Platform Django
# 基于 Spring Cloud wemirr-platform 迁移
# ============================================

FROM python:3.13-slim

# 设置工作目录
WORKDIR /app

# 设置环境变量
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DJANGO_SETTINGS_MODULE=config.settings.production

# 安装系统依赖
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    default-libmysqlclient-dev \
    pkg-config \
    && rm -rf /var/lib/apt/lists/*

# 安装 Python 依赖
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 复制项目代码
COPY . .

# 收集静态文件
RUN python manage.py collectstatic --noinput

# 创建日志目录
RUN mkdir -p /app/logs

# 暴露端口
EXPOSE 8168

# 启动命令
CMD ["gunicorn", "--bind", "0.0.0.0:8168", "--workers", "4", "--threads", "2", "config.wsgi:application"]