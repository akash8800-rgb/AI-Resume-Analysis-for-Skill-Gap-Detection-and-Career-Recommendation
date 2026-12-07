@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Creating Python virtual environment...
    py -3.12 -m venv .venv
)
if not exist ".venv\Scripts\python.exe" (
    echo Could not create .venv. Check that Python 3.12 is installed.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" -m streamlit run app.py
pause
