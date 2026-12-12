@echo off
REM Builds a standalone Treemurti_Algo.exe (no Python needed on the target PC).
REM Run on a Windows PC that already ran Install.bat. Needs internet for PyInstaller.
setlocal
cd /d "%~dp0"
if not exist venv\Scripts\activate.bat ( echo Run Install.bat first. & pause & exit /b 1 )
call venv\Scripts\activate.bat
pip install pyinstaller || (echo PyInstaller install failed & pause & exit /b 1)
pyinstaller --noconfirm --clean Treemurti_Algo.spec || (echo BUILD FAILED & pause & exit /b 1)

set OUT=dist\Treemurti_Algo
if not exist "%OUT%\logs" mkdir "%OUT%\logs"
if not exist "%OUT%\data" mkdir "%OUT%\data"
copy /y config.json "%OUT%\config.json" >nul
copy /y data\exclude.txt "%OUT%\data\exclude.txt" >nul 2>nul
copy /y data\universe.csv.example "%OUT%\data\universe.csv.example" >nul 2>nul
copy /y INSTALL_README_MARATHI.md "%OUT%\" >nul 2>nul
echo.
echo Built: %OUT%\Treemurti_Algo.exe + Treemurti_StockFutures.exe + Treemurti_StockBacktest.exe  (edit %OUT%\config.json with your credentials)
pause
