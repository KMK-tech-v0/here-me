@echo off
REM BI Dashboard Startup Script for Windows
REM This script sets up and starts the BI Dashboard

echo ========================================
echo BI Dashboard - Windows Startup Script
echo ========================================

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.8 or higher
    pause
    exit /b 1
)

REM Create virtual environment if it doesn't exist
if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv
    if errorlevel 1 (
        echo ERROR: Failed to create virtual environment
        pause
        exit /b 1
    )
)

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat
if errorlevel 1 (
    echo ERROR: Failed to activate virtual environment
    pause
    exit /b 1
)

REM Install dependencies
echo Installing dependencies...
pip install -r backend\requirements.txt
if errorlevel 1 (
    echo ERROR: Failed to install dependencies
    pause
    exit /b 1
)

REM Start the dashboard
echo.
echo ========================================
echo Starting BI Dashboard...
echo ========================================
echo.
echo Dashboard will be available at: http://localhost:8000
echo Press Ctrl+C to stop the server
echo.

python start_dashboard.py

pause