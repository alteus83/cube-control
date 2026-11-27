@echo off
chcp 65001 >nul
cd /d "%~dp0"
rem Come avvia.bat ma con la finestra nera visibile: serve per capire i problemi.
net session >nul 2>&1
if errorlevel 1 (
  powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
  exit /b
)
echo Cube Control in esecuzione. Chiudi questa finestra per fermarlo.
".venv\Scripts\python.exe" main.py
if errorlevel 1 pause
