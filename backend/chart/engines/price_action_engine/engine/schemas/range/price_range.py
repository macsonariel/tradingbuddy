"""Price Range Schema - consolidation range data contract

DATA CONTRACT ONLY - NO LOGIC
"""
from dataclasses import dataclass
from typing import Optional


@dataclass
class PriceRange:
    """A consolidation/range zone."""
    id: str
    high: float
    low: float
    equilibrium: float      # Midpoint (50%)
    premium_zone: float     # Upper boundary (typically 75%)
    discount_zone: float    # Lower boundary (typically 25%)
    start_index: int
    end_index: int
    start_timestamp: int
    end_timestamp: int
    compression: float      # 0–1 volatility contraction score
    active: bool            # Is price currently inside
    timeframe: str
    broken_up: bool = False
    broken_down: bool = False
