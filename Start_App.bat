@echo off
REM Starts the bot and opens the dashboard in your browser. Close this window (or Ctrl+C) to stop.
cd /d "%~dp0"
title Treemurti Bot
if not exist venv\Scripts\activate.bat (
  echo venv not found - run Install.bat first.
  pause & exit /b 1
)
call venv\Scripts\activate.bat
if not exist logs mkdir logs
python app.py %*
echo.
echo Bot stopped. See logs\ for details.
pause
