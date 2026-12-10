@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" goto create_venv
goto launch_app

:create_venv
where py >nul 2>nul
if errorlevel 1 goto missing_python
py -3 -c "import sys; sys.exit(0 if sys.version_info >= (3, 12) else 1)"
if errorlevel 1 goto old_python
py -3 -m venv .venv
if errorlevel 1 goto install_failed
call ".venv\Scripts\activate.bat"
python -m pip install --upgrade pip
if errorlevel 1 goto install_failed
python -m pip install -r requirements.txt
if errorlevel 1 goto install_failed

:launch_app
call ".venv\Scripts\activate.bat"
python launch_office_dashboard.py
if errorlevel 1 goto launch_failed
exit /b 0

:missing_python
echo Python 3.12 or later is required. Install Python from https://www.python.org/downloads/ and try again.
pause
exit /b 1

:old_python
echo Office Dashboard requires Python 3.12 or later.
pause
exit /b 1

:install_failed
echo Setup failed. Check your internet connection and try again.
pause
exit /b 1

:launch_failed
echo Office Dashboard could not start. Check the message above.
pause
exit /b 1
