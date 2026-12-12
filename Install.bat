@echo off
REM ===== Treemurti Traders Algo - one-click installer (Windows) =====
REM Double-click this file. It makes a private Python environment, installs the libraries,
REM and puts a "Treemurti Bot" shortcut on your Desktop.
setlocal
cd /d "%~dp0"
title Treemurti Bot - Install

where python >nul 2>nul
if errorlevel 1 (
  echo.
  echo [ERROR] Python not found. Install Python 3.10+ from https://www.python.org/downloads/
  echo         and tick "Add Python to PATH" during install. Then run Install.bat again.
  pause & exit /b 1
)
python -c "import sys; sys.exit(0 if sys.version_info>=(3,10) else 1)"
if errorlevel 1 (
  echo [ERROR] Python 3.10 or newer is required.
  python --version
  pause & exit /b 1
)

if not exist venv (
  echo Creating virtual environment...
  python -m venv venv || (echo [ERROR] venv creation failed & pause & exit /b 1)
)
call venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt || (echo [ERROR] Library install failed - check internet & pause & exit /b 1)

if not exist logs mkdir logs
if not exist data mkdir data

echo Creating Desktop shortcut...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Desktop')+'\Treemurti Bot.lnk');$s.TargetPath='%~dp0Start_App.bat';$s.WorkingDirectory='%~dp0';$s.Description='Treemurti Traders Algo';$s.Save()"

echo.
echo ======================================================
echo  Install complete.
echo  1) Open config.json and fill your Dhan client_id / access_token
echo     (keep "paper_mode": true while testing)
echo  2) Start the app from the Desktop shortcut "Treemurti Bot"
echo ======================================================
pause
