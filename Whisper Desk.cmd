@echo off
setlocal
set PYTHONDONTWRITEBYTECODE=1
set PIP_DISABLE_PIP_VERSION_CHECK=1
cd /d "%~dp0"
set "env=%LOCALAPPDATA%\WhisperDesk\venv"
if not exist "%env%\Scripts\python.exe" (
  py -3.12 -m venv "%env%" || goto fail
)
fc /b requirements.txt "%env%\installed.txt" >nul 2>&1
if errorlevel 1 (
  "%env%\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements.txt || goto fail
  copy /y requirements.txt "%env%\installed.txt" >nul
)
if /i "%~1"=="--shortcut" (
  "%env%\Scripts\python.exe" windows_shell.py
  exit /b
)
start "" "%env%\Scripts\pythonw.exe" desk.py
exit /b
:fail
echo Install 64-bit Python 3.12 with the py launcher and check your connection.
pause
