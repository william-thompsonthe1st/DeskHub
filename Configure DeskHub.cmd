@echo off
setlocal
cd /d "%~dp0"
if not exist "config.json" (
    if not exist "config.example.json" (
        echo config.example.json is missing from the DeskHub folder.
        pause
        exit /b 1
    )
    copy "config.example.json" "config.json" >nul
    if errorlevel 1 (
        echo Could not create config.json. Check that the project folder is writable.
        pause
        exit /b 1
    )
)
start "" notepad.exe "config.json"
