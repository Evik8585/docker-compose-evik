@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (python lab.py up) else (py -3 lab.py up)
if errorlevel 1 goto failed
start "" http://127.0.0.1:8001/
exit /b 0
:failed
echo Check Docker Desktop and Python 3.9+.
pause
exit /b 1
