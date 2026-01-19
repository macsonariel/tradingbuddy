"""
Chart Pattern Detector - Orchestrator

Detects classic chart patterns using swing point data:
- Reversal: Double Top/Bottom, Triple Top/Bottom, Head & Shoulders
- Continuation: Ascending/Descending Triangles, Flags, Pennants, Wedges
- Neutral: Symmetrical Triangles, Rectangles

Patterns can be:
- "forming" - incomplete, only shown for current market
- "complete" - confirmed pattern with breakout
- "triggered" - breakout has occurred, target pending
"""

from typing import List

# Re-export schemas for backward compatibility
from .pattern_schemas import (
    PatternType,
    PatternStatus,
    PatternPoint,
    ChartPattern,
)

# Import pattern detectors
from .reversal_patterns import DoublePatternDetector, HeadShouldersDetector
from .continuation_patterns import (
    FlagDetector,
    PennantDetector,
    TriangleDetector,
    RectangleDetector as ContinuationRectangleDetector,  # Legacy for compatibility
    WedgeDetector,
)
from .neutral_patterns import (
    SymmetricalTriangleDetector,
    RectangleDetector,
)


class ChartPatternDetector:
    """Detects chart patterns using swing points - orchestrates all pattern detectors"""
    
    def __init__(
        self,
        price_tolerance: float = 0.004,
        min_pattern_bars: int = 10,
        max_pattern_bars: int = 100,
        min_validity_score: float = 0.3,
    ):
        self.price_tolerance = price_tolerance
        self.min_pattern_bars = min_pattern_bars
        self.max_pattern_bars = max_pattern_bars
        self.min_validity_score = min_validity_score
        self.patterns: List[ChartPattern] = []
        
        # Initialize reversal detectors
        self.double_detector = DoublePatternDetector(
            price_tolerance=price_tolerance,
            min_pattern_bars=min_pattern_bars,
            max_pattern_bars=max_pattern_bars,
        )
        self.hs_detector = HeadShouldersDetector(
            price_tolerance=price_tolerance,
            min_pattern_bars=min_pattern_bars,
            max_pattern_bars=max_pattern_bars,
            min_validity_score=min_validity_score,
        )
        
        # Initialize continuation detectors
        self.flag_detector = FlagDetector(price_tolerance=price_tolerance)
        self.pennant_detector = PennantDetector(price_tolerance=price_tolerance)
        self.triangle_detector = TriangleDetector(
            touch_tolerance=price_tolerance * 5,  # 2% default
            max_triangle_duration=max_pattern_bars,
        )
        self.wedge_detector = WedgeDetector(
            touch_tolerance=price_tolerance * 5,
            max_wedge_duration=max_pattern_bars,
        )
        
        # Initialize neutral detectors
        self.symmetrical_triangle_detector = SymmetricalTriangleDetector(
            touch_tolerance=price_tolerance * 5,
            max_triangle_duration=max_pattern_bars,
        )
        self.rectangle_detector = RectangleDetector(
            horizontal_tolerance=price_tolerance * 5,
            max_rectangle_duration=max_pattern_bars,
        )
    
    def detect(
        self,
        swings: List[dict],
        candles: List[dict],
        current_price: float = None,
        timeframe: str = '1h',
    ) -> List[ChartPattern]:
        """
        Detect chart patterns from swing points.
        
        Args:
            swings: List of swing point dicts with 'index', 'price', 'kind'
            candles: List of candle dicts
            current_price: Current market price
            timeframe: Timeframe string for temporal validation
            
        Returns:
            List of detected ChartPattern objects
        """
        self.patterns = []
        
        if not swings or not candles:
            return self.patterns
        
        # Separate swing highs and lows
        swing_highs = [s for s in swings if s.get('kind') == 'high']
        swing_lows = [s for s in swings if s.get('kind') == 'low']
        
        # Sort by index
        swing_highs.sort(key=lambda x: x.get('index', 0))
        swing_lows.sort(key=lambda x: x.get('index', 0))
        
        current_index = len(candles) - 1
        if current_price is None and candles:
            current_price = candles[-1].get('close', 0)
        
        # Detect reversal patterns
        double_patterns = self.double_detector.detect(
            swing_highs, swing_lows, swings, candles, current_index, current_price
        )
        self.patterns.extend(double_patterns)
        
        hs_patterns = self.hs_detector.detect(
            swing_highs, swing_lows, candles, current_index, current_price, timeframe
        )
        self.patterns.extend(hs_patterns)
        
        # Detect continuation patterns (ascending/descending triangles only)
        flag_patterns = self.flag_detector.detect(
            swing_highs, swing_lows, candles, current_index, current_price
        )
        self.patterns.extend(flag_patterns)
        
        pennant_patterns = self.pennant_detector.detect(
            swing_highs, swing_lows, candles, current_index, current_price
        )
        self.patterns.extend(pennant_patterns)
        
        triangle_patterns = self.triangle_detector.detect(
            swing_highs, swing_lows, candles, current_index, current_price
        )
        self.patterns.extend(triangle_patterns)
        
        wedge_patterns = self.wedge_detector.detect(
            swing_highs, swing_lows, candles, current_index, current_price
        )
        self.patterns.extend(wedge_patterns)
        
        # Detect neutral patterns (symmetrical triangle and rectangle)
        symmetrical_patterns = self.symmetrical_triangle_detector.detect(
            swing_highs, swing_lows, candles, current_index, current_price
        )
        self.patterns.extend(symmetrical_patterns)
        
        rectangle_patterns = self.rectangle_detector.detect(
            swing_highs, swing_lows, candles, current_index, current_price
        )
        self.patterns.extend(rectangle_patterns)
        
        return self.patterns


def detect_chart_patterns(
    swings: List[dict],
    candles: List[dict],
    current_price: float = None,
    timeframe: str = '1h',
) -> List[ChartPattern]:
    """
    Convenience function to detect chart patterns.
    
    Args:
        swings: List of swing point dicts
        candles: List of candle dicts
        current_price: Current market price
        timeframe: Timeframe string for temporal validation
        
    Returns:
        List of detected ChartPattern objects
    """
    detector = ChartPatternDetector()
    return detector.detect(swings, candles, current_price, timeframe)
