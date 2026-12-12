@echo off
cd /d "%~dp0"
set PY=%LocalAppData%\Programs\Python\Python312\python.exe
if not exist "%PY%" set PY=py -3
%PY% -m venv venv || exit /b 1
venv\Scripts\python.exe -m pip install --upgrade pip
venv\Scripts\python.exe -m pip install -r requirements.txt || exit /b 1
if not exist logs mkdir logs
if not exist data mkdir data
exit /b 0
