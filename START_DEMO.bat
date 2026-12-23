@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" scripts\start_demo.py %*
) else (
  python scripts\start_demo.py %*
)
exit /b %errorlevel%
