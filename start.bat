@echo off
REM ChoiceScript Python Engine - Quick Start Script (Windows)
REM This script starts the game server and opens it in a browser

cd /d "%~dp0"

REM Check if Python is available
where python >nul 2>nul
if %errorlevel% neq 0 (
    echo Error: Python is not installed or not in PATH
    pause
    exit /b 1
)

REM Check if frontend is built
if not exist "frontend\dist\index.html" (
    echo Frontend not built. Building now...
    cd frontend
    where npm >nul 2>nul
    if %errorlevel% equ 0 (
        call npm install
        call npm run build
    ) else (
        echo Warning: npm not found. Frontend will not be available.
        echo Install Node.js and run 'npm install ^&^& npm run build' in frontend/
    )
    cd ..
)

REM Run the game
echo Starting ChoiceScript game...
python run.py
