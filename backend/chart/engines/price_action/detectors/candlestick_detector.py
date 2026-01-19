"""Candlestick Pattern Detector - Identifies candlestick patterns.

Detects single, double, and triple candle patterns with context awareness.
"""

from typing import List, Optional
import uuid

from backend.chart.engines.core.schemas import Candle
from backend.chart.engines.price_action.schemas.patterns import (
    CandlestickPattern,
    CandlestickType,
    PatternStrength,
)


class CandlestickDetector:
    """Detector for candlestick patterns."""
    
    def __init__(self, atr_period: int = 14):
        self.atr_period = atr_period
        self.patterns: List[CandlestickPattern] = []
    
    def detect(self, candles: List[Candle]) -> List[CandlestickPattern]:
        """Detect all candlestick patterns in the candle data.
        
        Args:
            candles: List of candles to analyze
            
        Returns:
            List of detected patterns, most recent first
        """
        if len(candles) < 3:
            return []
        
        self.patterns = []
        atr = self._calculate_atr(candles)
        
        # Analyze each position for patterns
        for i in range(len(candles)):
            # Single candle patterns
            self._detect_single_patterns(candles, i, atr)
            
            # Two candle patterns (need at least 2 candles)
            if i >= 1:
                self._detect_double_patterns(candles, i, atr)
            
            # Three candle patterns (need at least 3 candles)
            if i >= 2:
                self._detect_triple_patterns(candles, i, atr)
        
        # Sort by index descending (most recent first)
        self.patterns.sort(key=lambda p: p.index, reverse=True)
        
        return self.patterns
    
    def _calculate_atr(self, candles: List[Candle]) -> float:
        """Calculate Average True Range."""
        if len(candles) < self.atr_period + 1:
            # Not enough candles, use simple range
            ranges = [c.high - c.low for c in candles[-20:]]
            return sum(ranges) / len(ranges) if ranges else 0.0
        
        tr_values = []
        for i in range(1, min(len(candles), self.atr_period + 1)):
            high = candles[i].high
            low = candles[i].low
            prev_close = candles[i-1].close
            
            tr = max(
                high - low,
                abs(high - prev_close),
                abs(low - prev_close)
            )
            tr_values.append(tr)
        
        return sum(tr_values) / len(tr_values) if tr_values else 0.0
    
    def _generate_id(self, pattern_type: str, index: int) -> str:
        """Generate unique pattern ID."""
        return f"cp_{pattern_type}_{index}_{uuid.uuid4().hex[:6]}"
    
    # ========== CANDLE ANALYSIS HELPERS ==========
    
    def _body_size(self, candle: Candle) -> float:
        """Get the body size (absolute)."""
        return abs(candle.close - candle.open)
    
    def _upper_wick(self, candle: Candle) -> float:
        """Get upper wick size."""
        return candle.high - max(candle.open, candle.close)
    
    def _lower_wick(self, candle: Candle) -> float:
        """Get lower wick size."""
        return min(candle.open, candle.close) - candle.low
    
    def _is_bullish(self, candle: Candle) -> bool:
        """True if candle closed higher than it opened."""
        return candle.close > candle.open
    
    def _is_bearish(self, candle: Candle) -> bool:
        """True if candle closed lower than it opened."""
        return candle.close < candle.open
    
    def _total_range(self, candle: Candle) -> float:
        """Get total candle range (high - low)."""
        return candle.high - candle.low
    
    # ========== SINGLE CANDLE PATTERNS ==========
    
    def _detect_single_patterns(self, candles: List[Candle], i: int, atr: float):
        """Detect single candle patterns."""
        candle = candles[i]
        body = self._body_size(candle)
        upper = self._upper_wick(candle)
        lower = self._lower_wick(candle)
        total = self._total_range(candle)
        
        if total < atr * 0.1:
            return  # Too small, skip
        
        # Doji - very small body
        if body < total * 0.1:
            self._add_pattern(
                CandlestickType.DOJI,
                "neutral",
                candle, i,
                PatternStrength.WEAK
            )
        
        # Hammer - small body at top, long lower wick (bullish)
        elif lower > body * 2 and upper < body * 0.5 and body < total * 0.4:
            # Context: should be in downtrend
            if i >= 3 and candles[i-1].close < candles[i-3].close:
                self._add_pattern(
                    CandlestickType.HAMMER,
                    "bullish",
                    candle, i,
                    PatternStrength.MODERATE
                )
        
        # Inverted Hammer - small body at bottom, long upper wick (bullish)
        elif upper > body * 2 and lower < body * 0.5 and body < total * 0.4:
            if i >= 3 and candles[i-1].close < candles[i-3].close:
                self._add_pattern(
                    CandlestickType.INVERTED_HAMMER,
                    "bullish",
                    candle, i,
                    PatternStrength.WEAK
                )
        
        # Shooting Star - small body at bottom, long upper wick (bearish)
        elif upper > body * 2 and lower < body * 0.5 and body < total * 0.4:
            if i >= 3 and candles[i-1].close > candles[i-3].close:
                self._add_pattern(
                    CandlestickType.SHOOTING_STAR,
                    "bearish",
                    candle, i,
                    PatternStrength.MODERATE
                )
        
        # Hanging Man - hammer shape but in uptrend (bearish)
        elif lower > body * 2 and upper < body * 0.5 and body < total * 0.4:
            if i >= 3 and candles[i-1].close > candles[i-3].close:
                self._add_pattern(
                    CandlestickType.HANGING_MAN,
                    "bearish",
                    candle, i,
                    PatternStrength.WEAK
                )
        
        # Marubozu - full body, no/tiny wicks
        elif body > total * 0.9:
            direction = "bullish" if self._is_bullish(candle) else "bearish"
            self._add_pattern(
                CandlestickType.MARUBOZU,
                direction,
                candle, i,
                PatternStrength.STRONG
            )
        
        # Pin Bar - long wick rejection
        elif (upper > body * 2.5 or lower > body * 2.5) and body < total * 0.3:
            direction = "bullish" if lower > upper else "bearish"
            self._add_pattern(
                CandlestickType.PIN_BAR,
                direction,
                candle, i,
                PatternStrength.STRONG
            )
    
    # ========== DOUBLE CANDLE PATTERNS ==========
    
    def _detect_double_patterns(self, candles: List[Candle], i: int, atr: float):
        """Detect two candle patterns."""
        curr = candles[i]
        prev = candles[i-1]
        
        curr_body = self._body_size(curr)
        prev_body = self._body_size(prev)
        
        # Bullish Engulfing
        if (self._is_bearish(prev) and self._is_bullish(curr) and
            curr.open < prev.close and curr.close > prev.open and
            curr_body > prev_body):
            self._add_pattern(
                CandlestickType.ENGULFING_BULLISH,
                "bullish",
                prev, i-1,
                PatternStrength.STRONG,
                end_index=i
            )
        
        # Bearish Engulfing
        elif (self._is_bullish(prev) and self._is_bearish(curr) and
              curr.open > prev.close and curr.close < prev.open and
              curr_body > prev_body):
            self._add_pattern(
                CandlestickType.ENGULFING_BEARISH,
                "bearish",
                prev, i-1,
                PatternStrength.STRONG,
                end_index=i
            )
        
        # Bullish Harami
        elif (self._is_bearish(prev) and self._is_bullish(curr) and
              curr.high < prev.open and curr.low > prev.close and
              curr_body < prev_body * 0.5):
            self._add_pattern(
                CandlestickType.HARAMI_BULLISH,
                "bullish",
                prev, i-1,
                PatternStrength.MODERATE,
                end_index=i
            )
        
        # Bearish Harami
        elif (self._is_bullish(prev) and self._is_bearish(curr) and
              curr.high < prev.close and curr.low > prev.open and
              curr_body < prev_body * 0.5):
            self._add_pattern(
                CandlestickType.HARAMI_BEARISH,
                "bearish",
                prev, i-1,
                PatternStrength.MODERATE,
                end_index=i
            )
        
        # Tweezer Top (same highs, bearish)
        elif abs(prev.high - curr.high) < atr * 0.1 and self._is_bearish(curr):
            if i >= 3 and candles[i-2].close < prev.close:  # Was in uptrend
                self._add_pattern(
                    CandlestickType.TWEEZER_TOP,
                    "bearish",
                    prev, i-1,
                    PatternStrength.MODERATE,
                    end_index=i
                )
        
        # Tweezer Bottom (same lows, bullish)
        elif abs(prev.low - curr.low) < atr * 0.1 and self._is_bullish(curr):
            if i >= 3 and candles[i-2].close > prev.close:  # Was in downtrend
                self._add_pattern(
                    CandlestickType.TWEEZER_BOTTOM,
                    "bullish",
                    prev, i-1,
                    PatternStrength.MODERATE,
                    end_index=i
                )
    
    # ========== TRIPLE CANDLE PATTERNS ==========
    
    def _detect_triple_patterns(self, candles: List[Candle], i: int, atr: float):
        """Detect three candle patterns."""
        curr = candles[i]
        mid = candles[i-1]
        first = candles[i-2]
        
        first_body = self._body_size(first)
        mid_body = self._body_size(mid)
        curr_body = self._body_size(curr)
        
        # Morning Star (bullish reversal)
        if (self._is_bearish(first) and first_body > atr * 0.5 and
            mid_body < min(first_body, curr_body) * 0.3 and
            self._is_bullish(curr) and curr_body > atr * 0.5 and
            curr.close > (first.open + first.close) / 2):
            self._add_pattern(
                CandlestickType.MORNING_STAR,
                "bullish",
                first, i-2,
                PatternStrength.STRONG,
                end_index=i
            )
        
        # Evening Star (bearish reversal)
        elif (self._is_bullish(first) and first_body > atr * 0.5 and
              mid_body < min(first_body, curr_body) * 0.3 and
              self._is_bearish(curr) and curr_body > atr * 0.5 and
              curr.close < (first.open + first.close) / 2):
            self._add_pattern(
                CandlestickType.EVENING_STAR,
                "bearish",
                first, i-2,
                PatternStrength.STRONG,
                end_index=i
            )
        
        # Three White Soldiers
        elif (self._is_bullish(first) and self._is_bullish(mid) and self._is_bullish(curr) and
              mid.close > first.close and curr.close > mid.close and
              mid.open > first.open and curr.open > mid.open and
              first_body > atr * 0.3 and mid_body > atr * 0.3 and curr_body > atr * 0.3):
            self._add_pattern(
                CandlestickType.THREE_WHITE_SOLDIERS,
                "bullish",
                first, i-2,
                PatternStrength.STRONG,
                end_index=i
            )
        
        # Three Black Crows
        elif (self._is_bearish(first) and self._is_bearish(mid) and self._is_bearish(curr) and
              mid.close < first.close and curr.close < mid.close and
              mid.open < first.open and curr.open < mid.open and
              first_body > atr * 0.3 and mid_body > atr * 0.3 and curr_body > atr * 0.3):
            self._add_pattern(
                CandlestickType.THREE_BLACK_CROWS,
                "bearish",
                first, i-2,
                PatternStrength.STRONG,
                end_index=i
            )
    
    def _add_pattern(
        self,
        pattern_type: CandlestickType,
        direction: str,
        candle: Candle,
        index: int,
        strength: PatternStrength,
        end_index: Optional[int] = None
    ):
        """Add a detected pattern to the list."""
        pattern = CandlestickPattern(
            id=self._generate_id(pattern_type.value, index),
            pattern_type=pattern_type,
            direction=direction,
            index=index,
            timestamp=candle.timestamp,
            end_index=end_index or index,
            candle_count=(end_index or index) - index + 1,
            strength=strength,
            pattern_high=candle.high,
            pattern_low=candle.low,
        )
        self.patterns.append(pattern)


def detect_candlestick_patterns(candles: List[Candle]) -> List[CandlestickPattern]:
    """Convenience function to detect candlestick patterns.
    
    Args:
        candles: List of candles to analyze
        
    Returns:
        List of detected patterns
    """
    detector = CandlestickDetector()
    return detector.detect(candles)

