"""Range Detector - detect consolidation ranges

DETECTOR CONTRACT:
- FACT DETECTION ONLY
- NO interpretation
- NO phase decisions
"""
from dataclasses import dataclass
from typing import List, Optional

from backend.chart.engines.price_action_engine.engine.schemas import Candle, PriceRange
from backend.chart.engines.price_action_engine.engine.utils import generate_id


@dataclass
class RangeDetectorConfig:
    """Configuration for range detection."""
    min_bars: int = 6
    spread_threshold: float = 0.35


class RangeDetector:
    """Detect price ranges/consolidations.
    
    CONTRACT: DETECT ONLY
    - Input: Candles
    - Output: PriceRange list
    - NO interpretation of what ranges mean
    """
    
    def __init__(self, config: Optional[RangeDetectorConfig] = None):
        self.config = config or RangeDetectorConfig()
    
    def detect(
        self,
        candles: List[Candle],
        timeframe: str
    ) -> List[PriceRange]:
        """Detect consolidation ranges."""
        if len(candles) < self.config.min_bars:
            return []
        
        # Calculate average spread
        avg_spread = sum(c.spread for c in candles) / len(candles)
        threshold = avg_spread / self.config.spread_threshold
        
        ranges: List[PriceRange] = []
        start_idx = 0
        current_price = candles[-1].close
        
        for i in range(1, len(candles)):
            window = candles[start_idx:i + 1]
            window_high = max(c.high for c in window)
            window_low = min(c.low for c in window)
            
            if (window_high - window_low) > threshold:
                # Range broken - save if long enough
                if (i - start_idx) >= self.config.min_bars:
                    prev_window = candles[start_idx:i]
                    r = self._create_range(
                        prev_window, start_idx, i - 1,
                        current_price, avg_spread, timeframe
                    )
                    ranges.append(r)
                start_idx = i
        
        # Check final window
        if (len(candles) - start_idx) >= self.config.min_bars:
            final_window = candles[start_idx:]
            r = self._create_range(
                final_window, start_idx, len(candles) - 1,
                current_price, avg_spread, timeframe
            )
            ranges.append(r)
        
        return ranges
    
    def _create_range(
        self,
        window: List[Candle],
        start_idx: int,
        end_idx: int,
        current_price: float,
        avg_spread: float,
        timeframe: str
    ) -> PriceRange:
        """Create a PriceRange from window."""
        high = max(c.high for c in window)
        low = min(c.low for c in window)
        range_size = high - low
        
        # Calculate zones
        equilibrium = (high + low) / 2
        premium = low + range_size * 0.75
        discount = low + range_size * 0.25
        
        # Compression score (tighter = higher)
        compression = min(1.0, avg_spread / range_size) if range_size > 0 else 0.5
        
        # Active if current price inside
        active = low <= current_price <= high
        
        return PriceRange(
            id=generate_id("rng"),
            high=high,
            low=low,
            equilibrium=equilibrium,
            premium_zone=premium,
            discount_zone=discount,
            start_index=start_idx,
            end_index=end_idx,
            start_timestamp=window[0].timestamp,
            end_timestamp=window[-1].timestamp,
            compression=round(compression, 3),
            active=active,
            timeframe=timeframe
        )


def detect_ranges(
    candles: List[Candle],
    timeframe: str,
    config: Optional[RangeDetectorConfig] = None
) -> List[PriceRange]:
    """Functional API for range detection."""
    detector = RangeDetector(config)
    return detector.detect(candles, timeframe)
