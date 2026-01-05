"""Utils - Shared Helpers (Strictly Limited).

Allowed:
- Time comparisons
- Distance calculations
- Event sorting
- Data normalization

Disallowed:
- Business logic
- Interpretation rules
- State transitions
"""
from typing import List, Any, Optional
from datetime import datetime, timezone


def normalize_timestamp(ts: Any) -> int:
    """Convert any timestamp format to milliseconds.
    
    Args:
        ts: Timestamp (int, float, str, datetime)
        
    Returns:
        Unix timestamp in milliseconds
    """
    if isinstance(ts, datetime):
        return int(ts.timestamp() * 1000)
    
    if isinstance(ts, str):
        try:
            dt = datetime.fromisoformat(ts.replace('Z', '+00:00'))
            return int(dt.timestamp() * 1000)
        except ValueError:
            return 0
    
    if isinstance(ts, (int, float)):
        # Assume seconds if < 1e12, else milliseconds
        if ts < 1e12:
            return int(ts * 1000)
        return int(ts)
    
    return 0


def timestamp_to_datetime(ts: int) -> datetime:
    """Convert millisecond timestamp to datetime.
    
    Args:
        ts: Unix timestamp in milliseconds
        
    Returns:
        datetime object (UTC)
    """
    return datetime.fromtimestamp(ts / 1000, tz=timezone.utc)


def format_timestamp(ts: int, fmt: str = '%Y-%m-%d %H:%M:%S') -> str:
    """Format timestamp as string.
    
    Args:
        ts: Unix timestamp in milliseconds
        fmt: strftime format string
        
    Returns:
        Formatted string
    """
    return timestamp_to_datetime(ts).strftime(fmt)


def time_diff_ms(ts1: int, ts2: int) -> int:
    """Calculate time difference in milliseconds.
    
    Args:
        ts1: First timestamp (ms)
        ts2: Second timestamp (ms)
        
    Returns:
        Absolute difference in milliseconds
    """
    return abs(ts2 - ts1)


def time_diff_candles(ts1: int, ts2: int, timeframe: str) -> int:
    """Calculate time difference in candle counts.
    
    Args:
        ts1: First timestamp (ms)
        ts2: Second timestamp (ms)
        timeframe: Timeframe string
        
    Returns:
        Number of candles between timestamps
    """
    tf_ms = timeframe_to_ms(timeframe)
    if tf_ms == 0:
        return 0
    return abs(ts2 - ts1) // tf_ms


def timeframe_to_ms(timeframe: str) -> int:
    """Convert timeframe string to milliseconds.
    
    Args:
        timeframe: Timeframe string (1m, 5m, 1h, 4h, 1d)
        
    Returns:
        Milliseconds per candle
    """
    tf_map = {
        '1m': 60 * 1000,
        '3m': 3 * 60 * 1000,
        '5m': 5 * 60 * 1000,
        '15m': 15 * 60 * 1000,
        '30m': 30 * 60 * 1000,
        '1h': 60 * 60 * 1000,
        '2h': 2 * 60 * 60 * 1000,
        '4h': 4 * 60 * 60 * 1000,
        '6h': 6 * 60 * 60 * 1000,
        '8h': 8 * 60 * 60 * 1000,
        '12h': 12 * 60 * 60 * 1000,
        '1d': 24 * 60 * 60 * 1000,
        '3d': 3 * 24 * 60 * 60 * 1000,
        '1w': 7 * 24 * 60 * 60 * 1000,
        '1M': 30 * 24 * 60 * 60 * 1000,
    }
    return tf_map.get(timeframe, 60 * 60 * 1000)


def price_distance_pct(price1: float, price2: float) -> float:
    """Calculate percentage distance between two prices.
    
    Args:
        price1: First price
        price2: Second price
        
    Returns:
        Percentage distance (absolute)
    """
    if price1 == 0:
        return 0.0
    return abs(price2 - price1) / price1 * 100


def price_distance_atr(price1: float, price2: float, atr: float) -> float:
    """Calculate distance as multiple of ATR.
    
    Args:
        price1: First price
        price2: Second price
        atr: Average True Range
        
    Returns:
        Distance in ATR units
    """
    if atr == 0:
        return 0.0
    return abs(price2 - price1) / atr


def sort_by_timestamp(items: List[Any], key: str = 'timestamp') -> List[Any]:
    """Sort items by timestamp.
    
    Args:
        items: List of items with timestamp attribute/key
        key: Attribute or key name for timestamp
        
    Returns:
        Sorted list
    """
    def get_ts(item):
        if hasattr(item, key):
            return getattr(item, key)
        if isinstance(item, dict):
            return item.get(key, 0)
        return 0
    
    return sorted(items, key=get_ts)


def sort_by_price(items: List[Any], key: str = 'price', descending: bool = False) -> List[Any]:
    """Sort items by price.
    
    Args:
        items: List of items with price attribute/key
        key: Attribute or key name for price
        descending: Sort high to low if True
        
    Returns:
        Sorted list
    """
    def get_price(item):
        if hasattr(item, key):
            return getattr(item, key)
        if isinstance(item, dict):
            return item.get(key, 0)
        return 0
    
    return sorted(items, key=get_price, reverse=descending)


def clamp(value: float, min_val: float, max_val: float) -> float:
    """Clamp value to range.
    
    Args:
        value: Value to clamp
        min_val: Minimum value
        max_val: Maximum value
        
    Returns:
        Clamped value
    """
    return max(min_val, min(max_val, value))


def is_within_range(value: float, center: float, tolerance: float) -> bool:
    """Check if value is within tolerance of center.
    
    Args:
        value: Value to check
        center: Center point
        tolerance: Allowed deviation (same units)
        
    Returns:
        True if within range
    """
    return abs(value - center) <= tolerance
