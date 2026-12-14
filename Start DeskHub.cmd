@echo off
setlocal
cd /d "%~dp0"

if not exist "pc\deskhub.py" (
    echo DeskHub files are missing. Keep this launcher in the DeskHub folder.
    pause
    exit /b 1
)

if exist ".venv\Scripts\python.exe" goto environment_ready

echo Creating the DeskHub Python environment...
python -c "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)" >nul 2>&1
if not errorlevel 1 (
    python -m venv ".venv"
    goto environment_created
)
py -3 -c "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)" >nul 2>&1
if not errorlevel 1 (
    py -3 -m venv ".venv"
    goto environment_created
)
echo Python 3.11 or later was not found. Install Python for Windows and try again.
echo Download: https://www.python.org/downloads/
pause
exit /b 1

:environment_created
if not exist ".venv\Scripts\python.exe" (
    echo Could not create the Python environment. See the error above.
    pause
    exit /b 1
)

:environment_ready
".venv\Scripts\python.exe" -c "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)" >nul 2>&1
if errorlevel 1 (
    echo This project's Python environment is unavailable or older than Python 3.11.
    echo Install Python 3.11 or later, then recreate the project's .venv folder.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" -c "import serial, psutil, PIL, tzdata; from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager" >nul 2>&1
if errorlevel 1 (
    echo Installing DeskHub's Python packages. This requires internet access...
    ".venv\Scripts\python.exe" -m pip install -r "requirements.txt"
    if errorlevel 1 (
        echo Package installation failed. Check the error above and your internet connection.
        pause
        exit /b 1
    )
)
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
    echo Created config.json. Check its serial_port matches your ESP32 COM port.
)

if /i "%~1"=="--check" (
    echo DeskHub's Python setup is ready.
    exit /b 0
)
echo Starting DeskHub. Leave this window open and press Ctrl+C to stop.
echo Close Arduino Serial Monitor before starting DeskHub.
".venv\Scripts\python.exe" "pc\deskhub.py"
echo DeskHub has stopped.
pause
