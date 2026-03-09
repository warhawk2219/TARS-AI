@echo off
title TARS — Ghost Protocol
color 0F

REM ══════════════════════════════════════════════════════
REM  TARS Desktop Shortcut
REM  Place this .bat anywhere (Desktop, Taskbar, etc.)
REM  Edit the line below to point to your tars_app folder
REM ══════════════════════════════════════════════════════

set "TARS_DIR=C:\tars_app"

REM ── Do not edit below this line ───────────────────────

if not exist "%TARS_DIR%\app.py" (
    echo.
    echo  [ERROR] TARS not found at: %TARS_DIR%
    echo.
    echo  Edit this .bat file and set TARS_DIR to where
    echo  you extracted tars_app. Example:
    echo.
    echo    set "TARS_DIR=C:\Users\YourName\Desktop\tars_app"
    echo.
    pause
    exit /b
)

echo.
echo   ░░░░░  GHOST PROTOCOL INITIATED  ░░░░░
echo.

python --version >nul 2>&1
if errorlevel 1 (
    echo  [ERROR] Python not found. Install from python.org
    pause
    exit /b
)

pip install flask psutil requests --quiet 2>nul

cd /d "%TARS_DIR%"
start "" http://127.0.0.1:5000
python app.py

pause
