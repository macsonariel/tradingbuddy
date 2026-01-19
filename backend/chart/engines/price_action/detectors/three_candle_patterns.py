"""Three-Candlestick Pattern Detector.

Detects three-candle patterns that signal potential reversals and continuations:
- Morning Star / Evening Star
- Three White Soldiers / Three Black Crows
- Morning Doji Star / Evening Doji Star
- Three Inside Up / Three Inside Down

Each pattern includes context awareness (trend direction, S/R levels).
"""

from dataclasses import dataclass
from typing import List, Optional, Tuple
from enum import Enum
import uuid

from backend.chart.engines.core.schemas import Candle


class ThreeCandleType(str, Enum):
    """Types of three-candlestick patterns."""
    # Star patterns (reversals)
    MORNING_STAR = "morning_star"
    EVENING_STAR = "evening_star"
    MORNING_DOJI_STAR = "morning_doji_star"
    EVENING_DOJI_STAR = "evening_doji_star"
    
    # Soldier/Crow patterns (continuations)
    THREE_WHITE_SOLDIERS = "three_white_soldiers"
    THREE_BLACK_CROWS = "three_black_crows"
    
    # Inside patterns
    THREE_INSIDE_UP = "three_inside_up"
    THREE_INSIDE_DOWN = "three_inside_down"


@dataclass
class ThreeCandlePattern:
    """A detected three-candlestick pattern."""
    id: str
    pattern_type: ThreeCandleType
    
    # Signal information
    signal: str                     # "bullish" or "bearish"
    meaning: str                    # Human-readable meaning
    
    # Location
    start_index: int                # First candle index
    end_index: int                  # Third candle index
    timestamp: int                  # Timestamp of third (signal) candle
    
    # Price levels (all three candles)
    first_open: float
    first_close: float
    first_high: float
    first_low: float
    second_open: float
    second_close: float
    second_high: float
    second_low: float
    third_open: float
    third_close: float
    third_high: float
    third_low: float
    
    # Context
    trend_before: str = "neutral"   # Trend before pattern
    at_resistance: bool = False     # Near resistance level
    at_support: bool = False        # Near support level
    
    # Scoring
    strength: float = 0.5           # 0-1 pattern strength
    reliability: float = 0.7        # 0-1 historical reliability


class ThreeCandleDetector:
    """Detector for three-candlestick patterns."""
    
    def __init__(
        self,
        doji_max_body_pct: float = 0.1,     # Max body size for doji (% of range)
        small_body_max_pct: float = 0.3,    # Max body size for "small" candle
        star_close_pct: float = 0.5,        # Third candle must close into this % of first
        trend_lookback: int = 5,            # Candles to check for trend
    ):
        self.doji_max_body_pct = doji_max_body_pct
        self.small_body_max_pct = small_body_max_pct
        self.star_close_pct = star_close_pct
        self.trend_lookback = trend_lookback
        
        self.patterns: List[ThreeCandlePattern] = []
    
    def detect(
        self,
        candles: List[Candle],
        sr_levels: List[float] = None,
    ) -> List[ThreeCandlePattern]:
        """Detect all three-candle patterns.
        
        Args:
            candles: Candle data to analyze
            sr_levels: Support/resistance levels for context
            
        Returns:
            List of detected patterns, most recent first
        """
        if len(candles) < 3:
            return []
        
        self.patterns = []
        
        for i in range(2, len(candles)):
            c1 = candles[i - 2]
            c2 = candles[i - 1]
            c3 = candles[i]
            
            # Get trend before pattern
            trend = self._get_trend(candles, i - 2)
            
            # Check S/R proximity
            at_support, at_resistance = self._check_sr_proximity(
                c1, c2, c3, sr_levels
            ) if sr_levels else (False, False)
            
            # Check for each pattern type
            pattern = None
            
            # Star patterns (require trend context)
            if trend == "bearish":
                pattern = self._detect_morning_star(c1, c2, c3, i)
                if not pattern:
                    pattern = self._detect_morning_doji_star(c1, c2, c3, i)
            elif trend == "bullish":
                pattern = self._detect_evening_star(c1, c2, c3, i)
                if not pattern:
                    pattern = self._detect_evening_doji_star(c1, c2, c3, i)
            
            # Soldier/Crow patterns
            if not pattern:
                pattern = self._detect_three_white_soldiers(c1, c2, c3, i)
            if not pattern:
                pattern = self._detect_three_black_crows(c1, c2, c3, i)
            
            # Inside patterns
            if not pattern:
                pattern = self._detect_three_inside_up(c1, c2, c3, i)
            if not pattern:
                pattern = self._detect_three_inside_down(c1, c2, c3, i)
            
            if pattern:
                pattern.trend_before = trend
                pattern.at_support = at_support
                pattern.at_resistance = at_resistance
                pattern.strength = self._calculate_strength(pattern)
                self.patterns.append(pattern)
        
        # Sort by index descending (most recent first)
        self.patterns.sort(key=lambda p: p.end_index, reverse=True)
        
        return self.patterns
    
    # ========== HELPER METHODS ==========
    
    def _get_body(self, candle: Candle) -> float:
        """Get absolute body size."""
        return abs(candle.close - candle.open)
    
    def _get_range(self, candle: Candle) -> float:
        """Get total candle range."""
        return candle.high - candle.low
    
    def _get_body_pct(self, candle: Candle) -> float:
        """Get body as percentage of range."""
        range_val = self._get_range(candle)
        return self._get_body(candle) / range_val if range_val > 0 else 0
    
    def _is_bullish(self, candle: Candle) -> bool:
        """Check if candle is bullish."""
        return candle.close > candle.open
    
    def _is_bearish(self, candle: Candle) -> bool:
        """Check if candle is bearish."""
        return candle.close < candle.open
    
    def _is_doji(self, candle: Candle) -> bool:
        """Check if candle is a doji."""
        return self._get_body_pct(candle) <= self.doji_max_body_pct
    
    def _is_small_body(self, candle: Candle) -> bool:
        """Check if candle has small body."""
        return self._get_body_pct(candle) <= self.small_body_max_pct
    
    def _get_trend(self, candles: List[Candle], current_idx: int) -> str:
        """Determine the trend before current position."""
        if current_idx < self.trend_lookback:
            return "neutral"
        
        start_idx = current_idx - self.trend_lookback
        start_close = candles[start_idx].close
        end_close = candles[current_idx - 1].close
        
        change_pct = (end_close - start_close) / start_close if start_close > 0 else 0
        
        if change_pct > 0.01:
            return "bullish"
        elif change_pct < -0.01:
            return "bearish"
        return "neutral"
    
    def _check_sr_proximity(
        self,
        c1: Candle,
        c2: Candle,
        c3: Candle,
        levels: List[float],
        tolerance_pct: float = 0.005,
    ) -> Tuple[bool, bool]:
        """Check if pattern is near support or resistance."""
        at_support = False
        at_resistance = False
        
        pattern_low = min(c1.low, c2.low, c3.low)
        pattern_high = max(c1.high, c2.high, c3.high)
        
        for level in levels:
            tolerance = level * tolerance_pct
            if abs(pattern_low - level) < tolerance:
                at_support = True
            if abs(pattern_high - level) < tolerance:
                at_resistance = True
        
        return at_support, at_resistance
    
    def _generate_id(self, pattern_type: str, timestamp: int) -> str:
        """Generate unique pattern ID."""
        return f"tcp_{pattern_type}_{timestamp}_{uuid.uuid4().hex[:6]}"
    
    def _create_pattern(
        self,
        pattern_type: ThreeCandleType,
        signal: str,
        meaning: str,
        c1: Candle,
        c2: Candle,
        c3: Candle,
        end_index: int,
        reliability: float = 0.7,
    ) -> ThreeCandlePattern:
        """Create pattern object."""
        return ThreeCandlePattern(
            id=self._generate_id(pattern_type.value, c3.timestamp),
            pattern_type=pattern_type,
            signal=signal,
            meaning=meaning,
            start_index=end_index - 2,
            end_index=end_index,
            timestamp=c3.timestamp,
            first_open=c1.open,
            first_close=c1.close,
            first_high=c1.high,
            first_low=c1.low,
            second_open=c2.open,
            second_close=c2.close,
            second_high=c2.high,
            second_low=c2.low,
            third_open=c3.open,
            third_close=c3.close,
            third_high=c3.high,
            third_low=c3.low,
            reliability=reliability,
        )
    
    # ========== PATTERN DETECTION METHODS ==========
    
    def _detect_morning_star(
        self,
        c1: Candle,
        c2: Candle,
        c3: Candle,
        idx: int,
    ) -> Optional[ThreeCandlePattern]:
        """Detect Morning Star pattern.
        
        Pattern:
        1. Large bearish candle
        2. Small body (gap down optional for crypto)
        3. Large bullish candle closing into first candle's body
        """
        # C1 must be bearish with substantial body
        if not self._is_bearish(c1) or self._get_body_pct(c1) < 0.4:
            return None
        
        # C2 must have small body
        if not self._is_small_body(c2):
            return None
        
        # Skip if C2 is a doji (separate pattern)
        if self._is_doji(c2):
            return None
        
        # C3 must be bullish with substantial body
        if not self._is_bullish(c3) or self._get_body_pct(c3) < 0.4:
            return None
        
        # C3 must close into C1's body (at least 50%)
        c1_midpoint = (c1.open + c1.close) / 2
        if c3.close < c1_midpoint:
            return None
        
        return self._create_pattern(
            ThreeCandleType.MORNING_STAR,
            "bullish",
            "Morning Star: Strong bullish reversal after downtrend. Sellers exhausted, buyers taking control.",
            c1, c2, c3, idx,
            reliability=0.75,
        )
    
    def _detect_evening_star(
        self,
        c1: Candle,
        c2: Candle,
        c3: Candle,
        idx: int,
    ) -> Optional[ThreeCandlePattern]:
        """Detect Evening Star pattern."""
        # C1 must be bullish with substantial body
        if not self._is_bullish(c1) or self._get_body_pct(c1) < 0.4:
            return None
        
        # C2 must have small body
        if not self._is_small_body(c2):
            return None
        
        # Skip if C2 is a doji (separate pattern)
        if self._is_doji(c2):
            return None
        
        # C3 must be bearish with substantial body
        if not self._is_bearish(c3) or self._get_body_pct(c3) < 0.4:
            return None
        
        # C3 must close into C1's body (at least 50%)
        c1_midpoint = (c1.open + c1.close) / 2
        if c3.close > c1_midpoint:
            return None
        
        return self._create_pattern(
            ThreeCandleType.EVENING_STAR,
            "bearish",
            "Evening Star: Strong bearish reversal after uptrend. Buyers exhausted, sellers taking control.",
            c1, c2, c3, idx,
            reliability=0.75,
        )
    
    def _detect_morning_doji_star(
        self,
        c1: Candle,
        c2: Candle,
        c3: Candle,
        idx: int,
    ) -> Optional[ThreeCandlePattern]:
        """Detect Morning Doji Star pattern."""
        # C1 must be bearish with substantial body
        if not self._is_bearish(c1) or self._get_body_pct(c1) < 0.4:
            return None
        
        # C2 must be a doji
        if not self._is_doji(c2):
            return None
        
        # C3 must be bullish with substantial body
        if not self._is_bullish(c3) or self._get_body_pct(c3) < 0.4:
            return None
        
        # C3 must close into C1's body
        c1_midpoint = (c1.open + c1.close) / 2
        if c3.close < c1_midpoint:
            return None
        
        return self._create_pattern(
            ThreeCandleType.MORNING_DOJI_STAR,
            "bullish",
            "Morning Doji Star: Very strong bullish reversal. Doji shows complete indecision before reversal.",
            c1, c2, c3, idx,
            reliability=0.8,
        )
    
    def _detect_evening_doji_star(
        self,
        c1: Candle,
        c2: Candle,
        c3: Candle,
        idx: int,
    ) -> Optional[ThreeCandlePattern]:
        """Detect Evening Doji Star pattern."""
        # C1 must be bullish with substantial body
        if not self._is_bullish(c1) or self._get_body_pct(c1) < 0.4:
            return None
        
        # C2 must be a doji
        if not self._is_doji(c2):
            return None
        
        # C3 must be bearish with substantial body
        if not self._is_bearish(c3) or self._get_body_pct(c3) < 0.4:
            return None
        
        # C3 must close into C1's body
        c1_midpoint = (c1.open + c1.close) / 2
        if c3.close > c1_midpoint:
            return None
        
        return self._create_pattern(
            ThreeCandleType.EVENING_DOJI_STAR,
            "bearish",
            "Evening Doji Star: Very strong bearish reversal. Doji shows complete indecision before reversal.",
            c1, c2, c3, idx,
            reliability=0.8,
        )
    
    def _detect_three_white_soldiers(
        self,
        c1: Candle,
        c2: Candle,
        c3: Candle,
        idx: int,
    ) -> Optional[ThreeCandlePattern]:
        """Detect Three White Soldiers pattern."""
        # All three must be bullish
        if not (self._is_bullish(c1) and self._is_bullish(c2) and self._is_bullish(c3)):
            return None
        
        # Each close must be higher than previous
        if not (c2.close > c1.close and c3.close > c2.close):
            return None
        
        # Each open should be within previous body
        if not (c1.open < c2.open < c1.close):
            return None
        if not (c2.open < c3.open < c2.close):
            return None
        
        # Bodies should be substantial
        if self._get_body_pct(c1) < 0.5 or self._get_body_pct(c2) < 0.5 or self._get_body_pct(c3) < 0.5:
            return None
        
        return self._create_pattern(
            ThreeCandleType.THREE_WHITE_SOLDIERS,
            "bullish",
            "Three White Soldiers: Strong bullish continuation. Steady buying pressure over three candles.",
            c1, c2, c3, idx,
            reliability=0.7,
        )
    
    def _detect_three_black_crows(
        self,
        c1: Candle,
        c2: Candle,
        c3: Candle,
        idx: int,
    ) -> Optional[ThreeCandlePattern]:
        """Detect Three Black Crows pattern."""
        # All three must be bearish
        if not (self._is_bearish(c1) and self._is_bearish(c2) and self._is_bearish(c3)):
            return None
        
        # Each close must be lower than previous
        if not (c2.close < c1.close and c3.close < c2.close):
            return None
        
        # Each open should be within previous body
        if not (c1.close < c2.open < c1.open):
            return None
        if not (c2.close < c3.open < c2.open):
            return None
        
        # Bodies should be substantial
        if self._get_body_pct(c1) < 0.5 or self._get_body_pct(c2) < 0.5 or self._get_body_pct(c3) < 0.5:
            return None
        
        return self._create_pattern(
            ThreeCandleType.THREE_BLACK_CROWS,
            "bearish",
            "Three Black Crows: Strong bearish continuation. Steady selling pressure over three candles.",
            c1, c2, c3, idx,
            reliability=0.7,
        )
    
    def _detect_three_inside_up(
        self,
        c1: Candle,
        c2: Candle,
        c3: Candle,
        idx: int,
    ) -> Optional[ThreeCandlePattern]:
        """Detect Three Inside Up pattern."""
        # C1 must be bearish
        if not self._is_bearish(c1):
            return None
        
        # C2 must be bullish and inside C1
        if not self._is_bullish(c2):
            return None
        if not (c2.high < c1.high and c2.low > c1.low):
            return None
        
        # C3 must be bullish and close above C1 high
        if not self._is_bullish(c3):
            return None
        if c3.close <= c1.high:
            return None
        
        return self._create_pattern(
            ThreeCandleType.THREE_INSIDE_UP,
            "bullish",
            "Three Inside Up: Inside bar followed by bullish breakout. Consolidation resolved to upside.",
            c1, c2, c3, idx,
            reliability=0.65,
        )
    
    def _detect_three_inside_down(
        self,
        c1: Candle,
        c2: Candle,
        c3: Candle,
        idx: int,
    ) -> Optional[ThreeCandlePattern]:
        """Detect Three Inside Down pattern."""
        # C1 must be bullish
        if not self._is_bullish(c1):
            return None
        
        # C2 must be bearish and inside C1
        if not self._is_bearish(c2):
            return None
        if not (c2.high < c1.high and c2.low > c1.low):
            return None
        
        # C3 must be bearish and close below C1 low
        if not self._is_bearish(c3):
            return None
        if c3.close >= c1.low:
            return None
        
        return self._create_pattern(
            ThreeCandleType.THREE_INSIDE_DOWN,
            "bearish",
            "Three Inside Down: Inside bar followed by bearish breakout. Consolidation resolved to downside.",
            c1, c2, c3, idx,
            reliability=0.65,
        )
    
    def _calculate_strength(self, pattern: ThreeCandlePattern) -> float:
        """Calculate pattern strength based on context."""
        strength = 0.5
        
        # Boost for S/R context
        if pattern.signal == "bullish" and pattern.at_support:
            strength += 0.2
        elif pattern.signal == "bearish" and pattern.at_resistance:
            strength += 0.2
        
        # Boost for trend alignment (reversal patterns)
        reversal_types = {
            ThreeCandleType.MORNING_STAR,
            ThreeCandleType.MORNING_DOJI_STAR,
            ThreeCandleType.THREE_INSIDE_UP,
        }
        if pattern.pattern_type in reversal_types and pattern.trend_before == "bearish":
            strength += 0.15
        
        bearish_reversal_types = {
            ThreeCandleType.EVENING_STAR,
            ThreeCandleType.EVENING_DOJI_STAR,
            ThreeCandleType.THREE_INSIDE_DOWN,
        }
        if pattern.pattern_type in bearish_reversal_types and pattern.trend_before == "bullish":
            strength += 0.15
        
        return min(strength, 1.0)


def detect_three_candle_patterns(
    candles: List[Candle],
    sr_levels: List[float] = None,
) -> List[ThreeCandlePattern]:
    """Convenience function to detect three-candle patterns.
    
    Args:
        candles: Candle data
        sr_levels: Support/resistance levels for context
        
    Returns:
        List of detected patterns, most recent first
    """
    detector = ThreeCandleDetector()
    return detector.detect(candles, sr_levels)
