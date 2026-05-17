#!/bin/bash
# ─────────────────────────────────────────────────────────────
# setup_local.sh
# Sets up the Django app locally from scratch
# Usage: bash scripts/setup_local.sh
# ─────────────────────────────────────────────────────────────

set -e  # exit immediately on any error

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  Landscape Gardening Platform — Local Setup"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# ── Step 1 — Check Python version ───────────────────────────
echo ""
echo "→ Checking Python version..."
python3 --version || { echo "ERROR: Python 3 not found. Install Python 3.11+"; exit 1; }

# ── Step 2 — Create virtual environment ─────────────────────
echo ""
echo "→ Creating virtual environment..."
if [ ! -d ".venv" ]; then
    python3 -m venv .venv
    echo "  Created .venv"
else
    echo "  .venv already exists — skipping"
fi

# ── Step 3 — Activate virtual environment ───────────────────
echo ""
echo "→ Activating virtual environment..."
source .venv/bin/activate

# ── Step 4 — Install dependencies ───────────────────────────
echo ""
echo "→ Installing dependencies..."
pip install --quiet --upgrade pip
pip install --quiet django djangorestframework django-filter pytest pytest-cov

# ── Step 5 — Run migrations ─────────────────────────────────
echo ""
echo "→ Running migrations..."
python manage.py migrate

# ── Step 6 — Run tests ──────────────────────────────────────
echo ""
echo "→ Running test suite..."
pytest --tb=short -q

# ── Step 7 — Create superuser prompt ────────────────────────
echo ""
echo "→ Create admin superuser? (y/n)"
read -r CREATE_SUPERUSER
if [ "$CREATE_SUPERUSER" = "y" ]; then
    python manage.py createsuperuser
fi

# ── Done ────────────────────────────────────────────────────
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  Setup complete."
echo ""
echo "  Start the server:"
echo "    source .venv/bin/activate"
echo "    python manage.py runserver"
echo ""
echo "  URLs:"
echo "    Admin:  http://127.0.0.1:8000/admin/"
echo "    API:    http://127.0.0.1:8000/api/gardening/appointments/"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"