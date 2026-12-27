@echo off
setlocal
cd /d "%~dp0"
title Smart Setup Builder - Build

echo ==========================================
echo        SMART SETUP BUILDER - BUILD
echo ==========================================
echo.

where py >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Python Launcher (py) not found.
  echo Install Python 3.11 or newer from https://www.python.org/downloads/
  echo Remember to enable the Python Launcher during installation.
  pause
  exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
  echo [1/4] Creating virtual environment...
  py -3 -m venv .venv
  if errorlevel 1 goto :fail
)

echo [2/4] Updating pip...
".venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto :fail

echo [3/4] Installing requirements...
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto :fail

echo [4/4] Building executable...
if not exist "assets\smart_setup_builder.ico" (
  echo [ERROR] Missing assets\smart_setup_builder.ico
  goto :fail
)

".venv\Scripts\pyinstaller.exe" --noconfirm --clean --windowed --onefile ^
  --name SmartSetupBuilder ^
  --icon "assets\smart_setup_builder.ico" ^
  --add-data "assets;assets" ^
  --collect-all PySide6 ^
  src\main.py
if errorlevel 1 goto :fail

echo.
echo [SUCCESS] dist\SmartSetupBuilder.exe
echo The app icon has been embedded in the EXE.
pause
exit /b 0

:fail
echo.
echo [FAILED] Build did not complete. Review the error above.
pause
exit /b 1
