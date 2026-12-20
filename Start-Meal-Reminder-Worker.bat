@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Set up the project virtual environment first.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" manage.py send_meal_reminders --watch
pause
