"""Breaker Block Schema - failed order blocks that become resistance/support.

A Breaker Block is an Order Block that was broken through, indicating
the original institutional intent failed and price broke structure.
"""
from dataclasses import dataclass
from typing import Literal

from backend.chart.engines.smc_engine.engine.schemas.order_block import OrderBlock


@dataclass
class BreakerBlock:
    """Breaker Block data structure.
    
    A breaker is an order block that failed - price broke through it,
    and it now acts as a zone that may provide support/resistance
    when price returns.
    
    Attributes:
        id: Unique identifier  
        original_ob: The original order block that was broken
        broken_timestamp: When the OB was broken
        broken_price: Price at which it was broken
        broken_index: Candle index when broken
        direction: 'bullish' (broken supply) or 'bearish' (broken demand)
        retested: Whether price has returned to test the breaker
        retest_timestamp: When the retest occurred
    """
    id: str
    original_ob: OrderBlock
    broken_timestamp: int
    broken_price: float
    broken_index: int
    direction: Literal['bullish', 'bearish']
    retested: bool = False
    retest_timestamp: int = 0
    
    @property
    def high(self) -> float:
        """Get breaker high from original OB."""
        return self.original_ob.high
    
    @property
    def low(self) -> float:
        """Get breaker low from original OB."""
        return self.original_ob.low
    
    @property
    def timestamp(self) -> int:
        """Get original OB timestamp."""
        return self.original_ob.timestamp
    
    @property
    def timeframe(self) -> str:
        """Get timeframe from original OB."""
        return self.original_ob.timeframe
