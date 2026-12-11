.PHONY: dev dev-backend dev-frontend db-up db-down db-migrate db-seed ingest-sync worker test lint typecheck build

dev-backend:
	cd backend && .venv/Scripts/python -m uvicorn app.main:app --reload --port 8000

dev-frontend:
	cd frontend && npm run dev

db-up:
	docker compose up -d postgres redis

db-down:
	docker compose down

db-migrate:
	cd backend && .venv/Scripts/python -m alembic upgrade head

db-seed:
	cd backend && .venv/Scripts/python -m app.seed

ingest-sync:
	cd backend && .venv/Scripts/python -m app.worker.tasks sync

worker:
	cd backend && .venv/Scripts/python -m celery -A app.worker.celery_app worker -B --loglevel=info

test:
	cd backend && .venv/Scripts/python -m pytest
	cd frontend && npm run test

lint:
	cd backend && .venv/Scripts/python -m ruff check .
	cd frontend && npm run lint

typecheck:
	cd frontend && npm run typecheck

build:
	cd frontend && npm run build
