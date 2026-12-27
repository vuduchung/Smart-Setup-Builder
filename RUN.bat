@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Please run BUILD.bat first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" src\main.py
