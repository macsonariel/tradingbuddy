"""Candlestick Pattern Schema.

Represents detected candlestick patterns for tactical analysis.
"""
from dataclasses import dataclass
from typing import Optional, List
from enum import Enum


class PatternType(str, Enum):
    """Types of candlestick patterns."""
    # Single candle
    PIN_BAR = "pin_bar"           # Hammer/Shooting star
    DOJI = "doji"                 # Indecision
    MARUBOZU = "marubozu"         # Strong momentum
    
    # Two candle
    ENGULFING = "engulfing"       # Reversal signal
    INSIDE_BAR = "inside_bar"     # Compression
    OUTSIDE_BAR = "outside_bar"   # Volatility expansion
    
    # Three candle
    MORNING_STAR = "morning_star"   # Bullish reversal
    EVENING_STAR = "evening_star"   # Bearish reversal
    THREE_WHITE = "three_white"     # Strong bullish
    THREE_BLACK = "three_black"     # Strong bearish


class PatternSignal(str, Enum):
    """What the pattern suggests."""
    BULLISH = "bullish"
    BEARISH = "bearish"
    NEUTRAL = "neutral"


@dataclass
class CandlestickPattern:
    """Detected candlestick pattern.
    
    Attributes:
        pattern_type: Type of pattern detected
        signal: Bullish, bearish, or neutral
        start_index: First candle index of pattern
        end_index: Last candle index of pattern
        strength: 0.0-1.0 pattern strength
        at_level: Whether pattern is at a key level
        description: Human-readable description
    """
    pattern_type: str
    signal: str
    start_index: int
    end_index: int
    timestamp: int
    price: float              # Pattern completion price
    strength: float = 0.5     # 0.0-1.0
    at_level: bool = False    # At S/R or supply/demand
    near_liquidity: bool = False  # Near liquidity pool
    description: str = ""
    
    @property
    def candle_count(self) -> int:
        return self.end_index - self.start_index + 1
    
    def to_dict(self) -> dict:
        return {
            "pattern_type": self.pattern_type,
            "signal": self.signal,
            "start_index": self.start_index,
            "end_index": self.end_index,
            "timestamp": self.timestamp,
            "price": self.price,
            "strength": round(self.strength, 2),
            "at_level": self.at_level,
            "near_liquidity": self.near_liquidity,
            "candle_count": self.candle_count,
            "description": self.description,
        }
