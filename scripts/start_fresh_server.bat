@echo off
echo Killing all Python processes on port 8000...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8000.*LISTENING"') do taskkill /F /PID %%a 2>nul

echo Waiting 3 seconds...
timeout /t 3 /nobreak >nul

echo Clearing Python cache...
del /s /q backend\__pycache__ 2>nul
rmdir /s /q backend\__pycache__ 2>nul

echo.
echo Starting fresh server...
echo.
c:\Users\moeme\repos\tradingbuddy\venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload

pause
