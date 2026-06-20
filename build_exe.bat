@echo off
title DRP Toolkit Builder
echo ==========================================
echo       DRP TOOLKIT EXECUTABLE BUILDER
echo ==========================================
echo.
echo [*] Step 1: Installing build dependencies (pyinstaller)...
python -m pip install pyinstaller
if %errorlevel% neq 0 (
    echo.
    echo [-] Error: Failed to install pyinstaller via pip.
    echo [-] Please make sure Python and pip are installed and you have internet access.
    echo.
    pause
    exit /b %errorlevel%
)

echo.
echo [*] Step 2: Compiling python code into standalone EXE...
echo [*] This will package customtkinter, tkinterdnd2, and all assets.
echo [*] Please wait, this may take a minute...
echo.

python -m PyInstaller --noconsole --onefile --collect-all customtkinter --collect-all tkinterdnd2 --name="DRP_Toolkit" run.py

if %errorlevel% neq 0 (
    echo.
    echo [-] Error: PyInstaller build failed.
    echo.
    pause
    exit /b %errorlevel%
)

echo.
echo ==========================================
echo [+] SUCCESS! Standalone EXE generated successfully!
echo [+] The executable is located at: dist\DRP_Toolkit.exe
echo ==========================================
echo.
pause
