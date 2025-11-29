@echo off
REM ChoiceScript Python Engine - Full Test Suite
REM Runs QuickTest + 1000 RandomTest iterations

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

echo ==============================================
echo   ChoiceScript Full Test Suite
echo ==============================================
echo.

REM Run QuickTest
echo Step 1: Running QuickTest...
echo ----------------------------------------------
python run.py quicktest
if %errorlevel% neq 0 (
    echo.
    echo QuickTest FAILED - Fix errors before running RandomTest
    pause
    exit /b 1
)

echo.

REM Run RandomTest
echo Step 2: Running RandomTest (%ITERATIONS% iterations)...
echo ----------------------------------------------
python run.py randomtest --iterations %ITERATIONS% --no-show-choices

set RESULT=%errorlevel%

echo.
echo ==============================================
if %RESULT% equ 0 (
    echo   ALL TESTS PASSED
) else (
    echo   TESTS FAILED
)
echo ==============================================

if %RESULT% neq 0 pause
exit /b %RESULT%
