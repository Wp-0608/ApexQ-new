#!/bin/bash

# ============================================
# WeMirr Platform Django - 开发环境启动脚本
# ============================================

set -e

echo "=========================================="
echo "WeMirr Platform Django - 开发环境设置"
echo "=========================================="

# 检查 Python 版本
PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
echo "Python 版本: $PYTHON_VERSION"

# 创建虚拟环境
if [ ! -d "venv" ]; then
    echo "创建虚拟环境..."
    python3 -m venv venv
fi

# 激活虚拟环境
echo "激活虚拟环境..."
source venv/bin/activate

# 安装依赖
echo "安装依赖..."
pip install --upgrade pip
pip install -r requirements.txt

# 复制环境配置
if [ ! -f ".env" ]; then
    echo "复制环境配置文件..."
    cp .env.example .env
    echo "请编辑 .env 文件配置数据库等信息"
fi

# 执行数据库迁移
echo "执行数据库迁移..."
python manage.py makemigrations --noinput 2>/dev/null || true
python manage.py migrate --noinput

# 初始化数据
echo "初始化数据..."
python scripts/init_data.py

# 收集静态文件
echo "收集静态文件..."
python manage.py collectstatic --noinput

echo ""
echo "=========================================="
echo "开发环境设置完成！"
echo "=========================================="
echo ""
echo "启动开发服务器: python manage.py runserver"
echo "或使用: make run"
echo ""
echo "默认管理员账号:"
echo "  用户名: admin"
echo "  密码: admin123"
echo ""