@echo off
REM Run server for Person Tracking System (Windows)

cd /d "%~dp0"
call venv\Scripts\activate.bat

REM Default port 5001, can override with: run_server.bat 8080
set PORT=%1
if "%PORT%"=="" set PORT=5001

set HOST=%2
if "%HOST%"=="" set HOST=0.0.0.0

echo Starting Person Tracking Server...
echo Server will be available at: http://%HOST%:%PORT%
echo Press Ctrl+C to stop
echo.

python server.py %PORT% %HOST%

pause

