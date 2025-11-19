.PHONY: help install install-dev test lint format type-check audit security clean docker-build docker-dev

help:
	@echo "Discord n8n Bot - Development Commands"
	@echo "========================================"
	@echo ""
	@echo "Setup Commands:"
	@echo "  make install          Install production dependencies"
	@echo "  make install-dev      Install development dependencies"
	@echo ""
	@echo "Development Commands:"
	@echo "  make test             Run all tests with coverage"
	@echo "  make lint             Run code linting (flake8)"
	@echo "  make format           Format code with black and isort"
	@echo "  make type-check       Run type checking with mypy"
	@echo ""
	@echo "Quality Commands:"
	@echo "  make audit            Run security audits (pip-audit, safety, bandit)"
	@echo "  make security         Run all security checks"
	@echo ""
	@echo "Maintenance:"
	@echo "  make clean            Remove temporary files and cache"
	@echo ""
	@echo "Docker Commands:"
	@echo "  make docker-build     Build production Docker image"
	@echo "  make docker-dev       Build development Docker image"

install:
	pip install --upgrade pip setuptools wheel
	pip install -r requirements.txt

install-dev:
	pip install --upgrade pip setuptools wheel
	pip install -r requirements-dev.txt

test:
	pytest -v --cov=bot --cov=cogs --cov-report=term-missing --cov-report=html

lint:
	flake8 bot cogs tests --max-line-length=120 --ignore=E203,W503

format:
	black bot cogs tests
	isort bot cogs tests

type-check:
	mypy bot cogs tests --ignore-missing-imports

audit:
	bash scripts/audit.sh

security: audit lint

clean:
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".mypy_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".coverage" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "htmlcov" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "dist" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "build" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true

docker-build:
	docker build -t discord-n8n-bot:latest .

docker-dev:
	docker build -f Dockerfile.dev -t discord-n8n-bot:dev .
