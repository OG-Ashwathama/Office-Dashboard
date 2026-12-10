@echo off
setlocal EnableExtensions

set "APP_DIR=%LOCALAPPDATA%\Programs\Office Dashboard"
set "OFFICE_DASHBOARD_PACKAGE=%~dp0Office Dashboard.zip"

where py >nul 2>nul
if errorlevel 1 goto missing_python
py -3 -c "import sys; sys.exit(0 if sys.version_info >= (3, 12) else 1)"
if errorlevel 1 goto old_python

if not exist "%APP_DIR%" mkdir "%APP_DIR%"
if errorlevel 1 goto install_failed

set "OFFICE_DASHBOARD_INSTALL=%APP_DIR%"
powershell -NoProfile -ExecutionPolicy Bypass -Command "Expand-Archive -LiteralPath $env:OFFICE_DASHBOARD_PACKAGE -DestinationPath $env:OFFICE_DASHBOARD_INSTALL -Force"
if errorlevel 1 goto install_failed

pushd "%APP_DIR%"
if not exist ".venv\Scripts\python.exe" py -3 -m venv .venv
if errorlevel 1 goto install_failed_in_app

call ".venv\Scripts\activate.bat"
python -m pip install --upgrade pip
if errorlevel 1 goto install_failed_in_app
python -m pip install -r requirements.txt
if errorlevel 1 goto install_failed_in_app
python manage.py migrate
if errorlevel 1 goto install_failed_in_app

python manage.py shell -c "from accounts.models import User; raise SystemExit(0 if User.objects.filter(username='Ashwathama', is_superuser=True, is_active=True).exists() else 1)" >nul 2>nul
if errorlevel 1 (
    echo.
    echo Create the superior account now. Set a private password when prompted.
    python manage.py createsuperuser --username Ashwathama
    if errorlevel 1 goto install_failed_in_app
)

python manage.py shell -c "from accounts.models import User; user=User.objects.get(username='Ashwathama', is_superuser=True, is_active=True); user.role=User.Role.SUPER_ADMIN; user.save(update_fields=['role'])"
if errorlevel 1 goto install_failed_in_app

set "OFFICE_DASHBOARD_DIR=%APP_DIR%"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$shell=New-Object -ComObject WScript.Shell; $shortcut=$shell.CreateShortcut((Join-Path ([Environment]::GetFolderPath('Desktop')) 'Office Dashboard.lnk')); $shortcut.TargetPath=Join-Path $env:OFFICE_DASHBOARD_DIR 'run_windows.bat'; $shortcut.WorkingDirectory=$env:OFFICE_DASHBOARD_DIR; $icon=Join-Path $env:OFFICE_DASHBOARD_DIR 'static\images\office_dashboard.ico'; if(Test-Path $icon){$shortcut.IconLocation=$icon}; $shortcut.Save()"
if errorlevel 1 echo The Desktop shortcut could not be created; you can run run_windows.bat from the install folder.

popd
echo.
echo Office Dashboard is installed in:
echo %APP_DIR%
choice /C YN /M "Launch Office Dashboard now"
if errorlevel 2 goto complete
start "" "%APP_DIR%\run_windows.bat"
goto complete

:missing_python
echo Python 3.12 or later is required. Install Python from https://www.python.org/downloads/ and try again.
goto failed

:old_python
echo Office Dashboard requires Python 3.12 or later.
goto failed

:install_failed
echo Installation failed. Check your internet connection and try again.
goto failed

:install_failed_in_app
popd
echo Installation failed. Check the message above, then run the installer again.
goto failed

:failed
pause
exit /b 1

:complete
exit /b 0
