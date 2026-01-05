"""Liquidity Pool Schema - EQH/EQL/trendline liquidity data contract

DATA CONTRACT ONLY - NO LOGIC
"""
from dataclasses import dataclass
from enum import Enum
from typing import List, Optional


class LiquidityType(Enum):
    """Types of liquidity pools."""
    EQUAL_HIGHS = "equal_highs"
    EQUAL_LOWS = "equal_lows"
    TRENDLINE_ABOVE = "trendline_above"
    TRENDLINE_BELOW = "trendline_below"


@dataclass
class LiquidityPool:
    """A liquidity pool (cluster of stops/orders)."""
    id: str
    type: str               # "equal_highs" | "equal_lows" | "trendline_above" | "trendline_below"
    price: float            # Average price level
    swing_ids: List[str]    # Contributing swing IDs
    touch_count: int        # Number of times level was tested
    strength: float         # 0–1 significance score
    first_timestamp: int
    last_timestamp: int
    timeframe: str
    swept: bool = False
    sweep_timestamp: Optional[int] = None
