@echo off
setlocal
cd /d "%~dp0"

rem Pick the first interpreter that can actually import PyQt6. This machine may
rem have several Python installs, and only one of them has the dependencies.
set "PYW="
call :try "%~dp0.venv\Scripts\pythonw.exe"
call :try "%~dp0venv\Scripts\pythonw.exe"
rem "where" lists every interpreter on PATH; keep the first one that works.
for /f "delims=" %%I in ('where pythonw 2^>nul') do call :try "%%I"

if not defined PYW goto :no_pyqt

start "" "%PYW%" "%~dp0main.py"
exit /b 0

:try
if defined PYW goto :eof
if "%~1"=="" goto :eof
if not exist "%~1" goto :eof
"%~1" -c "import PyQt6" >nul 2>&1
if errorlevel 1 goto :eof
set "PYW=%~f1"
goto :eof

:no_pyqt
echo DeskCompy could not start.
echo.
echo No Python with PyQt6 was found. If Python is installed, run:
echo.
echo     py -m pip install -r requirements.txt
echo.
echo If you use a virtual environment, create it in this folder first.
echo See README.md for the full setup steps.
echo.
pause
exit /b 1
