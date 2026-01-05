"""Market Snapshot Schema - aggregated PA state data contract

DATA CONTRACT ONLY - NO LOGIC
"""
from dataclasses import dataclass, field
from typing import List, Optional

from ..structure import SwingPoint, StructureBreak, ProtectedLevel
from ..range import PriceRange
from ..liquidity import LiquidityPool, LiquiditySweep
from ..imbalance import FairValueGap


@dataclass
class MarketSnapshot:
    """Complete aggregated price action state at a point in time."""
    # Metadata
    symbol: str
    timeframe: str
    timestamp: int
    current_price: float
    
    # Structure
    swings: List[SwingPoint] = field(default_factory=list)
    structure_breaks: List[StructureBreak] = field(default_factory=list)
    protected_levels: List[ProtectedLevel] = field(default_factory=list)
    
    # Ranges
    ranges: List[PriceRange] = field(default_factory=list)
    active_range: Optional[PriceRange] = None
    
    # Liquidity
    liquidity_pools: List[LiquidityPool] = field(default_factory=list)
    recent_sweeps: List[LiquiditySweep] = field(default_factory=list)
    
    # Imbalances
    fair_value_gaps: List[FairValueGap] = field(default_factory=list)
    
    # Derived state (NO BIAS - just facts)
    in_range: bool = False
    value_zone: str = "equilibrium"  # "premium" | "discount" | "equilibrium"
    volatility_state: str = "normal"  # "expanding" | "contracting" | "normal"


@dataclass 
class MultiTimeframeSnapshot:
    """Combined HTF + LTF snapshots."""
    htf: MarketSnapshot
    ltf: MarketSnapshot
    alignment: str = "neutral"  # "aligned" | "divergent" | "neutral"
