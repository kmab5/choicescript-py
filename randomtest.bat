@echo off
REM ChoiceScript Python Engine - RandomTest Script
REM Runs 1000 random playthroughs by default to find runtime errors

cd /d "%~dp0"

where python >nul 2>nul
if %errorlevel% neq 0 (
    echo Error: Python is not installed or not in PATH
    pause
    exit /b 1
)

REM Default to 1000 iterations, but allow override via first argument
set ITERATIONS=%1
if "%ITERATIONS%"=="" set ITERATIONS=1000

echo Running RandomTest with %ITERATIONS% iterations...
python run.py randomtest --iterations %ITERATIONS% --no-show-choices %2 %3 %4 %5
