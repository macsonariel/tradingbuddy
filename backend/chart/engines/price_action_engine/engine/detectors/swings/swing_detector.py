"""Swing Detector - detect raw swing points

DETECTOR CONTRACT:
- FACT DETECTION ONLY
- NO interpretation
- NO phase decisions
"""
from dataclasses import dataclass
from typing import List, Optional, Tuple

from backend.chart.engines.price_action_engine.engine.schemas import Candle, SwingPoint
from backend.chart.engines.price_action_engine.engine.utils import generate_id


@dataclass
class SwingDetectorConfig:
    """Configuration for swing detection."""
    lookback: int = 3
    min_swing_size: float = 0.0


class SwingDetector:
    """Detect swing highs and lows from candles.
    
    CONTRACT: DETECT ONLY
    - Input: Candles
    - Output: SwingPoint list
    - NO interpretation of what swings mean
    """
    
    def __init__(self, config: Optional[SwingDetectorConfig] = None):
        self.config = config or SwingDetectorConfig()
    
    def detect(
        self,
        candles: List[Candle],
        timeframe: str
    ) -> List[SwingPoint]:
        """Detect all swing points."""
        if len(candles) < (self.config.lookback * 2 + 1):
            return []
        
        swings: List[SwingPoint] = []
        lookback = self.config.lookback
        
        for i in range(lookback, len(candles) - lookback):
            # Check swing high
            if self._is_swing_high(candles, i, lookback):
                swings.append(SwingPoint(
                    id=generate_id("sw_h"),
                    index=i,
                    timestamp=candles[i].timestamp,
                    price=candles[i].high,
                    kind="high",
                    degree="internal",  # Classifier will update
                    strength=0.0,       # Strength module will score
                    timeframe=timeframe
                ))
            
            # Check swing low
            if self._is_swing_low(candles, i, lookback):
                swings.append(SwingPoint(
                    id=generate_id("sw_l"),
                    index=i,
                    timestamp=candles[i].timestamp,
                    price=candles[i].low,
                    kind="low",
                    degree="internal",
                    strength=0.0,
                    timeframe=timeframe
                ))
        
        return swings
    
    def _is_swing_high(
        self,
        candles: List[Candle],
        index: int,
        lookback: int
    ) -> bool:
        """Check if candle at index is a swing high."""
        current = candles[index].high
        
        for i in range(1, lookback + 1):
            if candles[index - i].high >= current:
                return False
            if candles[index + i].high >= current:
                return False
        
        return True
    
    def _is_swing_low(
        self,
        candles: List[Candle],
        index: int,
        lookback: int
    ) -> bool:
        """Check if candle at index is a swing low."""
        current = candles[index].low
        
        for i in range(1, lookback + 1):
            if candles[index - i].low <= current:
                return False
            if candles[index + i].low <= current:
                return False
        
        return True


def detect_swings(
    candles: List[Candle],
    timeframe: str,
    config: Optional[SwingDetectorConfig] = None
) -> List[SwingPoint]:
    """Functional API for swing detection."""
    detector = SwingDetector(config)
    return detector.detect(candles, timeframe)
