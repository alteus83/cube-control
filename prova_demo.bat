@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Prova grafica con dati FINTI. Chiudi questa finestra per fermarla.
".venv\Scripts\python.exe" main.py --demo
if errorlevel 1 pause
