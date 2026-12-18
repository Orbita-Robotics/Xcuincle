.PHONY: install test test-backend test-frontend types dev

install:
	python3 -m venv backend/.venv
	backend/.venv/bin/pip install -e "backend[dev]"
	cd frontend && npm install

types:
	cd frontend && npm run gen:types

test: test-backend test-frontend

test-backend:
	cd backend && .venv/bin/python -m pytest

test-frontend:
	cd frontend && npm test

dev:
	cd backend && .venv/bin/uvicorn app.main:app --reload --port 8000
