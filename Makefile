.PHONY: install test test-backend test-frontend types dev

install:
	uv venv --python 3.10 backend/.venv
	uv pip install --python backend/.venv/bin/python -e "backend[dev]"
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
