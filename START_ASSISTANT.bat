@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\pythonw.exe" (
    echo The assistant is not installed yet. Double-click INSTALL.bat first.
    pause
    exit /b 1
)
start "" ".venv\Scripts\pythonw.exe" "service.pyw"
echo The assistant is starting silently.
echo Wake it by saying its name (or "hey you" before you name it).
timeout /t 2 >nul
