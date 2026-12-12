@echo off
setlocal
cd /d "%~dp0"
title AI-1.0.0 Installer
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
    echo Fetching Python and Ollama automatically - no browser needed.
    echo The setup wizard will open in a moment.
    powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0bootstrap.ps1"
    if errorlevel 1 (
        echo.
        echo Automatic setup failed ^(check your internet connection^).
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
set "PYW=%PY:python.exe=pythonw.exe%"
if exist "%PYW%" (
    start "" "%PYW%" "%~dp0wizard.py"
    exit /b 0
)
%PY% -c "import tkinter" >nul 2>nul
if not errorlevel 1 (
    start "" "%PY%" "%~dp0wizard.py"
    exit /b 0
)
echo Opening the console installer instead ^(tkinter is missing^).
%PY% setup_windows.py --register --launch
if errorlevel 1 (
    echo.
    echo Installation hit a problem. Read the messages above,
    echo then run this file again after fixing them.
)
pause
