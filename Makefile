.PHONY: help install dev test lint format clean docker-up docker-down migrate

# Colors
CYAN  := \033[36m
RESET := \033[0m

help: ## Show this help
	@echo "$(CYAN)UniPrism — available commands:$(RESET)"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  $(CYAN)%-20s$(RESET) %s\n", $$1, $$2}'

# ---------- Backend ----------
install: ## Install backend dependencies
	cd backend && pip install -e ".[dev]"

dev: ## Run backend in dev mode
	cd backend && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

test: ## Run tests
	cd backend && pytest -v

lint: ## Lint backend + frontend
	cd backend && ruff check . && mypy app
	cd frontend && npm run lint

format: ## Format code
	cd backend && ruff format . && ruff check --fix .
	cd frontend && npm run format

# ---------- Database ----------
migrate: ## Apply migrations
	cd backend && alembic upgrade head

migration: ## Create new migration (usage: make migration m="message")
	cd backend && alembic revision --autogenerate -m "$(m)"

# ---------- Docker ----------
docker-up: ## Start all services
	cd infra && docker compose up -d --build

docker-down: ## Stop all services
	cd infra && docker compose down

docker-logs: ## Tail logs
	cd infra && docker compose logs -f

# ---------- Cleanup ----------
clean: ## Remove caches
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".ruff_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "node_modules" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "dist" -exec rm -rf {} + 2>/dev/null || true