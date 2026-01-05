"""Compression Detector - detect volatility compression

DETECTOR CONTRACT:
- FACT DETECTION ONLY
- NO interpretation
- NO phase decisions
"""
from typing import List, Tuple

from backend.chart.engines.price_action_engine.engine.schemas import Candle


class CompressionDetector:
    """Detect volatility compression.
    
    CONTRACT: DETECT ONLY
    - Input: Candles
    - Output: Compression score
    - NO interpretation of what compression means
    """
    
    def __init__(self, lookback: int = 20):
        self.lookback = lookback
    
    def detect(self, candles: List[Candle]) -> Tuple[float, str]:
        """Detect compression level.
        
        Returns:
            Tuple of (compression_score, state)
            - compression_score: 0-1 (higher = more compressed)
            - state: "expanding" | "contracting" | "normal"
        """
        if len(candles) < self.lookback:
            return 0.5, "normal"
        
        recent = candles[-self.lookback:]
        first_half = recent[:self.lookback // 2]
        second_half = recent[self.lookback // 2:]
        
        # Calculate volatility for each half
        vol1 = sum(c.spread for c in first_half) / len(first_half)
        vol2 = sum(c.spread for c in second_half) / len(second_half)
        
        if vol1 == 0:
            return 0.5, "normal"
        
        ratio = vol2 / vol1
        
        # Determine state
        if ratio < 0.7:
            state = "contracting"
            score = min(1.0, 1 - ratio)
        elif ratio > 1.3:
            state = "expanding"
            score = min(1.0, ratio - 1)
        else:
            state = "normal"
            score = 0.5
        
        return round(score, 3), state


def detect_compression(
    candles: List[Candle],
    lookback: int = 20
) -> Tuple[float, str]:
    """Functional API for compression detection."""
    detector = CompressionDetector(lookback)
    return detector.detect(candles)
