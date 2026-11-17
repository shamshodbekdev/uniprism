# =============================================================================
# UniPrism — developer & operations commands
#
#   make help        list every target
#
# Two Compose stacks exist:
#   * infra/docker-compose.yml  local development stack (hot reload)  -> dev-*
#   * docker-compose.yml        production stack on the server        -> prod-*
# =============================================================================

SHELL := /bin/bash
.DEFAULT_GOAL := help

BACKEND  := backend
FRONTEND := frontend

DEV_COMPOSE  := docker compose -f infra/docker-compose.yml
PROD_COMPOSE := docker compose -f docker-compose.yml
LIVEKIT_COMPOSE := docker compose -f livekit-compose.yml

CYAN  := \033[36m
BOLD  := \033[1m
RESET := \033[0m

.PHONY: help
help: ## Show this help
	@printf "$(BOLD)UniPrism$(RESET) — available commands\n"
	@awk 'BEGIN {FS = ":.*?## "} \
		/^##@/ { printf "\n$(BOLD)%s$(RESET)\n", substr($$0, 5); next } \
		/^[a-zA-Z0-9_-]+:.*?## / { printf "  $(CYAN)%-18s$(RESET) %s\n", $$1, $$2 }' $(MAKEFILE_LIST)

##@ Setup

.PHONY: install install-backend install-frontend hooks
install: install-backend install-frontend hooks ## Install all dependencies and git hooks

install-backend: ## Install backend dependencies (editable, with dev extras)
	cd $(BACKEND) && pip install -e ".[dev]"

install-frontend: ## Install frontend dependencies from the lockfile
	cd $(FRONTEND) && npm ci

hooks: ## Install pre-commit git hooks
	pre-commit install

##@ Local development

.PHONY: dev dev-bot dev-frontend
dev: ## Run the API with auto-reload on :8000
	cd $(BACKEND) && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

dev-bot: ## Run the Telegram bot (long polling)
	cd $(BACKEND) && python -m app.bot.main

dev-frontend: ## Run the Vite dev server on :5173
	cd $(FRONTEND) && npm run dev

##@ Quality

.PHONY: check lint lint-backend lint-frontend type-check format test test-cov pre-commit
check: lint type-check test ## Run everything CI runs

lint: lint-backend lint-frontend ## Lint backend and frontend (no changes)

lint-backend:
	cd $(BACKEND) && ruff check . && ruff format --check .

lint-frontend:
	cd $(FRONTEND) && npm run lint

type-check: ## Type-check backend (mypy) and frontend (tsc)
	cd $(BACKEND) && mypy app
	cd $(FRONTEND) && npm run type-check

format: ## Auto-format and auto-fix backend and frontend
	cd $(BACKEND) && ruff check --fix . && ruff format .
	cd $(FRONTEND) && npm run lint:fix && npm run format

test: ## Run backend tests
	cd $(BACKEND) && pytest -q

test-cov: ## Run backend tests with a coverage report
	cd $(BACKEND) && pytest -q --cov=app --cov-report=term-missing

pre-commit: ## Run every pre-commit hook against all files
	pre-commit run --all-files

##@ Database (local)

.PHONY: migrate migration seed
migrate: ## Apply migrations up to head
	cd $(BACKEND) && alembic upgrade head

migration: ## Create a migration: make migration m="add foo table"
	@test -n "$(m)" || { echo 'usage: make migration m="message"'; exit 1; }
	cd $(BACKEND) && alembic revision --autogenerate -m "$(m)"

seed: ## Seed universities, quiz questions and sample essays
	cd $(BACKEND) && python -m app.data.seed.seed_universities
	cd $(BACKEND) && python -m app.data.seed.seed_quiz_questions
	cd $(BACKEND) && python -m app.data.seed.seed_sample_essays

##@ Dev stack (infra/docker-compose.yml)

.PHONY: dev-up dev-down dev-logs
dev-up: ## Start Postgres, Redis, API and Vite with hot reload
	$(DEV_COMPOSE) up -d --build

dev-down: ## Stop the dev stack
	$(DEV_COMPOSE) down

dev-logs: ## Tail dev stack logs
	$(DEV_COMPOSE) logs -f

##@ Production (docker-compose.yml, run on the server)

.PHONY: prod-ps prod-logs prod-build deploy deploy-frontend prod-migrate livekit-up
prod-ps: ## Show production container status
	$(PROD_COMPOSE) ps
	$(LIVEKIT_COMPOSE) ps

prod-logs: ## Tail API and bot logs
	$(PROD_COMPOSE) logs -f --tail=100 uniprism-api uniprism-bot

prod-build: ## Rebuild API, bot and frontend images
	$(PROD_COMPOSE) build uniprism-api uniprism-bot uniprism-frontend

deploy: prod-build ## Rebuild images, apply migrations, restart services
	$(PROD_COMPOSE) up -d uniprism-db uniprism-redis
	$(PROD_COMPOSE) run --rm --no-deps uniprism-api alembic upgrade head
	$(PROD_COMPOSE) up -d uniprism-api uniprism-bot uniprism-frontend

deploy-frontend: ## Rebuild and restart only the frontend (landing + Mini App)
	$(PROD_COMPOSE) build uniprism-frontend
	$(PROD_COMPOSE) up -d uniprism-frontend

prod-migrate: ## Apply migrations inside the running API container
	$(PROD_COMPOSE) exec uniprism-api alembic upgrade head

livekit-up: ## Start or restart the LiveKit server
	$(LIVEKIT_COMPOSE) up -d

##@ Housekeeping

.PHONY: clean
clean: ## Remove caches and build output (keeps node_modules)
	find . -type d \( -name __pycache__ -o -name .pytest_cache -o -name .ruff_cache -o -name .mypy_cache \) \
		-not -path './$(FRONTEND)/node_modules/*' -prune -exec rm -rf {} +
	rm -rf $(FRONTEND)/dist $(BACKEND)/coverage.xml $(BACKEND)/.coverage
