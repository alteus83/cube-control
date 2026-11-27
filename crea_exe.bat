@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Creo CubeControl.exe nella cartella dist\CubeControl ...
".venv\Scripts\python.exe" -m pip install --quiet pyinstaller
".venv\Scripts\python.exe" strumenti\crea_exe.py
if errorlevel 1 (
  echo.
  echo Qualcosa e' andato storto: copia il testo qui sopra e mandalo a Claude.
)
pause
