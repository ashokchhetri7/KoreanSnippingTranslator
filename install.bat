@echo off
REM ============================================================
REM  KIIP Snipping Tool — Quick Install
REM  Created by Ashok
REM
REM  This script sets up everything from scratch on a new machine.
REM  Requirements: Python 3.10+ and pip
REM ============================================================

echo.
echo  ===================================
echo   KIIP Snipping Tool - Setup
echo   Created by Ashok
echo  ===================================
echo.

REM Check Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [!] Python not found. Please install Python 3.10+ from python.org
    echo     Make sure to check "Add Python to PATH" during installation.
    pause
    exit /b 1
)

echo [1/4] Installing Python dependencies...
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo [!] pip install failed. Check errors above.
    pause
    exit /b 1
)

echo.
echo [2/4] Installing Java (required for KoNLPy)...
echo       If Java is already installed, this step can be skipped.
where java >nul 2>&1
if %errorlevel% neq 0 (
    echo [!] Java not found. KoNLPy requires Java Runtime.
    echo     Download from: https://adoptium.net/
    echo     After installing Java, re-run this script.
    echo.
) else (
    echo       Java found!
)

echo.
echo [3/4] Setting up models...
if exist "setup_models.py" (
    python setup_models.py
) else (
    echo       setup_models.py not found — models should be pre-bundled.
)

echo.
echo [4/4] Done!
echo.
echo  ===================================
echo   INSTALLATION COMPLETE
echo  ===================================
echo.
echo  To run:  python main.py
echo  To build standalone .exe:  build.bat
echo.
echo  Hotkeys:
echo    F9   - OCR Snip (select screen region)
echo    F10  - Show/Hide toolbar
echo.

pause
