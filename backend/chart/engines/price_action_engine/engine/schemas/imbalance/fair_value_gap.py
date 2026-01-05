"""Fair Value Gap Schema - inefficiency/imbalance data contract

DATA CONTRACT ONLY - NO LOGIC
"""
from dataclasses import dataclass
from enum import Enum
from typing import Optional


class FVGDirection(Enum):
    """Direction of FVG."""
    BULLISH = "bullish"     # Gap up (support)
    BEARISH = "bearish"     # Gap down (resistance)


@dataclass
class FairValueGap:
    """A Fair Value Gap (FVG) / imbalance zone."""
    id: str
    direction: str          # "bullish" | "bearish"
    high: float             # Upper boundary
    low: float              # Lower boundary
    midpoint: float         # 50% of gap
    size: float             # Gap size in price
    index: int              # Bar index where gap formed
    timestamp: int
    timeframe: str
    filled: bool = False            # Has gap been filled
    fill_percentage: float = 0.0    # How much has been filled (0–1)
    respects: int = 0               # Times price respected this zone
