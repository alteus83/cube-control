@echo off
chcp 65001 >nul
cd /d "%~dp0"
rem Chiede i permessi di amministratore (servono per leggere le temperature)
net session >nul 2>&1
if errorlevel 1 (
  powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
  exit /b
)
rem Avvia il programma SENZA finestra nera (pythonw). I messaggi vanno nel file log.txt.
rem Per fermarlo usa ferma.bat.
start "" ".venv\Scripts\pythonw.exe" main.py
exit /b
