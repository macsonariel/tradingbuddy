"""Inducement Schema - minor liquidity used to trap traders.

Inducement is a minor swing high/low that creates a small liquidity
pool used by smart money to trigger stop losses before the real move.
"""
from dataclasses import dataclass
from typing import Literal


@dataclass
class Inducement:
    """Inducement data structure.
    
    Minor liquidity trap before a reversal or continuation.
    
    Attributes:
        id: Unique identifier
        index: Candle index
        timestamp: Unix timestamp
        price: Price level of the inducement
        direction: 'above' (buy-side) or 'below' (sell-side) 
        swept: Whether inducement has been taken
        swept_timestamp: When it was swept
        strength: Quality score 0-1 based on visibility
        timeframe: Timeframe string
    """
    id: str
    index: int
    timestamp: int
    price: float
    direction: Literal['above', 'below']
    swept: bool = False
    swept_timestamp: int = 0
    strength: float = 0.5
    timeframe: str = ''
    
    @property
    def is_buy_side(self) -> bool:
        """Check if this is buy-side inducement (above price)."""
        return self.direction == 'above'
    
    @property
    def is_sell_side(self) -> bool:
        """Check if this is sell-side inducement (below price)."""
        return self.direction == 'below'
