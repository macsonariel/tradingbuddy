# Start Backend Server Script
# This script starts the FastAPI backend server

Write-Host "Starting Trading Buddy Backend Server..." -ForegroundColor Green

# Check if virtual environment exists
if (Test-Path "venv\Scripts\Activate.ps1") {
    Write-Host "Activating virtual environment..." -ForegroundColor Yellow
    & "venv\Scripts\Activate.ps1"
} else {
    Write-Host "Warning: Virtual environment not found. Make sure dependencies are installed." -ForegroundColor Yellow
}

# Start the server
Write-Host "Starting server on http://localhost:8001..." -ForegroundColor Cyan
Write-Host "Press Ctrl+C to stop the server" -ForegroundColor Yellow
Write-Host ""

uvicorn backend.main:app --reload --host 0.0.0.0 --port 8001




