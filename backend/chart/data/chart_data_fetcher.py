"""
Market Data Fetcher
Fetches real-time OHLCV data from various sources
"""

from typing import List, Dict, Optional
from datetime import datetime
import os
import asyncio

# Try to import httpx, but make it optional
try:
    import httpx
    HTTPX_AVAILABLE = True
except ImportError:
    HTTPX_AVAILABLE = False
    httpx = None

# Try to import requests as alternative
try:
    import requests
    REQUESTS_AVAILABLE = True
except ImportError:
    REQUESTS_AVAILABLE = False
    requests = None

async def fetch_ohlcv_data(
    symbol: str,
    timeframe: str = "1h",
    lookback: int = 100,
    source: Optional[str] = None
) -> List[Dict]:
    """
    Fetch OHLCV data from market data provider (real-time when possible)
    
    Args:
        symbol: Trading symbol (e.g., BTCUSD, BTCUSDT, XAUUSD, EURUSD)
        timeframe: Chart timeframe (1m, 5m, 15m, 1h, 4h, 1d)
        lookback: Number of candles to fetch
        source: Data source ('binance', 'yahoo', 'dummy')
    
    Returns:
        List of OHLCV dictionaries with timestamp, open, high, low, close, volume
    """
    source = source or os.getenv("DATA_SOURCE", "binance")
    
    if source == "binance":
        return await fetch_from_binance(symbol, timeframe, lookback)
    elif source == "yahoo":
        return await fetch_from_yahoo(symbol, timeframe, lookback)
    else:
        raise ValueError(f"Unknown data source: {source}. Supported sources: binance, yahoo")


async def fetch_from_binance(symbol: str, timeframe: str, lookback: int) -> List[Dict]:
    """
    Fetch real-time OHLCV data from Binance API (free, no API key needed)
    Works for crypto pairs: BTCUSDT, ETHUSDT, etc.
    
    Supports pagination for fetching more than 1000 candles.
    """
    try:
        # Convert symbol format (BTCUSD -> BTCUSDT for Binance)
        binance_symbol = symbol.upper()
        if binance_symbol == "BTCUSD":
            binance_symbol = "BTCUSDT"
        elif not binance_symbol.endswith("USDT"):
            # Try to add USDT if it's a crypto symbol
            if len(binance_symbol) <= 6:  # Likely a crypto symbol
                binance_symbol = binance_symbol + "USDT"
        
        # Map timeframe to Binance interval
        timeframe_map = {
            "1m": "1m", "3m": "3m", "5m": "5m", "15m": "15m", "30m": "30m",
            "1h": "1h", "2h": "2h", "4h": "4h", "6h": "6h", "8h": "8h", "12h": "12h",
            "1d": "1d", "1D": "1d",
            "1w": "1w", "1W": "1w",
            "1M": "1M",
            "3M": "1M"  # Binance doesn't have 3M, use 1M and aggregate
        }
        interval = timeframe_map.get(timeframe, "1h")
        
        # Binance max is 1000 per request - paginate if needed
        all_ohlcv_data = []
        remaining = lookback
        end_time = None  # Start from most recent
        
        while remaining > 0:
            batch_size = min(remaining, 1000)
            
            url = f"https://api.binance.com/api/v3/klines"
            params = {
                "symbol": binance_symbol,
                "interval": interval,
                "limit": batch_size
            }
            
            # Add endTime for pagination (fetch backwards in time)
            if end_time is not None:
                params["endTime"] = end_time - 1  # -1 to avoid duplicate
            
            # Use requests if httpx not available
            if REQUESTS_AVAILABLE:
                loop = asyncio.get_event_loop()
                response = await loop.run_in_executor(
                    None,
                    lambda: requests.get(url, params=params, timeout=10.0)
                )
                response.raise_for_status()
                data = response.json()
            elif HTTPX_AVAILABLE:
                async with httpx.AsyncClient() as client:
                    response = await client.get(url, params=params, timeout=10.0)
                    response.raise_for_status()
                    data = response.json()
            else:
                raise ImportError("Neither httpx nor requests available")
            
            if not data:
                break  # No more data available
            
            # Prepend to list (since we're fetching backwards)
            for candle in data:
                all_ohlcv_data.insert(0, {
                    "timestamp": datetime.fromtimestamp(candle[0] / 1000).isoformat(),
                    "open": float(candle[1]),
                    "high": float(candle[2]),
                    "low": float(candle[3]),
                    "close": float(candle[4]),
                    "volume": float(candle[5])
                })
            
            # Update for next iteration
            remaining -= len(data)
            if len(data) < batch_size:
                break  # No more data available
            
            # Set end_time to the earliest candle's timestamp for next batch
            end_time = data[0][0]  # Open time of earliest candle in this batch
        
        # Sort by timestamp and return requested amount
        all_ohlcv_data.sort(key=lambda x: x["timestamp"])
        return all_ohlcv_data[-lookback:] if len(all_ohlcv_data) > lookback else all_ohlcv_data
        
    except Exception as e:
        print(f"Error fetching from Binance: {e}")
        raise RuntimeError(f"Failed to fetch data from Binance for {symbol}: {e}")


async def fetch_from_yahoo(symbol: str, timeframe: str, lookback: int) -> List[Dict]:
    """
    Fetch real-time OHLCV data from Yahoo Finance (free, no API key needed)
    Works for stocks, forex, and crypto
    """
    try:
        import yfinance as yf
        
        # Convert symbol format for Yahoo Finance
        yahoo_symbol = symbol.upper()
        if yahoo_symbol == "BTCUSD":
            yahoo_symbol = "BTC-USD"  # Yahoo Finance format
        
        # Map timeframe to yfinance period
        period_map = {
            "1m": "1d", "5m": "5d", "15m": "15d",
            "1h": "60d", "4h": "250d", "1d": "1y",
            "1w": "5y", "1M": "10y", "3M": "10y"
        }
        period = period_map.get(timeframe, "60d")
        
        # Map timeframe to yfinance interval
        interval_map = {
            "1m": "1m", "5m": "5m", "15m": "15m",
            "1h": "1h", "4h": "1h", "1d": "1d",  # yfinance doesn't support 4h directly
            "1w": "1wk", "1M": "1mo", "3M": "3mo"
        }
        yf_interval = interval_map.get(timeframe, "1h")
        
        ticker = yf.Ticker(yahoo_symbol)
        hist = ticker.history(period=period, interval=yf_interval)
        
        if hist.empty:
            raise ValueError(f"No data available for {yahoo_symbol}")
        
        # Convert to our format
        ohlcv_data = []
        for idx, row in hist.tail(lookback).iterrows():
            ohlcv_data.append({
                "timestamp": idx.isoformat(),
                "open": float(row["Open"]),
                "high": float(row["High"]),
                "low": float(row["Low"]),
                "close": float(row["Close"]),
                "volume": float(row["Volume"])
            })
        
        return ohlcv_data
        
    except Exception as e:
        print(f"Error fetching from Yahoo Finance: {e}")
        raise RuntimeError(f"Failed to fetch data from Yahoo Finance for {symbol}: {e}")



