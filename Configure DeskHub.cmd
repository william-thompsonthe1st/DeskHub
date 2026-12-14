@echo off
setlocal
cd /d "%~dp0"
call "Start DeskHub.cmd" --check
if errorlevel 1 exit /b 1
start "" ".venv\Scripts\pythonw.exe" "pc\settings.pyw"
