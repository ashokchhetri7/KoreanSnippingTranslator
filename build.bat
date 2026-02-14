@echo off
REM ============================================================
REM  KIIP Snipping Tool — Build Script
REM  Created by Ashok
REM
REM  Prerequisites:
REM    pip install pyinstaller
REM
REM  Usage:
REM    build.bat
REM
REM  Output:
REM    dist\KIIP Snipping Tool\KIIP Snipping Tool.exe
REM ============================================================

echo.
echo  ===================================
echo   KIIP Snipping Tool - Build
echo   Created by Ashok
echo  ===================================
echo.

REM Check PyInstaller
where pyinstaller >nul 2>&1
if %errorlevel% neq 0 (
    echo [!] PyInstaller not found. Installing...
    pip install pyinstaller
)

REM Check models exist
if not exist "models\translation" (
    echo [!] WARNING: models\translation not found.
    echo     Run setup_models.py first to download models.
    echo.
)

echo [*] Building with PyInstaller...
echo.

pyinstaller kiip_snipping_tool.spec --noconfirm

if %errorlevel% equ 0 (
    echo.
    echo  ===================================
    echo   BUILD SUCCESSFUL
    echo  ===================================
    echo.
    echo  Output: dist\KIIP Snipping Tool\
    echo  Run:    "dist\KIIP Snipping Tool\KIIP Snipping Tool.exe"
    echo.
) else (
    echo.
    echo  [!] BUILD FAILED — check errors above
    echo.
)

pause
