.PHONY: hooks install install-viz install-sdk test test-backend test-frontend test-e2e types dev dev-phone

# One-time: enable the git hooks (pre-commit + commit-msg).
hooks:
	uvx pre-commit install --hook-type pre-commit --hook-type commit-msg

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

install-sdk:
	uv pip install --python backend/.venv/bin/python numpy opencv-python-headless "cyclonedds==0.10.2"
	uv pip install --python backend/.venv/bin/python --no-deps \
	  "git+https://github.com/unitreerobotics/unitree_sdk2_python.git@814556d15970dd2ecf1c9984e845ca02ab07e206"

install-viz:
	uv pip install --python backend/.venv/bin/python -e "backend[viz]"

test-e2e:
	cd frontend && npx playwright test

# Mock mode, backend + frontend. Open http://localhost:5173
dev:
	@trap 'kill 0' INT TERM; \
	(cd backend && .venv/bin/uvicorn app.main:app --reload --port 8000) & \
	(cd frontend && npm run dev) & \
	wait

# Same, but over HTTPS so the phone can use speech recognition (accept the self-signed certificate).
dev-phone:
	@trap 'kill 0' INT TERM; \
	(cd backend && .venv/bin/uvicorn app.main:app --reload --port 8000) & \
	(cd frontend && HTTPS=1 npm run dev) & \
	wait
