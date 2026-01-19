"""Two-Candlestick Pattern Detector.

Detects two-candle patterns that signal potential reversals or consolidation:
- Bullish Engulfing: Bearish candle followed by bullish candle that
  completely engulfs the previous candle's body.
- Bearish Engulfing: Bullish candle followed by bearish candle that
  completely engulfs the previous candle's body.
- Inside Bar: Second candle's range is completely within first candle's range.
  Indicates consolidation/indecision, breakout setup.
- Outside Bar: Second candle's range completely engulfs first candle's range.
  Shows increased volatility and potential reversal.

Each pattern includes context awareness (trend direction, S/R levels).
"""

from dataclasses import dataclass
from typing import List, Optional, Tuple
from enum import Enum
import uuid

from backend.chart.engines.core.schemas import Candle


class TwoCandleType(str, Enum):
    """Types of two-candlestick patterns."""
    BULLISH_ENGULFING = "bullish_engulfing"
    BEARISH_ENGULFING = "bearish_engulfing"
    INSIDE_BAR = "inside_bar"
    OUTSIDE_BAR = "outside_bar"


@dataclass
class TwoCandlePattern:
    """A detected two-candlestick pattern."""
    id: str
    pattern_type: TwoCandleType
    
    # Signal information
    signal: str                     # "bullish" or "bearish"
    meaning: str                    # Human-readable meaning
    
    # Location
    start_index: int                # First candle index
    end_index: int                  # Second candle index
    timestamp: int                  # Timestamp of second (signal) candle
    
    # Price levels
    first_open: float
    first_close: float
    first_high: float
    first_low: float
    second_open: float
    second_close: float
    second_high: float
    second_low: float
    
    # Pattern metrics
    engulf_ratio: float             # How much second candle exceeds first
    body_ratio: float               # Second body size vs first body size
    
    # Context
    trend_before: str = "neutral"   # Trend before pattern
    at_resistance: bool = False     # Near resistance level
    at_support: bool = False        # Near support level
    
    # Scoring
    strength: float = 0.5           # 0-1 pattern strength
    reliability: float = 0.7        # 0-1 historical reliability


class TwoCandleDetector:
    """Detector for two-candlestick patterns.
    
    Focuses on engulfing patterns which are strong reversal signals.
    """
    
    def __init__(
        self,
        min_body_ratio: float = 0.5,       # Min body/range ratio for engulfing candle
        min_engulf_factor: float = 1.0,    # Second body must be at least 1x first body
        trend_lookback: int = 5,           # Candles to check for trend
    ):
        self.min_body_ratio = min_body_ratio
        self.min_engulf_factor = min_engulf_factor
        self.trend_lookback = trend_lookback
        
        self.patterns: List[TwoCandlePattern] = []
    
    def detect(
        self,
        candles: List[Candle],
        sr_levels: List[float] = None,
    ) -> List[TwoCandlePattern]:
        """Detect all two-candle patterns.
        
        Args:
            candles: Candle data to analyze
            sr_levels: Support/resistance levels for context
            
        Returns:
            List of detected patterns, most recent first
        """
        if len(candles) < 2:
            return []
        
        self.patterns = []
        
        for i in range(1, len(candles)):
            c0 = candles[i - 1]  # First candle
            c1 = candles[i]      # Second candle
            
            # Determine trend before pattern
            trend = self._get_trend(candles, i - 1)
            
            # Check proximity to S/R levels
            at_support, at_resistance = self._check_sr_proximity(
                c0, c1, sr_levels
            ) if sr_levels else (False, False)
            
            # Check for Bullish Engulfing
            bullish = self._detect_bullish_engulfing(c0, c1, i, trend)
            if bullish:
                bullish.trend_before = trend
                bullish.at_support = at_support
                bullish.at_resistance = at_resistance
                bullish.strength = self._calculate_strength(bullish)
                self.patterns.append(bullish)
            
            # Check for Bearish Engulfing
            bearish = self._detect_bearish_engulfing(c0, c1, i, trend)
            if bearish:
                bearish.trend_before = trend
                bearish.at_support = at_support
                bearish.at_resistance = at_resistance
                bearish.strength = self._calculate_strength(bearish)
                self.patterns.append(bearish)
            
            # Check for Inside Bar
            inside = self._detect_inside_bar(c0, c1, i, trend)
            if inside:
                inside.trend_before = trend
                inside.at_support = at_support
                inside.at_resistance = at_resistance
                inside.strength = self._calculate_strength(inside)
                self.patterns.append(inside)
            
            # Check for Outside Bar
            outside = self._detect_outside_bar(c0, c1, i, trend)
            if outside:
                outside.trend_before = trend
                outside.at_support = at_support
                outside.at_resistance = at_resistance
                outside.strength = self._calculate_strength(outside)
                self.patterns.append(outside)
        
        # Sort by index descending (most recent first)
        self.patterns.sort(key=lambda p: p.end_index, reverse=True)
        
        return self.patterns
    
    def _detect_bullish_engulfing(
        self,
        c0: Candle,
        c1: Candle,
        idx: int,
        trend: str,
    ) -> Optional[TwoCandlePattern]:
        """Detect Bullish Engulfing pattern.
        
        Criteria:
        1. First candle (c0) is bearish (close < open)
        2. Second candle (c1) is bullish (close > open)
        3. Second candle's body completely engulfs first candle's body
           - c1 open <= c0 close (opens at or below first candle's close)
           - c1 close >= c0 open (closes at or above first candle's open)
        """
        # First candle should be bearish
        if not c0.is_bearish:
            return None
        
        # Second candle must be bullish
        if not c1.is_bullish:
            return None
        
        # Get body boundaries
        c0_body_low = c0.close   # Bearish: close is lower
        c0_body_high = c0.open   # Bearish: open is higher
        c1_body_low = c1.open    # Bullish: open is lower
        c1_body_high = c1.close  # Bullish: close is higher
        
        # Check engulfing: c1 body must completely engulf c0 body
        if c1_body_low > c0_body_low:
            return None  # c1 doesn't open low enough
        if c1_body_high < c0_body_high:
            return None  # c1 doesn't close high enough
        
        # Check minimum body ratio for engulfing candle
        c1_range = c1.high - c1.low
        if c1_range > 0:
            body_ratio = c1.body / c1_range
            if body_ratio < self.min_body_ratio:
                return None
        
        # Calculate engulf ratio
        c0_body = c0.body
        c1_body = c1.body
        engulf_ratio = c1_body / c0_body if c0_body > 0 else 2.0
        
        if engulf_ratio < self.min_engulf_factor:
            return None
        
        # Higher reliability after downtrend
        reliability = 0.75 if trend == "bearish" else 0.6
        
        return TwoCandlePattern(
            id=self._generate_id("bullish_engulfing", c1.timestamp),
            pattern_type=TwoCandleType.BULLISH_ENGULFING,
            signal="bullish",
            meaning="Bullish Engulfing: Strong reversal signal. Second candle completely engulfs first, showing buyers overpowering sellers.",
            start_index=idx - 1,
            end_index=idx,
            timestamp=c1.timestamp,
            first_open=c0.open,
            first_close=c0.close,
            first_high=c0.high,
            first_low=c0.low,
            second_open=c1.open,
            second_close=c1.close,
            second_high=c1.high,
            second_low=c1.low,
            engulf_ratio=engulf_ratio,
            body_ratio=c1_body / c0_body if c0_body > 0 else 1.0,
            reliability=reliability,
        )
    
    def _detect_bearish_engulfing(
        self,
        c0: Candle,
        c1: Candle,
        idx: int,
        trend: str,
    ) -> Optional[TwoCandlePattern]:
        """Detect Bearish Engulfing pattern.
        
        Criteria:
        1. First candle (c0) is bullish (close > open)
        2. Second candle (c1) is bearish (close < open)
        3. Second candle's body completely engulfs first candle's body
           - c1 open >= c0 close (opens at or above first candle's close)
           - c1 close <= c0 open (closes at or below first candle's open)
        """
        # First candle should be bullish
        if not c0.is_bullish:
            return None
        
        # Second candle must be bearish
        if not c1.is_bearish:
            return None
        
        # Get body boundaries
        c0_body_low = c0.open    # Bullish: open is lower
        c0_body_high = c0.close  # Bullish: close is higher
        c1_body_low = c1.close   # Bearish: close is lower
        c1_body_high = c1.open   # Bearish: open is higher
        
        # Check engulfing: c1 body must completely engulf c0 body
        if c1_body_high < c0_body_high:
            return None  # c1 doesn't open high enough
        if c1_body_low > c0_body_low:
            return None  # c1 doesn't close low enough
        
        # Check minimum body ratio for engulfing candle
        c1_range = c1.high - c1.low
        if c1_range > 0:
            body_ratio = c1.body / c1_range
            if body_ratio < self.min_body_ratio:
                return None
        
        # Calculate engulf ratio
        c0_body = c0.body
        c1_body = c1.body
        engulf_ratio = c1_body / c0_body if c0_body > 0 else 2.0
        
        if engulf_ratio < self.min_engulf_factor:
            return None
        
        # Higher reliability after uptrend
        reliability = 0.75 if trend == "bullish" else 0.6
        
        return TwoCandlePattern(
            id=self._generate_id("bearish_engulfing", c1.timestamp),
            pattern_type=TwoCandleType.BEARISH_ENGULFING,
            signal="bearish",
            meaning="Bearish Engulfing: Strong reversal signal. Second candle completely engulfs first, showing sellers overpowering buyers.",
            start_index=idx - 1,
            end_index=idx,
            timestamp=c1.timestamp,
            first_open=c0.open,
            first_close=c0.close,
            first_high=c0.high,
            first_low=c0.low,
            second_open=c1.open,
            second_close=c1.close,
            second_high=c1.high,
            second_low=c1.low,
            engulf_ratio=engulf_ratio,
            body_ratio=c1_body / c0_body if c0_body > 0 else 1.0,
            reliability=reliability,
        )
    
    def _detect_inside_bar(
        self,
        c0: Candle,
        c1: Candle,
        idx: int,
        trend: str,
    ) -> Optional[TwoCandlePattern]:
        """Detect Inside Bar pattern.
        
        Criteria:
        1. Second candle (c1) high is lower than or equal to first candle's high
        2. Second candle (c1) low is higher than or equal to first candle's low
        3. Essentially, c1's entire range is contained within c0's range
        
        Significance:
        - Indicates consolidation/indecision
        - Often precedes a breakout
        - Can be continuation or reversal depending on direction of breakout
        """
        # Inside bar: c1 range completely within c0 range
        if c1.high > c0.high:
            return None  # c1 high exceeds c0 high
        if c1.low < c0.low:
            return None  # c1 low below c0 low
        
        # Check that it's a meaningful inside bar (not just equal ranges)
        c0_range = c0.high - c0.low
        c1_range = c1.high - c1.low
        
        if c0_range <= 0:
            return None
        
        # c1 should be substantially smaller (at least 20% smaller)
        range_ratio = c1_range / c0_range
        if range_ratio > 0.95:
            return None  # Ranges too similar
        
        # Calculate engulf ratio (how much mother bar contains inside bar)
        engulf_ratio = c0_range / c1_range if c1_range > 0 else 2.0
        
        # Signal is neutral - direction determined by breakout
        signal = "neutral"
        
        return TwoCandlePattern(
            id=self._generate_id("inside_bar", c1.timestamp),
            pattern_type=TwoCandleType.INSIDE_BAR,
            signal=signal,
            meaning="Inside Bar: Consolidation/indecision. Second candle completely contained within first. Watch for breakout direction.",
            start_index=idx - 1,
            end_index=idx,
            timestamp=c1.timestamp,
            first_open=c0.open,
            first_close=c0.close,
            first_high=c0.high,
            first_low=c0.low,
            second_open=c1.open,
            second_close=c1.close,
            second_high=c1.high,
            second_low=c1.low,
            engulf_ratio=engulf_ratio,
            body_ratio=range_ratio,
            reliability=0.6,  # Neutral until breakout confirmed
        )
    
    def _detect_outside_bar(
        self,
        c0: Candle,
        c1: Candle,
        idx: int,
        trend: str,
    ) -> Optional[TwoCandlePattern]:
        """Detect Outside Bar pattern.
        
        Criteria:
        1. Second candle (c1) high is higher than first candle's high
        2. Second candle (c1) low is lower than first candle's low
        3. Essentially, c1's range completely engulfs c0's range
        
        Significance:
        - Shows increased volatility
        - Strong reversal signal if it closes in direction opposite to trend
        - Can indicate key reversal or momentum shift
        """
        # Outside bar: c1 range completely engulfs c0 range
        if c1.high <= c0.high:
            return None  # c1 high doesn't exceed c0 high
        if c1.low >= c0.low:
            return None  # c1 low doesn't go below c0 low
        
        # Calculate ranges
        c0_range = c0.high - c0.low
        c1_range = c1.high - c1.low
        
        if c0_range <= 0 or c1_range <= 0:
            return None
        
        # c1 should significantly exceed c0 range
        engulf_ratio = c1_range / c0_range
        
        if engulf_ratio < 1.1:
            return None  # Not enough expansion
        
        # Signal based on close direction
        if c1.is_bullish:
            signal = "bullish"
            reliability = 0.7 if trend == "bearish" else 0.6
        elif c1.is_bearish:
            signal = "bearish"
            reliability = 0.7 if trend == "bullish" else 0.6
        else:
            signal = "neutral"
            reliability = 0.5
        
        return TwoCandlePattern(
            id=self._generate_id("outside_bar", c1.timestamp),
            pattern_type=TwoCandleType.OUTSIDE_BAR,
            signal=signal,
            meaning=f"Outside Bar: Volatility expansion. Second candle engulfs first's entire range. {signal.capitalize()} signal based on close.",
            start_index=idx - 1,
            end_index=idx,
            timestamp=c1.timestamp,
            first_open=c0.open,
            first_close=c0.close,
            first_high=c0.high,
            first_low=c0.low,
            second_open=c1.open,
            second_close=c1.close,
            second_high=c1.high,
            second_low=c1.low,
            engulf_ratio=engulf_ratio,
            body_ratio=engulf_ratio,
            reliability=reliability,
        )
    def _get_trend(self, candles: List[Candle], current_idx: int) -> str:
        """Determine the trend before current candle."""
        if current_idx < self.trend_lookback:
            return "neutral"
        
        start_idx = current_idx - self.trend_lookback
        start_close = candles[start_idx].close
        end_close = candles[current_idx].close
        
        change_pct = (end_close - start_close) / start_close if start_close > 0 else 0
        
        if change_pct > 0.01:  # 1% threshold
            return "bullish"
        elif change_pct < -0.01:
            return "bearish"
        return "neutral"
    
    def _check_sr_proximity(
        self,
        c0: Candle,
        c1: Candle,
        levels: List[float],
        tolerance_pct: float = 0.005,  # 0.5%
    ) -> Tuple[bool, bool]:
        """Check if pattern is near support or resistance."""
        at_support = False
        at_resistance = False
        
        # Check both candles for S/R proximity
        pattern_low = min(c0.low, c1.low)
        pattern_high = max(c0.high, c1.high)
        
        for level in levels:
            tolerance = level * tolerance_pct
            
            # Support: level is near pattern low
            if abs(pattern_low - level) < tolerance:
                at_support = True
            
            # Resistance: level is near pattern high
            if abs(pattern_high - level) < tolerance:
                at_resistance = True
        
        return at_support, at_resistance
    
    def _generate_id(self, pattern_type: str, timestamp: int) -> str:
        """Generate unique pattern ID."""
        return f"tcp_{pattern_type}_{timestamp}_{uuid.uuid4().hex[:6]}"
    
    def _calculate_strength(self, pattern: TwoCandlePattern) -> float:
        """Calculate pattern strength based on context."""
        strength = 0.5
        
        # Boost for S/R context
        if pattern.signal == "bullish" and pattern.at_support:
            strength += 0.2
        elif pattern.signal == "bearish" and pattern.at_resistance:
            strength += 0.2
        
        # Boost for trend alignment (reversal patterns work best counter-trend)
        if pattern.pattern_type == TwoCandleType.BULLISH_ENGULFING:
            if pattern.trend_before == "bearish":
                strength += 0.15
        elif pattern.pattern_type == TwoCandleType.BEARISH_ENGULFING:
            if pattern.trend_before == "bullish":
                strength += 0.15
        
        # Boost for strong engulf ratio
        if pattern.engulf_ratio >= 1.5:
            strength += 0.1
        if pattern.engulf_ratio >= 2.0:
            strength += 0.05
        
        return min(strength, 1.0)


def detect_two_candle_patterns(
    candles: List[Candle],
    sr_levels: List[float] = None,
) -> List[TwoCandlePattern]:
    """Convenience function to detect two-candle patterns.
    
    Args:
        candles: Candle data
        sr_levels: Support/resistance levels for context
        
    Returns:
        List of detected patterns, most recent first
    """
    detector = TwoCandleDetector()
    return detector.detect(candles, sr_levels)


def detect_bullish_engulfing(
    candles: List[Candle],
    sr_levels: List[float] = None,
) -> List[TwoCandlePattern]:
    """Detect only Bullish Engulfing patterns."""
    patterns = detect_two_candle_patterns(candles, sr_levels)
    return [p for p in patterns if p.pattern_type == TwoCandleType.BULLISH_ENGULFING]


def detect_bearish_engulfing(
    candles: List[Candle],
    sr_levels: List[float] = None,
) -> List[TwoCandlePattern]:
    """Detect only Bearish Engulfing patterns."""
    patterns = detect_two_candle_patterns(candles, sr_levels)
    return [p for p in patterns if p.pattern_type == TwoCandleType.BEARISH_ENGULFING]
