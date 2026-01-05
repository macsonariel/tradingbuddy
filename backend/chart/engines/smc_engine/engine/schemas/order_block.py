"""Order Block Schema - the foundational SMC concept.

An Order Block is the last bullish/bearish candle before a strong
impulsive move in the opposite direction.
"""
from dataclasses import dataclass, field
from typing import Optional, Literal


@dataclass
class OrderBlock:
    """Order Block data structure.
    
    Attributes:
        id: Unique identifier
        index: Candle index in the data
        timestamp: Unix timestamp of the OB candle
        high: High price of the OB
        low: Low price of the OB
        open_price: Open price of the OB candle
        close_price: Close price of the OB candle
        direction: 'bullish' (demand) or 'bearish' (supply)
        status: 'fresh', 'mitigated', or 'broken'
        strength: Quality score 0-1
        timeframe: Timeframe string
        mitigated_percent: How much of the OB has been filled (0-100)
        touches: Number of times price has returned to this OB
    """
    id: str
    index: int
    timestamp: int
    high: float
    low: float
    open_price: float
    close_price: float
    direction: Literal['bullish', 'bearish']
    status: Literal['fresh', 'mitigated', 'broken'] = 'fresh'
    strength: float = 0.5
    timeframe: str = ''
    mitigated_percent: float = 0.0
    touches: int = 0
    
    @property
    def midpoint(self) -> float:
        """Get the midpoint (50%) of the order block."""
        return (self.high + self.low) / 2
    
    @property
    def body_high(self) -> float:
        """Get the body high (max of open/close)."""
        return max(self.open_price, self.close_price)
    
    @property
    def body_low(self) -> float:
        """Get the body low (min of open/close)."""
        return min(self.open_price, self.close_price)
    
    @property
    def is_fresh(self) -> bool:
        """Check if order block is still fresh (unmitigated)."""
        return self.status == 'fresh'
