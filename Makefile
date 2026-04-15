# ─── MORO Makefile ────────────────────────────────────────────────────
# Usage:
#   make setup       — install all dependencies
#   make dev         — run backend + frontend in parallel
#   make backend     — run backend only
#   make frontend    — run frontend only
#   make test        — run unit tests
#   make smoke       — run smoke tests (requires running server)
#   make docker      — build and start with docker-compose
#   make clean       — remove caches and build artifacts
# ─────────────────────────────────────────────────────────────────────

.PHONY: setup backend frontend dev test smoke docker clean help

PYTHON  := python3
PIP     := $(PYTHON) -m pip
VENV    := backend/.venv
ACTIVATE := source $(VENV)/bin/activate &&

help:
	@echo ""
	@echo "  MORO — Multi-Objective Route Optimization"
	@echo ""
	@echo "  make setup      Install all dependencies"
	@echo "  make dev        Run backend + frontend (parallel)"
	@echo "  make backend    Run FastAPI backend only"
	@echo "  make frontend   Run Vite frontend only"
	@echo "  make test       Run unit tests"
	@echo "  make smoke      Smoke-test running server"
	@echo "  make docker     Launch via docker-compose"
	@echo "  make clean      Remove caches + build artifacts"
	@echo ""

# ── Setup ─────────────────────────────────────────────────────────────
setup: setup-backend setup-frontend

setup-backend:
	@echo "→ Setting up Python environment..."
	$(PYTHON) -m venv $(VENV)
	$(ACTIVATE) $(PIP) install --upgrade pip
	$(ACTIVATE) $(PIP) install -r backend/requirements.txt
	cp -n backend/.env.example backend/.env || true
	mkdir -p backend/data/gtfs backend/data/cache
	@echo "✓ Backend ready"

setup-frontend:
	@echo "→ Installing Node dependencies..."
	cd frontend && npm install
	@echo "✓ Frontend ready"

# ── Dev servers ───────────────────────────────────────────────────────
dev:
	@echo "→ Starting MORO (backend + frontend)..."
	$(MAKE) -j2 backend frontend

backend:
	@echo "→ Starting FastAPI on :8000..."
	cd backend && $(ACTIVATE) uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

frontend:
	@echo "→ Starting Vite on :5173..."
	cd frontend && npm run dev

# ── Tests ─────────────────────────────────────────────────────────────
test:
	@echo "→ Running unit tests..."
	cd backend && $(ACTIVATE) $(PYTHON) tests/test_core.py

smoke:
	@echo "→ Running smoke tests against localhost:8000..."
	cd backend && $(ACTIVATE) $(PYTHON) smoke_test.py

# ── Docker ────────────────────────────────────────────────────────────
docker:
	@echo "→ Building and launching with docker-compose..."
	docker-compose up --build

docker-down:
	docker-compose down

# ── Clean ─────────────────────────────────────────────────────────────
clean:
	@echo "→ Cleaning caches..."
	find backend -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find backend -name "*.pyc" -delete 2>/dev/null || true
	rm -rf backend/data/cache/*.pkl
	rm -rf frontend/dist
	rm -rf frontend/node_modules/.vite
	@echo "✓ Clean complete"
