@echo off
chcp 437 >nul
setlocal

set SCRIPT_DIR=%~dp0

echo ==============================
echo  Claude Status Tray - Setup
echo ==============================
echo Script dir: %SCRIPT_DIR%
echo.

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found. Please install Python from https://python.org
    pause
    exit /b 1
)

REM Install packages
echo [1/3] Installing packages...
python -m pip install --upgrade pystray pillow plyer requests
if errorlevel 1 (
    echo [ERROR] pip install failed.
    pause
    exit /b 1
)
echo [OK] Packages installed.

REM Register autostart via registry
echo [2/3] Registering autostart...
set REG_KEY=HKCU\Software\Microsoft\Windows\CurrentVersion\Run
set REG_NAME=ClaudeStatusTray
reg add "%REG_KEY%" /v "%REG_NAME%" /t REG_SZ /d "pythonw \"%SCRIPT_DIR%claude_tray.py\"" /f >nul
if errorlevel 1 (
    echo [WARN] Autostart registration failed. Run manually.
) else (
    echo [OK] Autostart registered.
)

REM Launch now
echo [3/3] Launching tray app...
start "" /b pythonw "%SCRIPT_DIR%claude_tray.py"
if errorlevel 1 (
    echo [WARN] Could not launch with pythonw. Trying python...
    start "" /b python "%SCRIPT_DIR%claude_tray.py"
)
echo [OK] Tray app started. Check the system tray.

echo.
echo ==============================
echo  Setup complete!
echo ==============================
echo.
echo To remove autostart:
echo   reg delete "%REG_KEY%" /v %REG_NAME% /f
echo.
pause
