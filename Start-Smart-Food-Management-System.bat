@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto dependencies
py -3.13 -m venv .venv
if errorlevel 1 python -m venv .venv
if errorlevel 1 goto failed
:dependencies
set "PY=.venv\Scripts\python.exe"
if exist .venv\installed.txt fc /B requirements.txt .venv\installed.txt >nul 2>&1
if not exist .venv\installed.txt goto install
if not errorlevel 1 goto setup
:install
"%PY%" -m pip install -r requirements.txt
if errorlevel 1 goto failed
copy /Y requirements.txt .venv\installed.txt >nul
:setup
if not exist .env goto initialize
if exist .venv\ready.txt goto launch
:initialize
"%PY%" setup_local.py
if errorlevel 1 goto failed
echo configured > .venv\ready.txt
:launch
echo Open http://127.0.0.1:8000/ in your browser. Press Ctrl+C to stop.
"%PY%" manage.py runserver 127.0.0.1:8000
if errorlevel 1 goto failed
exit /b 0
:failed
echo Check the message above and README.md. Fix the issue and try again.
pause
exit /b 1
