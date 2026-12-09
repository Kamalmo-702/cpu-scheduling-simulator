@echo off
REM Build the single-file Windows executable: dist\CPU-Scheduling-Simulator.exe
REM Requires Python 3.11+ installed (python.org) and on PATH.
setlocal
if not exist .venv (
    python -m venv .venv || goto :error
)
call .venv\Scripts\activate.bat || goto :error
python -m pip install --upgrade pip
python -m pip install -r requirements.txt || goto :error
python -m pytest -q || goto :error
pyinstaller --noconfirm --clean scheduler_sim.spec || goto :error
echo.
echo Done: dist\CPU-Scheduling-Simulator.exe
goto :eof
:error
echo Build failed.
exit /b 1
