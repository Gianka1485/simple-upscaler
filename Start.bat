@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  where py >nul 2>&1
  if errorlevel 1 (
    python -m venv .venv
  ) else (
    py -3 -m venv .venv
  )
)
if not exist ".venv\Scripts\python.exe" goto fail
if not exist ".venv\ready" (
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto fail
  echo OK>".venv\ready"
)
".venv\Scripts\python.exe" simple_upscaler.py || goto fail
exit /b
:fail
echo Check your Python installation and internet connection.
pause
