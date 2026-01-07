"""Binance Adapter - Convert Binance API data to Candle objects.

Bridges the existing chart_data_fetcher with the price action engine.
"""
from typing import List, Dict
from datetime import datetime

from backend.chart.engines.price_action_engine.engine.schemas import Candle


def convert_binance_data(ohlcv_data: List[Dict]) -> List[Candle]:
    """Convert Binance OHLCV dictionaries to Candle objects.
    
    Args:
        ohlcv_data: List of dicts from chart_data_fetcher with keys:
            - timestamp: ISO string or Unix timestamp
            - open, high, low, close, volume: floats
            
    Returns:
        List of Candle objects ready for analysis
    """
    candles: List[Candle] = []
    
    for i, item in enumerate(ohlcv_data):
        # Parse timestamp
        timestamp = item.get("timestamp") or item.get("time")
        
        if isinstance(timestamp, str):
            # ISO format string -> Unix timestamp in milliseconds
            try:
                dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                ts_ms = int(dt.timestamp() * 1000)
            except ValueError:
                # Fallback: try parsing without timezone
                dt = datetime.fromisoformat(timestamp.split('+')[0])
                ts_ms = int(dt.timestamp() * 1000)
        elif isinstance(timestamp, (int, float)):
            # Already numeric - ensure milliseconds
            ts_ms = int(timestamp) if timestamp > 1e12 else int(timestamp * 1000)
        else:
            ts_ms = 0
        
        candles.append(Candle(
            timestamp=ts_ms,
            open=float(item.get("open", 0)),
            high=float(item.get("high", 0)),
            low=float(item.get("low", 0)),
            close=float(item.get("close", 0)),
            volume=float(item.get("volume", 0)),
            index=i
        ))
    
    return candles


async def fetch_and_convert(
    symbol: str,
    timeframe: str,
    lookback: int = None
) -> List[Candle]:
    """Fetch from Binance and convert to Candle objects.
    
    Args:
        symbol: Trading symbol (e.g., "BTCUSDT")
        timeframe: Timeframe string (e.g., "1h", "4h")
        lookback: Number of candles to fetch (None = use recommended for timeframe)
        
    Returns:
        List of Candle objects
    """
    from backend.chart.data.chart_data_fetcher import fetch_ohlcv_data
    from backend.chart.config.timeframe_config import get_recommended_candle_count
    
    # Use recommended candle count if not specified
    if lookback is None:
        lookback = get_recommended_candle_count(timeframe)
    
    ohlcv_data = await fetch_ohlcv_data(
        symbol=symbol,
        timeframe=timeframe,
        lookback=lookback,
        source="binance"
    )
    
    return convert_binance_data(ohlcv_data)

