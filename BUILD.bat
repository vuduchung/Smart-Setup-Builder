@echo off
setlocal EnableExtensions
cd /d "%~dp0"
title Smart Setup Builder - Build

set "LOG=%~dp0build.log"
echo ========================================== 
echo       SMART SETUP BUILDER - BUILD
echo ==========================================
echo.
echo Build started: %date% %time% > "%LOG%"
echo Project: %CD% >> "%LOG%"

where py >nul 2>&1
if errorlevel 1 goto :check_python
set "PYTHON=py -3"
goto :python_found

:check_python
where python >nul 2>&1
if errorlevel 1 goto :no_python
set "PYTHON=python"

:python_found
echo [1/4] Checking Python...
%PYTHON% --version
if errorlevel 1 goto :fail
%PYTHON% --version >> "%LOG%" 2>&1

if exist ".venv\Scripts\python.exe" goto :venv_ready
echo [2/4] Creating virtual environment...
%PYTHON% -m venv .venv >> "%LOG%" 2>&1
if errorlevel 1 goto :fail

:venv_ready
echo [3/4] Installing required packages...
".venv\Scripts\python.exe" -m pip install --upgrade pip >> "%LOG%" 2>&1
if errorlevel 1 goto :fail
".venv\Scripts\python.exe" -m pip install -r requirements.txt >> "%LOG%" 2>&1
if errorlevel 1 goto :fail

echo [4/4] Building application...
if not exist "assets\smart_setup_builder.ico" goto :missing_icon
if not exist "src\main.py" goto :missing_source

".venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean --windowed --onefile --name SmartSetupBuilder --icon "assets\smart_setup_builder.ico" --add-data "assets;assets" --add-data "src\installer_runtime.cs;src" --collect-all PySide6 "src\main.py" >> "%LOG%" 2>&1
if errorlevel 1 goto :fail

echo.
echo BUILD SUCCESSFUL
echo Output: dist\SmartSetupBuilder.exe
echo Log: build.log
echo.
pause
exit /b 0

:no_python
echo [ERROR] Python was not found.
echo Install Python 3.11 or newer, then run this file again.
echo https://www.python.org/downloads/
echo.
echo Python check failed. >> "%LOG%"
pause
exit /b 1

:missing_icon
echo [ERROR] Icon file is missing: assets\smart_setup_builder.ico
echo Icon file missing. >> "%LOG%"
pause
exit /b 1

:missing_source
echo [ERROR] Source file is missing: src\main.py
echo Source file missing. >> "%LOG%"
pause
exit /b 1

:fail
echo.
echo BUILD FAILED. Please send build.log to the developer.
echo Log: %LOG%
echo.
pause
exit /b 1
