"""Candlestick Pattern Detector.

Detects key candlestick patterns for tactical analysis:
- Single candle: Pin Bar, Doji, Marubozu
- Two candle: Engulfing, Inside Bar, Outside Bar
- Three candle: Morning Star, Evening Star, Three Soldiers, Three Crows
"""
from typing import List, Optional
from dataclasses import dataclass

from backend.chart.engines.core.schemas.candlestick_pattern import (
    CandlestickPattern, PatternType, PatternSignal
)


@dataclass
class PatternDetectorConfig:
    """Configuration for pattern detection."""
    pin_bar_wick_ratio: float = 2.0      # Wick must be 2x body
    doji_body_ratio: float = 0.1         # Body less than 10% of range
    marubozu_body_ratio: float = 0.9     # Body 90%+ of range
    engulf_min_ratio: float = 1.0        # Must fully engulf
    min_pattern_strength: float = 0.3    # Minimum strength to report


class CandlestickPatternDetector:
    """Detects candlestick patterns."""
    
    def __init__(self, config: Optional[PatternDetectorConfig] = None):
        self.config = config or PatternDetectorConfig()
    
    def detect(self, candles: List) -> List[CandlestickPattern]:
        """Detect all patterns in candle data."""
        if len(candles) < 3:
            return []
        
        patterns = []
        
        # Single candle patterns (check last 5 candles)
        for i in range(max(0, len(candles) - 5), len(candles)):
            c = candles[i]
            
            # Pin Bar
            pin = self._detect_pin_bar(c, i)
            if pin:
                patterns.append(pin)
            
            # Doji
            doji = self._detect_doji(c, i)
            if doji:
                patterns.append(doji)
            
            # Marubozu
            maru = self._detect_marubozu(c, i)
            if maru:
                patterns.append(maru)
        
        # Two candle patterns (check last 5)
        for i in range(max(1, len(candles) - 5), len(candles)):
            prev = candles[i - 1]
            curr = candles[i]
            
            # Engulfing
            eng = self._detect_engulfing(prev, curr, i)
            if eng:
                patterns.append(eng)
            
            # Inside Bar
            inside = self._detect_inside_bar(prev, curr, i)
            if inside:
                patterns.append(inside)
            
            # Outside Bar
            outside = self._detect_outside_bar(prev, curr, i)
            if outside:
                patterns.append(outside)
        
        # Three candle patterns (check last 5)
        for i in range(max(2, len(candles) - 5), len(candles)):
            c1 = candles[i - 2]
            c2 = candles[i - 1]
            c3 = candles[i]
            
            # Morning Star
            morning = self._detect_morning_star(c1, c2, c3, i)
            if morning:
                patterns.append(morning)
            
            # Evening Star
            evening = self._detect_evening_star(c1, c2, c3, i)
            if evening:
                patterns.append(evening)
            
            # Three White Soldiers
            soldiers = self._detect_three_soldiers(c1, c2, c3, i)
            if soldiers:
                patterns.append(soldiers)
            
            # Three Black Crows
            crows = self._detect_three_crows(c1, c2, c3, i)
            if crows:
                patterns.append(crows)
        
        return patterns
    
    def _detect_pin_bar(self, c, idx: int) -> Optional[CandlestickPattern]:
        """Detect pin bar (hammer/shooting star)."""
        body = abs(c.close - c.open)
        total_range = c.high - c.low
        
        if total_range == 0:
            return None
        
        upper_wick = c.high - max(c.open, c.close)
        lower_wick = min(c.open, c.close) - c.low
        
        # Bullish pin bar (hammer) - long lower wick
        if lower_wick > body * self.config.pin_bar_wick_ratio and lower_wick > upper_wick * 2:
            strength = min(1.0, lower_wick / total_range)
            return CandlestickPattern(
                pattern_type=PatternType.PIN_BAR.value,
                signal=PatternSignal.BULLISH.value,
                start_index=idx,
                end_index=idx,
                timestamp=c.timestamp,
                price=c.close,
                strength=strength,
                description=f"Hammer at {c.close:,.2f}"
            )
        
        # Bearish pin bar (shooting star) - long upper wick
        if upper_wick > body * self.config.pin_bar_wick_ratio and upper_wick > lower_wick * 2:
            strength = min(1.0, upper_wick / total_range)
            return CandlestickPattern(
                pattern_type=PatternType.PIN_BAR.value,
                signal=PatternSignal.BEARISH.value,
                start_index=idx,
                end_index=idx,
                timestamp=c.timestamp,
                price=c.close,
                strength=strength,
                description=f"Shooting star at {c.close:,.2f}"
            )
        
        return None
    
    def _detect_doji(self, c, idx: int) -> Optional[CandlestickPattern]:
        """Detect doji (indecision)."""
        body = abs(c.close - c.open)
        total_range = c.high - c.low
        
        if total_range == 0:
            return None
        
        body_ratio = body / total_range
        
        if body_ratio <= self.config.doji_body_ratio:
            return CandlestickPattern(
                pattern_type=PatternType.DOJI.value,
                signal=PatternSignal.NEUTRAL.value,
                start_index=idx,
                end_index=idx,
                timestamp=c.timestamp,
                price=c.close,
                strength=1.0 - body_ratio,
                description=f"Doji at {c.close:,.2f}"
            )
        
        return None
    
    def _detect_marubozu(self, c, idx: int) -> Optional[CandlestickPattern]:
        """Detect marubozu (strong momentum candle)."""
        body = abs(c.close - c.open)
        total_range = c.high - c.low
        
        if total_range == 0:
            return None
        
        body_ratio = body / total_range
        bullish = c.close > c.open
        
        if body_ratio >= self.config.marubozu_body_ratio:
            return CandlestickPattern(
                pattern_type=PatternType.MARUBOZU.value,
                signal=PatternSignal.BULLISH.value if bullish else PatternSignal.BEARISH.value,
                start_index=idx,
                end_index=idx,
                timestamp=c.timestamp,
                price=c.close,
                strength=body_ratio,
                description=f"{'Bullish' if bullish else 'Bearish'} marubozu at {c.close:,.2f}"
            )
        
        return None
    
    def _detect_engulfing(self, prev, curr, idx: int) -> Optional[CandlestickPattern]:
        """Detect engulfing pattern."""
        prev_body = abs(prev.close - prev.open)
        curr_body = abs(curr.close - curr.open)
        
        if prev_body == 0 or curr_body == 0:
            return None
        
        prev_bullish = prev.close > prev.open
        curr_bullish = curr.close > curr.open
        
        # Bullish engulfing
        if not prev_bullish and curr_bullish:
            if curr.open <= prev.close and curr.close >= prev.open:
                strength = min(1.0, curr_body / prev_body)
                return CandlestickPattern(
                    pattern_type=PatternType.ENGULFING.value,
                    signal=PatternSignal.BULLISH.value,
                    start_index=idx - 1,
                    end_index=idx,
                    timestamp=curr.timestamp,
                    price=curr.close,
                    strength=strength,
                    description=f"Bullish engulfing at {curr.close:,.2f}"
                )
        
        # Bearish engulfing
        if prev_bullish and not curr_bullish:
            if curr.open >= prev.close and curr.close <= prev.open:
                strength = min(1.0, curr_body / prev_body)
                return CandlestickPattern(
                    pattern_type=PatternType.ENGULFING.value,
                    signal=PatternSignal.BEARISH.value,
                    start_index=idx - 1,
                    end_index=idx,
                    timestamp=curr.timestamp,
                    price=curr.close,
                    strength=strength,
                    description=f"Bearish engulfing at {curr.close:,.2f}"
                )
        
        return None
    
    def _detect_inside_bar(self, prev, curr, idx: int) -> Optional[CandlestickPattern]:
        """Detect inside bar (compression)."""
        if curr.high < prev.high and curr.low > prev.low:
            curr_range = curr.high - curr.low
            prev_range = prev.high - prev.low
            
            if prev_range > 0:
                compression = 1.0 - (curr_range / prev_range)
                mid = (prev.high + prev.low) / 2
                signal = PatternSignal.BULLISH.value if curr.close > mid else PatternSignal.BEARISH.value
                
                return CandlestickPattern(
                    pattern_type=PatternType.INSIDE_BAR.value,
                    signal=signal,
                    start_index=idx - 1,
                    end_index=idx,
                    timestamp=curr.timestamp,
                    price=curr.close,
                    strength=compression,
                    description=f"Inside bar at {curr.close:,.2f}"
                )
        
        return None
    
    def _detect_outside_bar(self, prev, curr, idx: int) -> Optional[CandlestickPattern]:
        """Detect outside bar (volatility expansion)."""
        if curr.high > prev.high and curr.low < prev.low:
            curr_range = curr.high - curr.low
            prev_range = prev.high - prev.low
            
            if prev_range > 0:
                expansion = (curr_range / prev_range) - 1.0
                bullish = curr.close > curr.open
                
                return CandlestickPattern(
                    pattern_type=PatternType.OUTSIDE_BAR.value,
                    signal=PatternSignal.BULLISH.value if bullish else PatternSignal.BEARISH.value,
                    start_index=idx - 1,
                    end_index=idx,
                    timestamp=curr.timestamp,
                    price=curr.close,
                    strength=min(1.0, expansion),
                    description=f"Outside bar at {curr.close:,.2f}"
                )
        
        return None
    
    def _detect_morning_star(self, c1, c2, c3, idx: int) -> Optional[CandlestickPattern]:
        """Detect morning star (bullish reversal)."""
        # c1: bearish, c2: small body (star), c3: bullish
        c1_bearish = c1.close < c1.open
        c1_body = abs(c1.close - c1.open)
        c2_body = abs(c2.close - c2.open)
        c3_bullish = c3.close > c3.open
        c3_body = abs(c3.close - c3.open)
        
        if not c1_bearish or not c3_bullish:
            return None
        
        # Star should have small body
        avg_body = (c1_body + c3_body) / 2
        if c2_body > avg_body * 0.3:
            return None
        
        # c3 should close above c1 midpoint
        c1_mid = (c1.open + c1.close) / 2
        if c3.close < c1_mid:
            return None
        
        strength = min(1.0, c3_body / c1_body)
        return CandlestickPattern(
            pattern_type=PatternType.MORNING_STAR.value,
            signal=PatternSignal.BULLISH.value,
            start_index=idx - 2,
            end_index=idx,
            timestamp=c3.timestamp,
            price=c3.close,
            strength=strength,
            description=f"Morning star at {c3.close:,.2f}"
        )
    
    def _detect_evening_star(self, c1, c2, c3, idx: int) -> Optional[CandlestickPattern]:
        """Detect evening star (bearish reversal)."""
        # c1: bullish, c2: small body (star), c3: bearish
        c1_bullish = c1.close > c1.open
        c1_body = abs(c1.close - c1.open)
        c2_body = abs(c2.close - c2.open)
        c3_bearish = c3.close < c3.open
        c3_body = abs(c3.close - c3.open)
        
        if not c1_bullish or not c3_bearish:
            return None
        
        # Star should have small body
        avg_body = (c1_body + c3_body) / 2
        if c2_body > avg_body * 0.3:
            return None
        
        # c3 should close below c1 midpoint
        c1_mid = (c1.open + c1.close) / 2
        if c3.close > c1_mid:
            return None
        
        strength = min(1.0, c3_body / c1_body)
        return CandlestickPattern(
            pattern_type=PatternType.EVENING_STAR.value,
            signal=PatternSignal.BEARISH.value,
            start_index=idx - 2,
            end_index=idx,
            timestamp=c3.timestamp,
            price=c3.close,
            strength=strength,
            description=f"Evening star at {c3.close:,.2f}"
        )
    
    def _detect_three_soldiers(self, c1, c2, c3, idx: int) -> Optional[CandlestickPattern]:
        """Detect three white soldiers (strong bullish)."""
        # All three should be bullish with progressive closes
        all_bullish = (c1.close > c1.open and c2.close > c2.open and c3.close > c3.open)
        if not all_bullish:
            return None
        
        # Each close should be higher than previous
        progressive = c2.close > c1.close and c3.close > c2.close
        if not progressive:
            return None
        
        # Each open should be within previous body
        opens_in_body = (c2.open > c1.open and c2.open < c1.close and
                         c3.open > c2.open and c3.open < c2.close)
        if not opens_in_body:
            return None
        
        total_move = c3.close - c1.open
        strength = min(1.0, total_move / (c1.high - c1.low + 0.001))
        
        return CandlestickPattern(
            pattern_type=PatternType.THREE_WHITE.value,
            signal=PatternSignal.BULLISH.value,
            start_index=idx - 2,
            end_index=idx,
            timestamp=c3.timestamp,
            price=c3.close,
            strength=strength,
            description=f"Three white soldiers at {c3.close:,.2f}"
        )
    
    def _detect_three_crows(self, c1, c2, c3, idx: int) -> Optional[CandlestickPattern]:
        """Detect three black crows (strong bearish)."""
        # All three should be bearish with progressive closes
        all_bearish = (c1.close < c1.open and c2.close < c2.open and c3.close < c3.open)
        if not all_bearish:
            return None
        
        # Each close should be lower than previous
        progressive = c2.close < c1.close and c3.close < c2.close
        if not progressive:
            return None
        
        # Each open should be within previous body
        opens_in_body = (c2.open < c1.open and c2.open > c1.close and
                         c3.open < c2.open and c3.open > c2.close)
        if not opens_in_body:
            return None
        
        total_move = c1.open - c3.close
        strength = min(1.0, total_move / (c1.high - c1.low + 0.001))
        
        return CandlestickPattern(
            pattern_type=PatternType.THREE_BLACK.value,
            signal=PatternSignal.BEARISH.value,
            start_index=idx - 2,
            end_index=idx,
            timestamp=c3.timestamp,
            price=c3.close,
            strength=strength,
            description=f"Three black crows at {c3.close:,.2f}"
        )


def detect_patterns(candles: List) -> List[CandlestickPattern]:
    """Functional API for pattern detection."""
    detector = CandlestickPatternDetector()
    return detector.detect(candles)
