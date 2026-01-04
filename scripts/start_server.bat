@echo off
echo ====================================
echo Trading Buddy - FastAPI Server
echo ====================================
echo.
echo Starting server...
echo.
cd /d "%~dp0"
python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
echo.
echo Server stopped.
pause
