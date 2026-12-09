@echo off
rem Avvia Octavia Lab: la prima volta prepara Python e le librerie (serve internet).
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Prima installazione, attendere...
  python -m venv .venv || goto nopython
  .venv\Scripts\python -m pip install --upgrade pip
  .venv\Scripts\python -m pip install -r requirements.txt || goto fail
)
.venv\Scripts\python -m octavialab %*
if errorlevel 1 pause
exit /b
:nopython
echo Python non trovato. Installalo da python.org (spunta "Add Python to PATH") e riprova.
pause
exit /b 1
:fail
echo Installazione delle librerie non riuscita: controlla la connessione e riprova.
rmdir /s /q .venv
pause
exit /b 1
