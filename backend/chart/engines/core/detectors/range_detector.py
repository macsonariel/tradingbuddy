"""Range Detector - Detect consolidation ranges.

CONTRACT:
- FACT DETECTION ONLY
- NO interpretation
"""
from typing import List, Optional

from backend.chart.engines.core.schemas import Candle, PriceRange


def generate_id(prefix: str) -> str:
    import time
    import random
    return f"{prefix}_{int(time.time() * 1000) % 1000000}_{random.randint(100, 999)}"


class RangeDetector:
    """Detect consolidation ranges.
    
    A range is detected when:
    - Price oscillates between high and low bounds
    - Multiple touches on each bound
    - No breakout (yet)
    """
    
    def __init__(
        self,
        min_touches: int = 2,
        touch_tolerance_pct: float = 0.005
    ):
        self.min_touches = min_touches
        self.touch_tolerance_pct = touch_tolerance_pct
    
    def detect(
        self,
        candles: List[Candle],
        timeframe: str,
        lookback: int = 50
    ) -> List[PriceRange]:
        """Detect consolidation ranges."""
        if len(candles) < lookback:
            lookback = len(candles)
        
        ranges: List[PriceRange] = []
        recent = candles[-lookback:]
        
        # Find potential range bounds
        high = max(c.high for c in recent)
        low = min(c.low for c in recent)
        
        # Count touches
        high_touches = self._count_touches(recent, high, "high")
        low_touches = self._count_touches(recent, low, "low")
        
        if high_touches >= self.min_touches and low_touches >= self.min_touches:
            # Check if still active (not broken)
            last_candle = candles[-1]
            active = low <= last_candle.close <= high
            
            equilibrium = (high + low) / 2
            
            ranges.append(PriceRange(
                id=generate_id("rng"),
                high=high,
                low=low,
                equilibrium=equilibrium,
                premium_zone=equilibrium + (high - equilibrium) * 0.5,
                discount_zone=equilibrium - (equilibrium - low) * 0.5,
                start_timestamp=recent[0].timestamp,
                start_index=len(candles) - lookback,
                active=active,
                timeframe=timeframe
            ))
        
        return ranges
    
    def _count_touches(
        self,
        candles: List[Candle],
        level: float,
        level_type: str
    ) -> int:
        """Count touches of a price level."""
        tolerance = level * self.touch_tolerance_pct
        touches = 0
        
        for c in candles:
            if level_type == "high":
                if abs(c.high - level) <= tolerance:
                    touches += 1
            else:
                if abs(c.low - level) <= tolerance:
                    touches += 1
        
        return touches


def detect_ranges(candles: List[Candle], timeframe: str) -> List[PriceRange]:
    """Functional API for range detection."""
    detector = RangeDetector()
    return detector.detect(candles, timeframe)
