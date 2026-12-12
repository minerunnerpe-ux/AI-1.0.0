@echo off
setlocal
cd /d "%~dp0"
title AI-1.0.0 Installer
echo ============================================
echo   AI-1.0.0 - offline personal AI installer
echo ============================================
echo.
set "PY="
py -3 -c "import sys" >nul 2>nul && set "PY=py -3"
if not defined PY (
    python -c "import sys" >nul 2>nul && set "PY=python"
)
if not defined PY (
    echo Python 3.11 or newer is required and was not found.
    echo.
    set /p OPENPAGE="Press Enter to open the Python download page, or type S to skip: "
    if /i not "%OPENPAGE%"=="S" start https://www.python.org/downloads/
    echo After installing Python, run this file again.
    pause
    exit /b 1
)
echo Found Python launcher: %PY%
echo.
%PY% setup_windows.py --register --launch
if errorlevel 1 (
    echo.
    echo Installation hit a problem. Read the messages above,
    echo then run this file again after fixing them.
    pause
    exit /b 1
)
echo.
echo ============================================
echo   All set! The assistant is now running
echo   silently and will start on every login.
echo   Read MANUAL.pdf for the full guide.
echo ============================================
pause
