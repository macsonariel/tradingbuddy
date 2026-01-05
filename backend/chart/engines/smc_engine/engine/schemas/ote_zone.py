"""OTE Zone Schema - Optimal Trade Entry zone.

The OTE (Optimal Trade Entry) is the 61.8% to 78.6% Fibonacci
retracement zone, considered the ideal entry point in SMC.
"""
from dataclasses import dataclass
from typing import Literal


@dataclass
class OTEZone:
    """OTE (Optimal Trade Entry) Zone data structure.
    
    The sweet spot for entries based on Fibonacci retracement.
    
    Attributes:
        id: Unique identifier
        swing_high_index: Index of the swing high
        swing_low_index: Index of the swing low
        swing_high_price: Price of swing high
        swing_low_price: Price of swing low
        high: Upper bound of OTE (61.8% level)
        low: Lower bound of OTE (78.6% level)
        direction: 'bullish' (retracement into demand) or 'bearish' (retracement into supply)
        active: Whether price is currently in or near the OTE
        timestamp: Timestamp of the most recent swing
        timeframe: Timeframe string
    """
    id: str
    swing_high_index: int
    swing_low_index: int
    swing_high_price: float
    swing_low_price: float
    high: float  # 61.8% level
    low: float   # 78.6% level
    direction: Literal['bullish', 'bearish']
    active: bool = True
    timestamp: int = 0
    timeframe: str = ''
    
    # Standard Fibonacci levels
    FIB_618 = 0.618
    FIB_786 = 0.786
    FIB_705 = 0.705  # Midpoint of OTE
    
    @property
    def midpoint(self) -> float:
        """Get the 70.5% level (middle of OTE)."""
        return (self.high + self.low) / 2
    
    @property
    def range_size(self) -> float:
        """Get the size of the OTE zone."""
        return abs(self.high - self.low)
    
    @classmethod
    def calculate_ote(cls, high: float, low: float, direction: str) -> tuple:
        """Calculate OTE zone from swing high/low.
        
        Returns (ote_high, ote_low)
        """
        range_size = high - low
        
        if direction == 'bullish':
            # Bullish: OTE is in the lower portion (discount)
            ote_high = low + (range_size * (1 - cls.FIB_618))
            ote_low = low + (range_size * (1 - cls.FIB_786))
        else:
            # Bearish: OTE is in the upper portion (premium)
            ote_high = high - (range_size * (1 - cls.FIB_786))
            ote_low = high - (range_size * (1 - cls.FIB_618))
        
        return (max(ote_high, ote_low), min(ote_high, ote_low))
