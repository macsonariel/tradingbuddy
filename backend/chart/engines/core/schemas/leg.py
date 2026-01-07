"""Leg - Price movement between swings.

A Leg = Movement from one swing to the next swing.
- Swing Low → Swing High = Bullish leg
- Swing High → Swing Low = Bearish leg

Types:
- ImpulseLeg: Strong directional move (expansion)
- CorrectiveLeg: Counter-directional move (retracement)
"""
from dataclasses import dataclass
from typing import Optional, List
from enum import Enum


class LegType(str, Enum):
    """Classification of leg behavior."""
    IMPULSE = "impulse"         # Expansion, displacement
    CORRECTIVE = "corrective"   # Pullback, retracement


class LegDirection(str, Enum):
    """Direction of price movement."""
    BULLISH = "bullish"
    BEARISH = "bearish"


@dataclass
class Leg:
    """A price leg - movement between two swings.
    
    Legs are the building blocks of trends and ranges.
    Almost all higher-level concepts are built from legs:
    - HH/HL/LL/LH patterns
    - BOS/CHoCH events
    - Trends and ranges
    - Pullbacks and continuations
    
    Scope:
    - "swing": Movement between any consecutive swings (granular)
    - "structural": Movement between external/structural swings only (HTF structure)
    """
    id: str
    start_swing_id: str         # Starting swing point
    end_swing_id: str           # Ending swing point
    start_price: float
    end_price: float
    start_index: int
    end_index: int
    start_timestamp: int
    end_timestamp: int
    direction: str              # "bullish" or "bearish"
    leg_type: str = "impulse"   # "impulse", "corrective", "consolidation", "compression", "post_sweep"
    scope: str = "swing"        # "swing" (any swing) or "external" (external swings only)
    
    # Characteristics
    size: float = 0.0           # Price distance
    candle_count: int = 0       # Number of candles
    momentum: float = 0.0       # Speed of move (size / candles)
    overlap_ratio: float = 0.0  # How much candles overlap
    
    # Enhanced metrics
    retracement_depth: float = 0.0   # 0.0-1.0 of previous leg
    candle_aggression: float = 0.0   # Ratio of body to total range (0-1)
    impulse_correction_ratio: float = 0.0  # Impulse moves vs corrections inside
    
    # Internal structure
    internal_swings: int = 0    # Swing points inside leg
    internal_breaks: int = 0    # Structure breaks inside leg
    
    timeframe: str = ""
    
    def __post_init__(self):
        """Calculate derived properties."""
        self.size = abs(self.end_price - self.start_price)
        self.candle_count = self.end_index - self.start_index
        if self.candle_count > 0:
            self.momentum = self.size / self.candle_count
    
    @property
    def is_bullish(self) -> bool:
        return self.direction == "bullish"
    
    @property
    def is_bearish(self) -> bool:
        return self.direction == "bearish"
    
    @property
    def is_impulse(self) -> bool:
        return self.leg_type == "impulse"
    
    @property
    def is_corrective(self) -> bool:
        return self.leg_type == "corrective"
    
    @property
    def is_swing_leg(self) -> bool:
        """True if this is a swing leg (any consecutive swings)."""
        return self.scope == "swing"
    
    @property
    def is_structural_leg(self) -> bool:
        """True if this is a structural leg (external/structural swings only)."""
        return self.scope == "structural"


# Type aliases for clarity
@dataclass
class ImpulseLeg(Leg):
    """Impulse (expansion) leg.
    
    Characteristics:
    - Large candles
    - Strong closes
    - Little overlap
    - High momentum
    
    Used to:
    - Define trend direction
    - Cause BOS
    - Create imbalance / FVG
    """
    def __post_init__(self):
        super().__post_init__()
        self.leg_type = "impulse"


@dataclass  
class CorrectiveLeg(Leg):
    """Corrective (retracement) leg.
    
    Characteristics:
    - Smaller candles
    - Overlapping price
    - Slower movement
    - Lower momentum
    
    Used to:
    - Form higher lows / lower highs
    - Create entry opportunities
    - Test zones
    """
    def __post_init__(self):
        super().__post_init__()
        self.leg_type = "corrective"
