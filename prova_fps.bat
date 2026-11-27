@echo off
chcp 65001 >nul
cd /d "%~dp0"
net session >nul 2>&1
if errorlevel 1 (
  powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
  exit /b
)
echo Lancia un gioco: per 30 secondi mostro gli FPS letti.
".venv\Scripts\python.exe" main.py --fps
pause
