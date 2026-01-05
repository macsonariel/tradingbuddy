"""Candle Schema - OHLCV data contract

DATA CONTRACT ONLY - NO LOGIC
"""
from dataclasses import dataclass
from typing import Optional


@dataclass
class Candle:
    """Single OHLCV candle."""
    timestamp: int          # Unix timestamp in milliseconds
    open: float
    high: float
    low: float
    close: float
    volume: float
    index: Optional[int] = None  # Position in series

    @property
    def spread(self) -> float:
        return self.high - self.low

    @property
    def body(self) -> float:
        return abs(self.close - self.open)

    @property
    def is_bullish(self) -> bool:
        return self.close > self.open

    @property
    def is_bearish(self) -> bool:
        return self.close < self.open
