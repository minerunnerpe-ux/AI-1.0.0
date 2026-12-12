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
    if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" (
        set "PY=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
    )
)
set "NEEDS_BOOT=0"
if not defined PY set "NEEDS_BOOT=1"
where ollama >nul 2>nul || set "NEEDS_BOOT=1"
if not exist "%LOCALAPPDATA%\Programs\Ollama\ollama.exe" (
    if defined NEEDS_BOOT if "%NEEDS_BOOT%"=="0" set "NEEDS_BOOT=1"
)
if "%NEEDS_BOOT%"=="1" (
    echo Missing Python and/or Ollama. Downloading and installing them now.
    echo No browser needed - this window handles everything, it just takes a while.
    echo.
    powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0bootstrap.ps1"
    if errorlevel 1 (
        echo.
        echo Automatic setup failed ^(check your internet connection^).
        echo You can also install Python and Ollama manually, then run this again.
        pause
        exit /b 1
    )
)
if not defined PY (
    py -3 -c "import sys" >nul 2>nul && set "PY=py -3"
    if not defined PY (
        python -c "import sys" >nul 2>nul && set "PY=python"
    )
    if not defined PY (
        if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" (
            set "PY=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
        )
    )
)
if not defined PY (
    echo Bootstrap finished but Python still was not found. Run this file again.
    pause
    exit /b 1
)
echo Found Python: %PY%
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
