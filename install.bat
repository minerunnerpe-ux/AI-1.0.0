@echo off
setlocal
cd /d "%~dp0"
python -m venv .venv
if errorlevel 1 (
    echo Failed to create the virtual environment. Is Python 3.11+ installed and on PATH?
    exit /b 1
)
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -r requirements.txt
".venv\Scripts\python.exe" -m pip install -r requirements-dev.txt
if errorlevel 1 (
    echo Dependency installation failed. Check your internet connection and retry.
    exit /b 1
)
echo.
echo Setup complete. Run the assistant with: .venv\Scripts\python main.py
