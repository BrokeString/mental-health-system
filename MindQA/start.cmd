@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul
if exist ".venv\Scripts\python.exe" goto local
py -3.11 -V >nul 2>&1
if not errorlevel 1 goto launcher
python -X utf8 launch.py %*
goto done
:launcher
py -3.11 -X utf8 launch.py %*
goto done
:local
".venv\Scripts\python.exe" -X utf8 launch.py %*
:done
if errorlevel 1 pause
