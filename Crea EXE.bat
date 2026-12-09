@echo off
rem Crea dist\OctaviaLab\OctaviaLab.exe (una volta sola, serve internet).
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  python -m venv .venv || goto nopython
)
.venv\Scripts\python -m pip install -r requirements.txt pyinstaller || goto fail
.venv\Scripts\python build_exe.py || goto fail
echo.
echo Eseguibile pronto nella cartella dist\OctaviaLab
explorer dist\OctaviaLab
pause
exit /b
:nopython
echo Python non trovato. Installalo da python.org (spunta "Add Python to PATH") e riprova.
pause
exit /b 1
:fail
echo Creazione non riuscita: vedi i messaggi sopra.
pause
exit /b 1
