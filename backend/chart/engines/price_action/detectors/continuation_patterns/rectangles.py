"""
Rectangle Pattern Detector

Detects Rectangle/Range patterns where price oscillates between
flat support and resistance levels.

Rectangle:
- Flat resistance (similar highs)
- Flat support (similar lows)
- Neutral bias (breakout direction uncertain)
"""

from typing import List
from ..pattern_schemas import (
    PatternType, PatternStatus, PatternPoint, ChartPattern
)


class RectangleDetector:
    """Detects rectangle/range patterns"""
    
    def __init__(self, price_tolerance: float = 0.004, max_pattern_bars: int = 100):
        self.price_tolerance = price_tolerance
        self.max_pattern_bars = max_pattern_bars
        self.patterns: List[ChartPattern] = []
    
    def _prices_similar(self, p1: float, p2: float) -> bool:
        """Check if two prices are within tolerance"""
        if p1 == 0:
            return p2 == 0
        return abs(p1 - p2) / p1 < self.price_tolerance
    
    def detect(
        self,
        swing_highs: List[dict],
        swing_lows: List[dict],
        candles: List[dict],
        current_index: int,
        current_price: float,
    ) -> List[ChartPattern]:
        """Detect rectangle patterns and return list of patterns."""
        self.patterns = []
        self._detect_rectangles(swing_highs, swing_lows, candles, current_index, current_price)
        return self.patterns
    
    def _detect_rectangles(
        self,
        swing_highs: List[dict],
        swing_lows: List[dict],
        candles: List[dict],
        current_index: int,
        current_price: float,
    ):
        """Detect rectangle/range patterns"""
        if len(swing_highs) < 2 or len(swing_lows) < 2:
            return
        
        recent_highs = [h for h in swing_highs if current_index - h.get('index', 0) < self.max_pattern_bars]
        recent_lows = [l for l in swing_lows if current_index - l.get('index', 0) < self.max_pattern_bars]
        
        if len(recent_highs) < 2 or len(recent_lows) < 2:
            return
        
        high_prices = [h.get('price', 0) for h in recent_highs[-4:]]
        low_prices = [l.get('price', 0) for l in recent_lows[-4:]]
        
        # Check if highs and lows are both flat (rectangle)
        highs_flat = all(self._prices_similar(high_prices[0], p) for p in high_prices)
        lows_flat = all(self._prices_similar(low_prices[0], p) for p in low_prices)
        
        if not (highs_flat and lows_flat):
            return
        
        resistance = sum(high_prices) / len(high_prices)
        support = sum(low_prices) / len(low_prices)
        pattern_height = resistance - support
        
        if pattern_height < current_price * 0.005:  # Too narrow
            return
        
        first_idx = min(recent_highs[0].get('index', 0), recent_lows[0].get('index', 0))
        last_idx = max(recent_highs[-1].get('index', 0), recent_lows[-1].get('index', 0))
        
        is_recent = (current_index - last_idx) < 10
        status = PatternStatus.FORMING if is_recent else PatternStatus.COMPLETE
        
        points = []
        for h in recent_highs[-3:]:
            points.append(PatternPoint(h.get('index', 0), h.get('timestamp', 0), h.get('price', 0), "peak"))
        for l in recent_lows[-3:]:
            points.append(PatternPoint(l.get('index', 0), l.get('timestamp', 0), l.get('price', 0), "trough"))
        points.sort(key=lambda p: p.index)
        
        pattern = ChartPattern(
            id=f"rectangle_{first_idx}",
            pattern_type=PatternType.RECTANGLE,
            status=status,
            signal="neutral",
            points=points,
            start_index=first_idx,
            end_index=last_idx,
            start_timestamp=recent_highs[0].get('timestamp', 0),
            end_timestamp=recent_lows[-1].get('timestamp', 0),
            neckline_price=(resistance + support) / 2,
            breakout_level=resistance,
            breakout_direction=None,
            target_price=resistance + pattern_height,
            pattern_height=pattern_height,
            validity_score=0.65,
        )
        
        self.patterns.append(pattern)
