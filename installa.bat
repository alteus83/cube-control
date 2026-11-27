@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ==============================================
echo   Cube Control - installazione
echo ==============================================
echo.
py -3.12 --version >nul 2>&1
if errorlevel 1 (
  echo Python 3.12 non trovato.
  echo Installalo aprendo PowerShell e scrivendo:
  echo     winget install Python.Python.3.12
  echo poi chiudi e riapri questa finestra.
  pause
  exit /b 1
)
echo [1/4] Creo l'ambiente Python del programma...
if not exist ".venv\Scripts\python.exe" py -3.12 -m venv .venv
if errorlevel 1 goto errore
echo [2/4] Installo i componenti necessari...
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto errore
echo [3/4] Scarico le librerie per leggere i sensori...
".venv\Scripts\python.exe" strumenti\scarica_librerie.py
if errorlevel 1 goto errore
echo [4/4] Scarico PresentMon per leggere gli FPS senza RTSS...
".venv\Scripts\python.exe" strumenti\scarica_presentmon.py
echo.
echo Installazione completata!
pause
exit /b 0
:errore
echo.
echo Qualcosa e' andato storto: copia il testo qui sopra e mandalo a Claude.
pause
exit /b 1
