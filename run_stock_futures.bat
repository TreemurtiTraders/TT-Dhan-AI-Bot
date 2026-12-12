@echo off
REM Stock futures paper bot (Scanner top gainers/losers + Rule-Based setup). Start ~09:15 IST, Mon-Fri.
cd /d "%~dp0"
if exist venv\Scripts\activate.bat call venv\Scripts\activate.bat
python stock_futures_main.py >> logs\stock_futures_stdout.log 2>&1
