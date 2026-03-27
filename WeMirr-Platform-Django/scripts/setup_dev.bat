@echo off
chcp 65001 >nul
REM ============================================
REM WeMirr Platform Django - Windows Setup Script
REM ============================================

REM Change to project root directory
cd /d "%~dp0\.."

echo Current directory: %cd%
echo.

echo ==========================================
echo WeMirr Platform Django - Dev Setup
echo ==========================================

REM Check Python version
python --version

REM Create virtual environment
if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv
)

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat

REM Install dependencies
echo Installing dependencies...
python -m pip install --upgrade pip
pip install -r requirements.txt

REM Copy env config
if not exist ".env" (
    echo Copying env config file...
    copy .env.example .env
    echo Please edit .env file to configure database
)

REM Run migrations
echo Running migrations...
python manage.py makemigrations --noinput 2>nul
python manage.py migrate --noinput

REM Initialize data
echo Initializing data...
python scripts\init_data.py

REM Collect static files
echo Collecting static files...
python manage.py collectstatic --noinput

echo.
echo ==========================================
echo Setup Complete!
echo ==========================================
echo.
echo Start dev server: python manage.py runserver
echo.
echo Default admin account:
echo   Username: admin
echo   Password: admin123
echo.

pause