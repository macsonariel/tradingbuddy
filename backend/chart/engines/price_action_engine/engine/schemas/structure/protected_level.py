"""Protected Level Schema - protected highs/lows data contract

DATA CONTRACT ONLY - NO LOGIC
"""
from dataclasses import dataclass
from typing import Optional


@dataclass
class ProtectedLevel:
    """A protected high or low that defines market structure."""
    id: str
    price: float
    kind: str               # "high" | "low"
    swing_id: str           # Source swing ID
    index: int              # Bar index
    timestamp: int
    timeframe: str
    broken: bool = False
    break_timestamp: Optional[int] = None
