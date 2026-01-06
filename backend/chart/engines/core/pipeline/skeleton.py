"""Structure Skeleton - Layer 1 of analysis pipeline.

The skeleton is the global structural frame. Nothing else matters until this exists.
It defines:
- External highs and lows
- Structural bias
- Premium/discount zones
- Equilibrium
"""
from dataclasses import dataclass
from typing import List, Optional, Tuple

from backend.chart.engines.core.schemas import SwingPoint, Leg


@dataclass
class StructureSkeleton:
    """The structural frame of the market.
    
    This is the anchor for all analysis. External structure defines
    what is important and what can be ignored.
    """
    # External structural points
    external_high: Optional[SwingPoint] = None
    external_low: Optional[SwingPoint] = None
    
    # Derived values
    structural_bias: str = "neutral"  # bullish | bearish | neutral
    structural_range: Tuple[float, float] = (0.0, 0.0)  # (low, high)
    equilibrium: float = 0.0
    
    # Premium/Discount zones (top/bottom 25%)
    premium_zone: Tuple[float, float] = (0.0, 0.0)  # (low, high) - top 25%
    discount_zone: Tuple[float, float] = (0.0, 0.0)  # (low, high) - bottom 25%
    
    # Swing sequence for bias determination
    last_external_highs: List[float] = None  # Last 2-3 external highs
    last_external_lows: List[float] = None   # Last 2-3 external lows
    
    def __post_init__(self):
        if self.last_external_highs is None:
            self.last_external_highs = []
        if self.last_external_lows is None:
            self.last_external_lows = []
    
    @property
    def range_size(self) -> float:
        """Size of the structural range."""
        return self.structural_range[1] - self.structural_range[0]
    
    def price_position(self, price: float) -> str:
        """Determine if price is in premium, discount, or equilibrium zone."""
        if not self.range_size:
            return "unknown"
        
        if self.premium_zone[0] <= price <= self.premium_zone[1]:
            return "premium"
        elif self.discount_zone[0] <= price <= self.discount_zone[1]:
            return "discount"
        else:
            return "equilibrium"
    
    def distance_to_high_pct(self, price: float) -> float:
        """Percentage distance from price to external high."""
        if not self.external_high or not price:
            return 0.0
        return abs(self.external_high.price - price) / price * 100
    
    def distance_to_low_pct(self, price: float) -> float:
        """Percentage distance from price to external low."""
        if not self.external_low or not price:
            return 0.0
        return abs(price - self.external_low.price) / price * 100
    
    def to_dict(self) -> dict:
        return {
            "external_high": self.external_high.price if self.external_high else None,
            "external_low": self.external_low.price if self.external_low else None,
            "structural_bias": self.structural_bias,
            "structural_range": list(self.structural_range),
            "equilibrium": self.equilibrium,
            "premium_zone": list(self.premium_zone),
            "discount_zone": list(self.discount_zone),
            "range_size": self.range_size,
        }


def build_skeleton(swings: List[SwingPoint], legs: List[Leg] = None) -> StructureSkeleton:
    """Build the structure skeleton from swings.
    
    This is the first step of analysis. The skeleton defines:
    - What the external structure is
    - What the current bias is
    - Where premium/discount zones are
    
    Args:
        swings: All detected swing points
        legs: Optional legs for additional context
        
    Returns:
        StructureSkeleton with all derived values
    """
    if not swings:
        return StructureSkeleton()
    
    # Extract external swings (structure-defining)
    external = [s for s in swings if s.degree == "external"]
    
    if not external:
        # Fall back to most extreme swings
        all_highs = [s for s in swings if s.kind == "high"]
        all_lows = [s for s in swings if s.kind == "low"]
        
        external_high = max(all_highs, key=lambda s: s.price) if all_highs else None
        external_low = min(all_lows, key=lambda s: s.price) if all_lows else None
    else:
        # Get most recent external high and low
        ext_highs = sorted([s for s in external if s.kind == "high"], key=lambda s: s.index)
        ext_lows = sorted([s for s in external if s.kind == "low"], key=lambda s: s.index)
        
        external_high = ext_highs[-1] if ext_highs else None
        external_low = ext_lows[-1] if ext_lows else None
    
    # Determine structural range
    if external_high and external_low:
        range_low = external_low.price
        range_high = external_high.price
        structural_range = (range_low, range_high)
        range_size = range_high - range_low
        
        # Calculate zones
        equilibrium = (range_high + range_low) / 2
        
        # Premium = top 25% (75% to 100%)
        premium_zone = (range_low + range_size * 0.75, range_high)
        
        # Discount = bottom 25% (0% to 25%)
        discount_zone = (range_low, range_low + range_size * 0.25)
    else:
        structural_range = (0.0, 0.0)
        equilibrium = 0.0
        premium_zone = (0.0, 0.0)
        discount_zone = (0.0, 0.0)
    
    # Determine bias from swing sequence
    # Need at least 2 highs and 2 lows to determine HH/HL or LH/LL
    ext_highs = sorted([s for s in external if s.kind == "high"], key=lambda s: s.index) if external else []
    ext_lows = sorted([s for s in external if s.kind == "low"], key=lambda s: s.index) if external else []
    
    last_highs = [s.price for s in ext_highs[-3:]] if ext_highs else []
    last_lows = [s.price for s in ext_lows[-3:]] if ext_lows else []
    
    structural_bias = _determine_bias_from_swings(last_highs, last_lows)
    
    return StructureSkeleton(
        external_high=external_high,
        external_low=external_low,
        structural_bias=structural_bias,
        structural_range=structural_range,
        equilibrium=equilibrium,
        premium_zone=premium_zone,
        discount_zone=discount_zone,
        last_external_highs=last_highs,
        last_external_lows=last_lows,
    )


def _determine_bias_from_swings(highs: List[float], lows: List[float]) -> str:
    """Determine bias from swing sequence.
    
    HH + HL = bullish
    LH + LL = bearish
    Mixed = neutral
    """
    if len(highs) < 2 or len(lows) < 2:
        return "neutral"
    
    # Check recent swing structure
    higher_high = highs[-1] > highs[-2]
    higher_low = lows[-1] > lows[-2]
    lower_high = highs[-1] < highs[-2]
    lower_low = lows[-1] < lows[-2]
    
    if higher_high and higher_low:
        return "bullish"
    elif lower_high and lower_low:
        return "bearish"
    else:
        return "neutral"
