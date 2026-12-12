@echo off
REM ABC short-sell scanner (alert only). Start ~10:55 IST, Mon-Fri.
cd /d "%~dp0"
if exist venv\Scripts\activate.bat call venv\Scripts\activate.bat
python scanner.py >> logs\scanner_stdout.log 2>&1
