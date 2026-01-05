"""Mitigation Block Schema - partially filled order blocks.

A Mitigation Block is an Order Block that price has partially
returned to and "mitigated" some of the orders, but not fully broken.
"""
from dataclasses import dataclass
from typing import Literal

from backend.chart.engines.smc_engine.engine.schemas.order_block import OrderBlock


@dataclass
class MitigationBlock:
    """Mitigation Block data structure.
    
    Tracks how much of an order block has been filled/mitigated
    by returning price action.
    
    Attributes:
        id: Unique identifier
        original_ob: The order block being mitigated
        mitigation_percent: How much has been filled (0-100)
        mitigation_price: Deepest price reached into the OB
        mitigation_timestamp: When mitigation occurred
        remaining_high: Upper bound of remaining unfilled zone
        remaining_low: Lower bound of remaining unfilled zone
    """
    id: str
    original_ob: OrderBlock
    mitigation_percent: float
    mitigation_price: float
    mitigation_timestamp: int
    remaining_high: float
    remaining_low: float
    
    @property
    def direction(self) -> Literal['bullish', 'bearish']:
        """Get direction from original OB."""
        return self.original_ob.direction
    
    @property
    def is_significant(self) -> bool:
        """Check if remaining zone is significant (>25% left)."""
        return self.mitigation_percent < 75
    
    @property
    def timestamp(self) -> int:
        """Get original OB timestamp."""
        return self.original_ob.timestamp
    
    @property
    def timeframe(self) -> str:
        """Get timeframe from original OB."""
        return self.original_ob.timeframe
