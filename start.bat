@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  python -m venv .venv || goto fail
)
".venv\Scripts\python.exe" -c "import fastapi, uvicorn, qrcode" 2>nul
if errorlevel 1 (
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto fail
)
".venv\Scripts\python.exe" -m airbridge
if errorlevel 1 goto fail
exit /b 0
:fail
echo AirBridge could not start. Check the error above.
pause
exit /b 1
