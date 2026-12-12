@echo off
REM Builds the .exe and then the Windows installer (installer_output\Treemurti_Algo_Setup.exe).
REM Needs Inno Setup 6 installed (https://jrsoftware.org/isinfo.php).
setlocal
cd /d "%~dp0"
call build_exe.bat
set ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe
if not exist "%ISCC%" set ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe
if not exist "%ISCC%" ( echo Inno Setup 6 not found. Install it, then run this again. & pause & exit /b 1 )
"%ISCC%" setup\Treemurti_Setup.iss || (echo INSTALLER BUILD FAILED & pause & exit /b 1)
echo.
echo Done: installer_output\Treemurti_Algo_Setup.exe
pause
