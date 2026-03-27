.PHONY: help install dev test lint format clean migrate init run docker-up docker-down

help:  ## 显示帮助信息
	@echo "可用命令:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-15s\033[0m %s\n", $$1, $$2}'

install:  ## 安装依赖
	pip install -r requirements.txt

dev:  ## 安装开发依赖
	pip install -r requirements.txt
	pre-commit install

test:  ## 运行测试
	pytest --cov=apps --cov-report=html --cov-report=term

test-fast:  ## 快速测试（无覆盖率）
	pytest -x -v

lint:  ## 代码检查
	ruff check .
	mypy apps/

format:  ## 格式化代码
	black .
	ruff check --fix .

clean:  ## 清理缓存和临时文件
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type d -name "*.egg-info" -exec rm -rf {} +
	find . -type d -name ".pytest_cache" -exec rm -rf {} +
	find . -type d -name ".mypy_cache" -exec rm -rf {} +
	find . -type d -name ".ruff_cache" -exec rm -rf {} +
	rm -rf htmlcov/
	rm -rf staticfiles/

migrate:  ## 执行数据库迁移
	python manage.py makemigrations
	python manage.py migrate

init:  ## 初始化数据
	python manage.py migrate
	python scripts/init_data.py

run:  ## 启动开发服务器
	python manage.py runserver 0.0.0.0:8168

shell:  ## 打开 Django Shell
	python manage.py shell

superuser:  ## 创建超级用户
	python manage.py createsuperuser

docker-build:  ## 构建 Docker 镜像
	docker-compose build

docker-up:  ## 启动 Docker 服务
	docker-compose up -d

docker-down:  ## 停止 Docker 服务
	docker-compose down

docker-logs:  ## 查看 Docker 日志
	docker-compose logs -f

docker-migrate:  ## Docker 中执行迁移
	docker-compose exec web python manage.py migrate

docker-init:  ## Docker 中初始化数据
	docker-compose exec web python scripts/init_data.py

docker-shell:  ## Docker 中打开 Shell
	docker-compose exec web python manage.py shell

celery-worker:  ## 启动 Celery Worker
	celery -A config worker --loglevel=info

celery-beat:  ## 启动 Celery Beat
	celery -A config beat --loglevel=info

collectstatic:  ## 收集静态文件
	python manage.py collectstatic --noinput

migrate-data:  ## 从原系统迁移数据
	python scripts/migrate_data.py