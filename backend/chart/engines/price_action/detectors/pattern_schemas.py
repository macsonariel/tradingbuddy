"""
Chart Pattern Schemas

Shared dataclasses and enums for chart pattern detection.
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
from enum import Enum


class PatternType(Enum):
    # Reversal patterns
    DOUBLE_TOP = "double_top"
    DOUBLE_BOTTOM = "double_bottom"
    TRIPLE_TOP = "triple_top"
    TRIPLE_BOTTOM = "triple_bottom"
    HEAD_SHOULDERS = "head_shoulders"
    INVERSE_HEAD_SHOULDERS = "inverse_head_shoulders"
    
    # Continuation patterns
    ASCENDING_TRIANGLE = "ascending_triangle"
    DESCENDING_TRIANGLE = "descending_triangle"
    SYMMETRICAL_TRIANGLE = "symmetrical_triangle"
    BULL_FLAG = "bull_flag"
    BEAR_FLAG = "bear_flag"
    BULL_PENNANT = "bull_pennant"
    BEAR_PENNANT = "bear_pennant"
    RECTANGLE = "rectangle"
    RISING_WEDGE = "rising_wedge"
    FALLING_WEDGE = "falling_wedge"


class PatternStatus(Enum):
    FORMING = "forming"       # Incomplete - only show for current market
    COMPLETE = "complete"     # Pattern confirmed, awaiting breakout
    TRIGGERED = "triggered"   # Breakout occurred
    FAILED = "failed"         # Pattern invalidated


@dataclass
class PatternPoint:
    """A key point in the pattern (swing high/low)"""
    index: int
    timestamp: int
    price: float
    point_type: str  # "peak", "trough", "neckline"


@dataclass
class ChartPattern:
    """Detected chart pattern"""
    id: str
    pattern_type: PatternType
    status: PatternStatus
    signal: str  # "bullish", "bearish", "neutral"
    
    # Key points that form the pattern
    points: List[PatternPoint] = field(default_factory=list)
    
    # Pattern boundaries
    start_index: int = 0
    end_index: int = 0
    start_timestamp: int = 0
    end_timestamp: int = 0
    
    # Neckline/level info
    neckline_price: Optional[float] = None
    neckline_slope: float = 0.0
    
    # Breakout info
    breakout_level: Optional[float] = None
    breakout_direction: Optional[str] = None  # "up", "down"
    
    # Measured move target
    target_price: Optional[float] = None
    pattern_height: float = 0.0
    
    # Confidence/validity
    validity_score: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "type": self.pattern_type.value,
            "status": self.status.value,
            "signal": self.signal,
            "points": [
                {
                    "index": p.index,
                    "timestamp": p.timestamp,
                    "price": round(p.price, 2),
                    "point_type": p.point_type,
                }
                for p in self.points
            ],
            "start_index": self.start_index,
            "end_index": self.end_index,
            "start_timestamp": self.start_timestamp,
            "end_timestamp": self.end_timestamp,
            "neckline_price": round(self.neckline_price, 2) if self.neckline_price else None,
            "neckline_slope": round(self.neckline_slope, 6),
            "breakout_level": round(self.breakout_level, 2) if self.breakout_level else None,
            "breakout_direction": self.breakout_direction,
            "target_price": round(self.target_price, 2) if self.target_price else None,
            "pattern_height": round(self.pattern_height, 2),
            "validity_score": round(self.validity_score, 2),
        }
