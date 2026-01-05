"""Validation utilities."""
from typing import List, Any


def validate_candles(candles: List[Any]) -> bool:
    """Validate candle data."""
    if not candles:
        return False
    
    for candle in candles:
        if not hasattr(candle, 'open') or not hasattr(candle, 'high'):
            return False
        if not hasattr(candle, 'low') or not hasattr(candle, 'close'):
            return False
        if candle.high < candle.low:
            return False
        if candle.high < candle.open or candle.high < candle.close:
            return False
        if candle.low > candle.open or candle.low > candle.close:
            return False
    
    return True


def validate_price(price: float) -> bool:
    """Validate a price value."""
    return price > 0 and not (price != price)  # NaN check


def validate_timestamp(timestamp: int) -> bool:
    """Validate a timestamp."""
    return timestamp > 0
