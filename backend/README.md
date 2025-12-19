# Trading Buddy Backend

Backend API for Trading Buddy using FastAPI.

## Project Structure

```
backend/
├── __init__.py
├── main.py                 # Main FastAPI application
├── dummy_analysis.py       # Mock market analysis functions
├── api/
│   ├── __init__.py
│   └── chart_analysis.py  # Chart analysis endpoints (highs/lows detection)
└── README.md
```

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Run the backend:
```bash
python backend/main.py
```

Or using uvicorn directly:
```bash
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

## API Endpoints

### Health Check
- `GET /api/health` - Health check endpoint

### Market Analysis
- `GET /api/analyze?symbol=XAUUSD&style=intraday&concept=SMC` - Full market analysis

### Chart Analysis
- `GET /api/chart/highs-lows?symbol=XAUUSD&timeframe=1h&lookback=100` - Get major highs and lows for drawing horizontal lines

## Usage

The backend serves mock market analysis data. The `chart_analysis.py` module detects swing highs and lows from OHLCV data and returns major support/resistance levels that can be drawn as horizontal lines on the TradingView chart.

## Development

All Python files are organized in the `backend/` directory:
- `main.py` - FastAPI app entry point
- `dummy_analysis.py` - Mock data generation
- `api/chart_analysis.py` - Chart-specific analysis endpoints
























