@echo off
setlocal

echo.
echo ================================================
echo   GrapheneOS Pixel Phone Selector
echo ================================================
echo.

:: Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed.
    echo Download it from https://www.python.org/downloads/
    echo Make sure to check "Add Python to PATH" during install.
    echo.
    pause
    exit /b 1
)

set SCRIPT_DIR=%~dp0
set VENV=%SCRIPT_DIR%.venv

:: Create venv if needed
if not exist "%VENV%\Scripts\activate.bat" (
    echo Setting up for the first time - this only happens once...
    python -m venv "%VENV%"
)

:: Install dependencies
"%VENV%\Scripts\pip" install --upgrade pip --quiet
"%VENV%\Scripts\pip" install flask requests beautifulsoup4 --quiet

echo Starting the app...
echo.
echo   Open this in your browser --^> http://localhost:5000
echo.
echo   Press Ctrl+C to stop the app when you're done.
echo.

:: Open browser after short delay
start "" timeout /t 2 >nul && start "" "http://localhost:5000"

cd /d "%SCRIPT_DIR%"
"%VENV%\Scripts\python" app.py

pause
