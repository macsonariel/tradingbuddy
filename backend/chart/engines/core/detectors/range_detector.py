"""Range Detector - Detect consolidation ranges.

CONTRACT:
- FACT DETECTION ONLY
- NO interpretation
"""
from typing import List, Optional

from backend.chart.engines.core.schemas.candle import Candle
from backend.chart.engines.core.schemas.range import PriceRange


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
        """Detect consolidation ranges with strength scoring."""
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
            
            # Calculate duration and total touches
            duration_candles = len(recent)
            boundary_touches = high_touches + low_touches
            
            # Calculate strength
            strength = self._calculate_strength(
                duration_candles=duration_candles,
                boundary_touches=boundary_touches,
                is_active=active,
                total_candles=len(candles)
            )
            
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
                timeframe=timeframe,
                duration_candles=duration_candles,
                boundary_touches=boundary_touches,
                strength=strength
            ))
        
        return ranges
    
    def _calculate_strength(
        self,
        duration_candles: int,
        boundary_touches: int,
        is_active: bool,
        total_candles: int
    ) -> float:
        """Calculate strength score (0-1) for range.
        
        Factors:
        - Duration relative to lookback (longer = 0.3)
        - Boundary touches (more = 0.4, capped at 10)
        - Active status (0.3)
        """
        strength = 0.0
        
        # Duration factor (0-0.3)
        if total_candles > 0:
            duration_ratio = min(1.0, duration_candles / 50)  # Cap at 50 candles
            strength += duration_ratio * 0.3
        
        # Touch factor (0-0.4)
        touch_score = min(1.0, boundary_touches / 10)  # Cap at 10 touches
        strength += touch_score * 0.4
        
        # Active factor (0-0.3)
        if is_active:
            strength += 0.3
        
        return min(1.0, strength)
    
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


# =============================================================================
# Range Position Detection (Premium/Discount/Equilibrium)
# =============================================================================
from backend.chart.engines.core.schemas.swing import SwingPoint
from backend.chart.engines.core.schemas.range_position import RangePosition


def detect_range_position(
    current_price: float,
    external_high: Optional['SwingPoint'] = None,
    external_low: Optional['SwingPoint'] = None,
    swings: Optional[List['SwingPoint']] = None
) -> RangePosition:
    """Detect current price position within the external range.
    
    Args:
        current_price: Current market price
        external_high: Highest external swing (if pre-computed)
        external_low: Lowest external swing (if pre-computed)
        swings: All swings (fallback if external_high/low not provided)
        
    Returns:
        RangePosition with zone classification
    """
    # Get high price
    if external_high:
        high_price = external_high.price
    elif swings:
        highs = [s for s in swings if s.kind == 'high']
        high_price = max(s.price for s in highs) if highs else 0.0
    else:
        high_price = 0.0
    
    # Get low price
    if external_low:
        low_price = external_low.price
    elif swings:
        lows = [s for s in swings if s.kind == 'low']
        low_price = min(s.price for s in lows) if lows else 0.0
    else:
        low_price = 0.0
    
    # Use the factory method
    return RangePosition.from_prices(current_price, high_price, low_price)
