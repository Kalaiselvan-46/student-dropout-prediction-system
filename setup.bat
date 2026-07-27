@echo off
REM ============================================================
REM  EduGuard AI — Dropout Prediction System
REM  Windows Setup Script
REM  Usage: setup.bat
REM ============================================================

echo.
echo  ======================================================
echo    EduGuard AI - Dropout Prediction System
echo  ======================================================
echo.

REM Check Python
python --version >nul 2>&1
IF ERRORLEVEL 1 (
    echo ERROR: Python not found! Please install Python 3.9+
    echo Download from: https://www.python.org/downloads/
    pause & exit /b 1
)

echo [1/7] Creating virtual environment...
if not exist "venv" (
    python -m venv venv
)
call venv\Scripts\activate.bat

echo [2/7] Installing packages...
pip install --upgrade pip -q
pip install Django==4.2.7 scikit-learn pandas numpy channels reportlab openpyxl joblib whitenoise python-dotenv Pillow -q
pip install xgboost -q 2>nul

echo [3/7] Setting up .env...
if not exist ".env" (
    copy .env.example .env
)

echo [4/7] Training ML model...
python -c "import sys; sys.path.insert(0,'.'); import os; os.environ.setdefault('DJANGO_SETTINGS_MODULE','dropout_prediction.settings'); from utils.ml_engine import train_model; train_model()"

echo [5/7] Running migrations...
python manage.py makemigrations dropout_app
python manage.py migrate

echo [6/7] Seeding demo data...
python manage.py seed_demo

echo [7/7] Collecting static files...
python manage.py collectstatic --no-input 2>nul

echo.
echo  ======================================================
echo    SUCCESS! EduGuard AI is ready!
echo  ======================================================
echo.
echo  Login Credentials:
echo    Admin:   admin / admin123
echo    Teacher: teacher1 / teacher123
echo    Student: student1 / student123 (High Risk)
echo    Student: student5 / student123 (Low Risk)
echo.
echo  Starting server at: http://127.0.0.1:8000
echo.

python manage.py runserver 0.0.0.0:8000
pause
