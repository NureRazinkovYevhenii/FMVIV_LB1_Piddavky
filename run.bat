@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    python -m venv .venv || goto error
)
".venv\Scripts\python.exe" -c "import contracts, tkinter, PIL.ImageTk" >nul 2>nul
if errorlevel 1 (
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto error
)
".venv\Scripts\python.exe" main.py
if errorlevel 1 goto error
exit /b 0
:error
echo Run with Python 3.13 and Tk support. See README.md.
pause
exit /b 1
