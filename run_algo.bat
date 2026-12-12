@echo off
REM Launcher for Windows Task Scheduler. Start 09:00 IST, Mon-Fri.
cd /d "%~dp0"
if exist venv\Scripts\activate.bat call venv\Scripts\activate.bat
python main.py >> logs\scheduler_stdout.log 2>&1
