@echo off
REM ChoiceScript Python Engine - QuickTest Script
REM Validates syntax and checks all branches are reachable

cd /d "%~dp0"

where python >nul 2>nul
if %errorlevel% neq 0 (
    echo Error: Python is not installed or not in PATH
    pause
    exit /b 1
)

echo Running QuickTest...
python run.py quicktest %*
