@echo off
chcp 65001 >nul
cd /d "%~dp0"
rem Ferma Cube Control avviato senza finestra (chiude solo il suo programma).
net session >nul 2>&1
if errorlevel 1 (
  powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
  exit /b
)
powershell -NoProfile -Command "$p = (Resolve-Path '.venv\Scripts\pythonw.exe').Path; $f = Get-Process pythonw -ErrorAction SilentlyContinue | Where-Object { $_.Path -eq $p }; if ($f) { $f | Stop-Process -Force; 'Cube Control fermato.' } else { 'Cube Control non era in esecuzione.' }"
timeout /t 3 >nul
