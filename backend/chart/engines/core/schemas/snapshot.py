"""Snapshot - Complete market analysis snapshot."""
from dataclasses import dataclass, field
from typing import List, Optional

from .swing import SwingPoint
from .structure import StructureBreak, CharacterChange
from .leg import Leg
from .state import StructuralState
from .liquidity import LiquidityPool, LiquiditySweep, FairValueGap
from .range import PriceRange, ProtectedLevel


@dataclass
class MarketSnapshot:
    """Complete snapshot of market structure analysis.
    
    Contains all detected facts at a point in time.
    This is the output of the analysis pipeline.
    """
    symbol: str
    timeframe: str
    timestamp: int              # Snapshot time
    current_price: float
    
    # Swings
    swings: List[SwingPoint] = field(default_factory=list)
    external_high: Optional[SwingPoint] = None
    external_low: Optional[SwingPoint] = None
    
    # Structure events
    structure_breaks: List[StructureBreak] = field(default_factory=list)
    character_changes: List[CharacterChange] = field(default_factory=list)
    
    # Legs
    legs: List[Leg] = field(default_factory=list)
    
    # Protected levels
    protected_levels: List[ProtectedLevel] = field(default_factory=list)
    
    # Ranges
    ranges: List[PriceRange] = field(default_factory=list)
    
    # Liquidity
    liquidity_pools: List[LiquidityPool] = field(default_factory=list)
    recent_sweeps: List[LiquiditySweep] = field(default_factory=list)
    
    # Imbalances
    fair_value_gaps: List[FairValueGap] = field(default_factory=list)
    
    # Current state
    structural_state: Optional[StructuralState] = None
    bias: str = "neutral"       # "bullish", "bearish", "neutral"
    
    @property
    def has_bullish_bias(self) -> bool:
        return self.bias == "bullish"
    
    @property
    def has_bearish_bias(self) -> bool:
        return self.bias == "bearish"
    
    @property
    def external_swings(self) -> List[SwingPoint]:
        """Get all external swings."""
        return [s for s in self.swings if s.degree == "external"]
    
    @property
    def internal_swings(self) -> List[SwingPoint]:
        """Get all internal swings."""
        return [s for s in self.swings if s.degree == "internal"]
    
    @property
    def active_protected_levels(self) -> List[ProtectedLevel]:
        """Get only unbroken protected levels."""
        return [l for l in self.protected_levels if not l.broken]
    
    @property
    def unfilled_gaps(self) -> List[FairValueGap]:
        """Get unfilled FVGs."""
        return [g for g in self.fair_value_gaps if not g.filled]
