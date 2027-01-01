# Bastionary development and deployment commands
.DEFAULT_GOAL := help

PY ?= python
PORT ?= 8400

.PHONY: help install dev test test-ui lint sdk-check check migrate seed db-reset test-users

help: ## show available commands
	@grep -E '^[a-zA-Z0-9_-]+:.*## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*## "}; {printf "%-12s %s\n", $$1, $$2}'

install: ## install runtime and development requirements
	$(PY) -m pip install -r requirements.txt -r requirements-dev.txt

dev: ## run the development server with reload enabled
	$(PY) -m uvicorn main:app --app-dir app --reload --port $(PORT)

test: ## run the test suite
	$(PY) -m pytest -q

test-ui: ## run the browser tests (needs requirements-ui.txt and Edge, Chrome or Playwright's Chromium)
	$(PY) -m pytest -q tests/ui

lint: ## run Ruff checks
	ruff check .

sdk-check: ## verify the generated JavaScript SDK
	$(PY) scripts/generate_bastion_js.py --check

check: lint sdk-check test ## run lint, SDK, and test checks

migrate: ## apply database migrations
	alembic upgrade head

seed: ## seed roles, permissions, and the first administrator
	$(PY) scripts/seed.py

db-reset: ## reset the local SQLite database; refuses when BASTION_DATABASE_URL is set
	@if [ -n "$(BASTION_DATABASE_URL)" ] || grep -qs '^BASTION_DATABASE_URL=' .env; then echo "error: db-reset refuses when BASTION_DATABASE_URL is set" >&2; exit 1; fi
	rm -f app/bastion.db
	alembic upgrade head
	$(PY) scripts/seed.py

test-users: ## explain how the first administrator is created
	@echo "The first administrator comes from BASTION_SUPERADMIN_EMAIL and BASTION_SUPERADMIN_PASSWORD and is created by make seed; this target creates no accounts itself."
