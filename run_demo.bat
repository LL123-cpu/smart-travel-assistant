@echo off
setlocal

cd /d "%~dp0"

if not exist ".env" (
    echo [run_demo] Missing .env in "%CD%".
    echo [run_demo] This launcher only supports the ready-to-demo environment.
    pause
    exit /b 1
)

set "PYTHON_EXE="
if exist ".venv\Scripts\python.exe" set "PYTHON_EXE=%CD%\.venv\Scripts\python.exe"
if not defined PYTHON_EXE if exist "venv\Scripts\python.exe" set "PYTHON_EXE=%CD%\venv\Scripts\python.exe"

if not defined PYTHON_EXE (
    where python >nul 2>nul
    if not errorlevel 1 set "PYTHON_EXE=python"
)

if not defined PYTHON_EXE (
    echo [run_demo] Python was not found.
    echo [run_demo] Expected .venv\Scripts\python.exe, venv\Scripts\python.exe, or python in PATH.
    pause
    exit /b 1
)

echo [run_demo] Using Python: %PYTHON_EXE%
"%PYTHON_EXE%" "%~dp0run_demo.py"

if errorlevel 1 (
    echo [run_demo] Demo startup failed.
    pause
    exit /b 1
)

echo [run_demo] Demo windows started. You can close this launcher window.
endlocal
