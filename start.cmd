@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo First use: follow README.md to create .venv and install requirements.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -X utf8 launch.py
if errorlevel 1 pause
