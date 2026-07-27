#!/bin/bash
# ============================================================
#  EduGuard AI — Dropout Prediction System
#  One-click Setup & Run Script
#  Usage: bash setup.sh
# ============================================================

set -e

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
RED='\033[0;31m'
BOLD='\033[1m'
NC='\033[0m'

banner() {
echo -e "${CYAN}"
cat << 'EOF'
  ___    _         ____                     _      _    ___
 | __|  | |  _  _ / ___|  _  _  __ _  _ _ | |  __| |  / _ \  (_)
 | _|   | |_| || | |  _  | || |/ _` || '_|| | / _` | | (,) | | |
 |___| _|____\_,_| \___/  \_,_|\__,_||_|  |_| \__,_|  \___/ _|_|
          AI-Powered Dropout Prediction & Intervention System
EOF
echo -e "${NC}"
}

step() { echo -e "\n${BOLD}${CYAN}▶ $1${NC}"; }
ok()   { echo -e "  ${GREEN}✓ $1${NC}"; }
warn() { echo -e "  ${YELLOW}⚠ $1${NC}"; }
err()  { echo -e "  ${RED}✗ $1${NC}"; exit 1; }

banner

# ── CHECK PYTHON ──────────────────────────────────────────────
step "Checking Python version..."
PYTHON=$(command -v python3 || command -v python || err "Python not found! Install Python 3.9+")
PY_VERSION=$($PYTHON --version 2>&1 | cut -d' ' -f2)
ok "Found Python $PY_VERSION at $PYTHON"

# ── VIRTUAL ENVIRONMENT ───────────────────────────────────────
step "Setting up virtual environment..."
if [ ! -d "venv" ]; then
    $PYTHON -m venv venv
    ok "Virtual environment created"
else
    ok "Virtual environment already exists"
fi

# Activate
if [[ "$OSTYPE" == "msys" || "$OSTYPE" == "win32" || "$OSTYPE" == "cygwin" ]]; then
    source venv/Scripts/activate
else
    source venv/bin/activate
fi
ok "Virtual environment activated"

# ── INSTALL PACKAGES ─────────────────────────────────────────
step "Installing dependencies (this may take a few minutes)..."
pip install --upgrade pip -q

# Core packages first
pip install Django==4.2.7 -q && ok "Django installed"
pip install scikit-learn pandas numpy -q && ok "ML packages installed"
pip install channels -q && ok "Channels (WebSocket) installed"
pip install reportlab openpyxl -q && ok "Report packages installed"
pip install joblib whitenoise python-dotenv -q && ok "Utility packages installed"
pip install Pillow -q && ok "Pillow installed"

# Optional but useful
pip install xgboost -q 2>/dev/null && ok "XGBoost installed" || warn "XGBoost skipped (optional)"
pip install shap -q 2>/dev/null && ok "SHAP installed" || warn "SHAP skipped (optional)"
pip install plotly -q 2>/dev/null && ok "Plotly installed" || warn "Plotly skipped"

ok "All packages installed!"

# ── ENV FILE ─────────────────────────────────────────────────
step "Setting up environment file..."
if [ ! -f ".env" ]; then
    cp .env.example .env
    ok ".env file created from template"
    warn "Edit .env to configure email/SMS (optional for demo)"
else
    ok ".env file already exists"
fi

# ── TRAIN ML MODEL ───────────────────────────────────────────
step "Training ML prediction model..."
$PYTHON -c "
import sys; sys.path.insert(0,'.')
import os; os.environ.setdefault('DJANGO_SETTINGS_MODULE','dropout_prediction.settings')
from utils.ml_engine import train_model
train_model()
" && ok "ML model trained and saved!" || warn "Model training will happen on first request"

# ── DJANGO MIGRATIONS ────────────────────────────────────────
step "Running database migrations..."
$PYTHON manage.py makemigrations dropout_app --no-input -q
$PYTHON manage.py migrate --no-input
ok "Database migrations complete"

# ── SEED DEMO DATA ───────────────────────────────────────────
step "Seeding demo data..."
$PYTHON manage.py seed_demo
ok "Demo data seeded!"

# ── COLLECT STATIC ───────────────────────────────────────────
step "Collecting static files..."
$PYTHON manage.py collectstatic --no-input -q 2>/dev/null && ok "Static files collected" || warn "Static collection skipped"

# ── FINAL MESSAGE ────────────────────────────────────────────
echo ""
echo -e "${GREEN}${BOLD}╔══════════════════════════════════════════════════════════╗${NC}"
echo -e "${GREEN}${BOLD}║        🎓 EduGuard AI is ready to launch!                ║${NC}"
echo -e "${GREEN}${BOLD}╚══════════════════════════════════════════════════════════╝${NC}"
echo ""
echo -e "${BOLD}🔑 Demo Login Credentials:${NC}"
echo -e "  ${CYAN}Admin:${NC}     admin / admin123       (Full system access)"
echo -e "  ${CYAN}Teacher:${NC}   teacher1 / teacher123  (Student management)"
echo -e "  ${CYAN}Hi-Risk:${NC}   student1 / student123  (High risk demo)"
echo -e "  ${CYAN}Lo-Risk:${NC}   student5 / student123  (Low risk demo)"
echo ""
echo -e "${BOLD}🚀 Starting server...${NC}"
echo -e "  ${YELLOW}Open: http://127.0.0.1:8000${NC}"
echo ""

$PYTHON manage.py runserver 0.0.0.0:8000
