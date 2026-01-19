"""
Pennant Pattern Detector

Detects Bull Pennant and Bear Pennant patterns with proper validation.

Bull Pennant:
- Sharp upward move (pole) followed by converging triangle consolidation

Bear Pennant:
- Sharp downward move (pole) followed by converging triangle consolidation

Key difference from Flags:
- Flags: Parallel channels (rectangular consolidation)
- Pennants: Converging channels (symmetrical triangle consolidation)
"""

from typing import List
from ..pattern_schemas import (
    PatternType, PatternStatus, PatternPoint, ChartPattern
)


class PennantDetector:
    """Detects pennant patterns (bull and bear pennants) with proper validation"""
    
    def __init__(
        self,
        price_tolerance: float = 0.004,
        min_pole_height_pct: float = 0.03,  # 3% minimum pole move
        max_pole_duration: int = 25,  # Max bars for pole
        min_pole_duration: int = 3,  # Min bars for pole
        max_pole_pullback: float = 0.20,  # 20% max pullback during pole
        min_pennant_retracement: float = 0.20,  # 20% min retrace
        max_pennant_retracement: float = 0.65,  # 65% max retrace
        max_pennant_duration: int = 30,  # Max bars for pennant
        min_pennant_duration: int = 5,  # Min bars for pennant
    ):
        self.price_tolerance = price_tolerance
        self.min_pole_height_pct = min_pole_height_pct
        self.max_pole_duration = max_pole_duration
        self.min_pole_duration = min_pole_duration
        self.max_pole_pullback = max_pole_pullback
        self.min_pennant_retracement = min_pennant_retracement
        self.max_pennant_retracement = max_pennant_retracement
        self.max_pennant_duration = max_pennant_duration
        self.min_pennant_duration = min_pennant_duration
        self.patterns: List[ChartPattern] = []
    
    def _check_pole_cleanness(
        self,
        candles: List[dict],
        pole_start_idx: int,
        pole_end_idx: int,
        is_bullish: bool = True,
    ) -> tuple[bool, float]:
        """
        Check if pole is clean (minimal retracements during formation).
        
        Returns (is_clean, max_pullback_pct).
        """
        max_pullback_pct = 0.0
        
        if is_bullish:
            peak_price = 0
            for i in range(pole_start_idx, pole_end_idx + 1):
                if i < len(candles):
                    high = candles[i].get('high', 0)
                    low = candles[i].get('low', float('inf'))
                    
                    if high > peak_price:
                        peak_price = high
                    
                    if peak_price > 0:
                        pullback = (peak_price - low) / peak_price
                        max_pullback_pct = max(max_pullback_pct, pullback)
        else:
            trough_price = float('inf')
            for i in range(pole_start_idx, pole_end_idx + 1):
                if i < len(candles):
                    high = candles[i].get('high', 0)
                    low = candles[i].get('low', float('inf'))
                    
                    if low < trough_price:
                        trough_price = low
                    
                    if trough_price > 0:
                        rally = (high - trough_price) / trough_price
                        max_pullback_pct = max(max_pullback_pct, rally)
        
        return max_pullback_pct < self.max_pole_pullback, max_pullback_pct
    
    def _score_trendline(
        self,
        swings: List[dict],
        slope: float,
        intercept: float,
        touch_tolerance: float = 0.01,
    ) -> float:
        """Score trendline based on touches and deviations."""
        touches = 0
        total_deviation = 0
        
        for swing in swings:
            idx = swing.get('index', 0)
            price = swing.get('price', 0)
            expected_price = slope * idx + intercept
            
            if expected_price > 0:
                deviation = abs(price - expected_price) / expected_price
                if deviation < touch_tolerance:
                    touches += 1
                total_deviation += deviation
        
        return touches * 10 - total_deviation * 5
    
    def _count_touches(
        self,
        swings: List[dict],
        channel: dict,
        tolerance: float = 0.015,
    ) -> int:
        """Count how many swings touch the channel line."""
        if not channel:
            return 0
        
        touches = 0
        slope = channel['slope']
        intercept = channel['intercept']
        
        for swing in swings:
            idx = swing.get('index', 0)
            price = swing.get('price', 0)
            expected_price = slope * idx + intercept
            
            if expected_price > 0:
                deviation_pct = abs(price - expected_price) / expected_price
                if deviation_pct <= tolerance:
                    touches += 1
        
        return touches
    
    def _construct_trendline(
        self,
        swings: List[dict],
        use_touch_scoring: bool = True,
    ) -> dict:
        """Construct trendline from swing points using linear regression.
        
        Uses least-squares regression for proper line fitting instead of
        simple 2-point calculation, reducing crooked/skewed lines.
        """
        if len(swings) < 2:
            return None
        
        # Extract x (index) and y (price) values
        xs = [s.get('index', 0) for s in swings]
        ys = [s.get('price', 0) for s in swings]
        n = len(xs)
        
        # Calculate linear regression (least squares)
        sum_x = sum(xs)
        sum_y = sum(ys)
        sum_xy = sum(x * y for x, y in zip(xs, ys))
        sum_xx = sum(x * x for x in xs)
        
        denominator = n * sum_xx - sum_x * sum_x
        if abs(denominator) < 0.0001:
            return None  # Vertical line (all same x)
        
        slope = (n * sum_xy - sum_x * sum_y) / denominator
        intercept = (sum_y - slope * sum_x) / n
        
        # Calculate start and end points from regression line
        start_idx = min(xs)
        end_idx = max(xs)
        start_price = slope * start_idx + intercept
        end_price = slope * end_idx + intercept
        
        # Calculate touches and score
        line_dict = {'slope': slope, 'intercept': intercept}
        touches = self._count_touches(swings, line_dict)
        score = self._score_trendline(swings, slope, intercept) if use_touch_scoring else 0
        
        return {
            'slope': slope,
            'intercept': intercept,
            'start_idx': start_idx,
            'end_idx': end_idx,
            'start_price': start_price,
            'end_price': end_price,
            'touches': touches,
            'score': score,
        }
    
    def _calculate_apex(
        self,
        upper_channel: dict,
        lower_channel: dict,
    ) -> dict:
        """Calculate where upper and lower trendlines converge (apex)."""
        if not upper_channel or not lower_channel:
            return None
        
        slope1 = upper_channel['slope']
        slope2 = lower_channel['slope']
        intercept1 = upper_channel['intercept']
        intercept2 = lower_channel['intercept']
        
        if abs(slope1 - slope2) < 0.0001:
            return None
        
        apex_idx = (intercept2 - intercept1) / (slope1 - slope2)
        apex_price = slope1 * apex_idx + intercept1
        
        return {
            'index': apex_idx,
            'price': apex_price,
        }
    
    def _validate_pennant_structure(
        self,
        upper_channel: dict,
        lower_channel: dict,
    ) -> tuple[bool, str]:
        """
        Validate pennant consolidation structure.
        
        For pennants (both bull and bear):
        - Upper trendline slopes downward
        - Lower trendline slopes upward
        - Lines converge to apex
        """
        if not upper_channel or not lower_channel:
            return False, "Missing channel data"
        
        upper_slope = upper_channel['slope']
        lower_slope = lower_channel['slope']
        
        if upper_slope >= 0:
            return False, f"Upper channel not descending ({upper_slope:.4f})"
        
        if lower_slope <= 0:
            return False, f"Lower channel not ascending ({lower_slope:.4f})"
        
        apex = self._calculate_apex(upper_channel, lower_channel)
        if not apex:
            return False, "Channels don't converge"
        
        if apex['index'] < upper_channel.get('end_idx', 0):
            return False, "Apex in the past"
        
        return True, ""
    
    def _validate_pennant_timing(
        self,
        upper_channel: dict,
        current_idx: int,
        apex: dict,
    ) -> tuple[bool, str, float]:
        """
        Pennant should breakout before reaching apex.
        
        Typical: Breaks at 50-75% of distance to apex.
        """
        if not apex or not upper_channel:
            return True, "unknown", 0.0
        
        pennant_start_idx = upper_channel.get('start_idx', current_idx)
        apex_idx = apex['index']
        
        total_distance = apex_idx - pennant_start_idx
        if total_distance <= 0:
            return False, "invalid", 0.0
        
        current_distance = current_idx - pennant_start_idx
        progress_pct = current_distance / total_distance
        
        if progress_pct > 0.95:
            return False, "too_close_to_apex", progress_pct
        
        if 0.5 <= progress_pct <= 0.75:
            return True, "ideal", progress_pct
        elif 0.3 <= progress_pct <= 0.85:
            return True, "acceptable", progress_pct
        else:
            return True, "early", progress_pct
    
    def _calculate_quality_score(
        self,
        pole_move_pct: float,
        is_pole_clean: bool,
        timing_quality: str,
        upper_touches: int,
        lower_touches: int,
    ) -> float:
        """Calculate quality score for pennant pattern."""
        score = 0.6
        
        # Pole quality
        score += min(0.15, pole_move_pct * 2)
        
        # Clean pole bonus
        if is_pole_clean:
            score += 0.05
        
        # Timing quality bonus
        if timing_quality == "ideal":
            score += 0.15
        elif timing_quality == "acceptable":
            score += 0.05
        
        # Touch count bonus
        total_touches = upper_touches + lower_touches
        if total_touches >= 6:
            score += 0.05
        
        return min(1.0, score)
    
    def detect(
        self,
        swing_highs: List[dict],
        swing_lows: List[dict],
        candles: List[dict],
        current_index: int,
        current_price: float,
    ) -> List[ChartPattern]:
        """Detect all pennant patterns and return list of patterns."""
        self.patterns = []
        self._detect_bull_pennants(swing_highs, swing_lows, candles, current_index, current_price)
        self._detect_bear_pennants(swing_highs, swing_lows, candles, current_index, current_price)
        return self.patterns
    
    def _detect_bull_pennants(
        self,
        swing_highs: List[dict],
        swing_lows: List[dict],
        candles: List[dict],
        current_index: int,
        current_price: float,
    ):
        """Detect Bull Pennant patterns (converging consolidation after up pole)."""
        if len(swing_highs) < 3 or len(swing_lows) < 3:
            return
        
        for i in range(len(swing_lows) - 1):
            pole_start = swing_lows[i]
            
            # Find pole end
            pole_end = None
            for h in swing_highs:
                if h.get('index', 0) > pole_start.get('index', 0):
                    pole_end = h
                    break
            
            if pole_end is None:
                continue
            
            pole_start_price = pole_start.get('price', 0)
            pole_end_price = pole_end.get('price', 0)
            pole_start_idx = pole_start.get('index', 0)
            pole_end_idx = pole_end.get('index', 0)
            
            pole_height = pole_end_price - pole_start_price
            pole_move_pct = pole_height / pole_start_price if pole_start_price > 0 else 0
            pole_duration = pole_end_idx - pole_start_idx
            
            if pole_move_pct < self.min_pole_height_pct:
                continue
            if pole_duration > self.max_pole_duration or pole_duration < self.min_pole_duration:
                continue
            
            # Check pole cleanness
            is_clean, max_pullback = self._check_pole_cleanness(
                candles, pole_start_idx, pole_end_idx, is_bullish=True
            )
            if not is_clean:
                continue
            
            # Get pennant swings
            pennant_highs = [h for h in swing_highs if pole_end_idx < h.get('index', 0) <= current_index][:4]
            pennant_lows = [l for l in swing_lows if pole_end_idx < l.get('index', 0) <= current_index][:4]
            
            if len(pennant_highs) < 2 or len(pennant_lows) < 2:
                continue
            
            # Check pennant duration
            pennant_duration = pennant_highs[-1].get('index', 0) - pole_end_idx
            if pennant_duration > self.max_pennant_duration or pennant_duration < self.min_pennant_duration:
                continue
            
            # Construct channels
            upper_channel = self._construct_trendline(pennant_highs)
            lower_channel = self._construct_trendline(pennant_lows)
            
            # Validate pennant structure (converging channels)
            is_valid, reason = self._validate_pennant_structure(upper_channel, lower_channel)
            if not is_valid:
                continue
            
            # Calculate apex
            apex = self._calculate_apex(upper_channel, lower_channel)
            
            # Check timing
            is_time_valid, timing_quality, progress = self._validate_pennant_timing(
                upper_channel, current_index, apex
            )
            if not is_time_valid:
                continue
            
            # Build pattern
            first_idx = pole_start_idx
            last_idx = max(pennant_highs[-1].get('index', 0), pennant_lows[-1].get('index', 0))
            
            breakout_level = upper_channel['slope'] * current_index + upper_channel['intercept']
            target_price = breakout_level + pole_height
            
            # Calculate quality score
            validity_score = self._calculate_quality_score(
                pole_move_pct=pole_move_pct,
                is_pole_clean=is_clean,
                timing_quality=timing_quality,
                upper_touches=upper_channel.get('touches', 2) if upper_channel else 2,
                lower_touches=lower_channel.get('touches', 2) if lower_channel else 2,
            )
            
            is_recent = (current_index - last_idx) < 10
            status = PatternStatus.FORMING if is_recent else PatternStatus.COMPLETE
            
            if current_price > breakout_level:
                status = PatternStatus.TRIGGERED
            
            points = [
                PatternPoint(pole_start_idx, pole_start.get('timestamp', 0), pole_start_price, "trough"),
                PatternPoint(pole_end_idx, pole_end.get('timestamp', 0), pole_end_price, "peak"),
            ]
            for h in pennant_highs[:2]:
                points.append(PatternPoint(h.get('index', 0), h.get('timestamp', 0), h.get('price', 0), "peak"))
            for l in pennant_lows[:2]:
                points.append(PatternPoint(l.get('index', 0), l.get('timestamp', 0), l.get('price', 0), "trough"))
            points.sort(key=lambda p: p.index)
            
            pattern = ChartPattern(
                id=f"bull_pennant_{pole_start.get('timestamp', pole_start_idx)}",
                pattern_type=PatternType.BULL_PENNANT,
                status=status,
                signal="bullish",
                points=points,
                start_index=first_idx,
                end_index=last_idx,
                start_timestamp=pole_start.get('timestamp', 0),
                end_timestamp=pennant_lows[-1].get('timestamp', 0),
                neckline_price=breakout_level,
                neckline_slope=upper_channel['slope'],
                breakout_level=breakout_level,
                breakout_direction="up",
                target_price=target_price,
                pattern_height=pole_height,
                validity_score=validity_score,
            )
            
            self.patterns.append(pattern)
    
    def _detect_bear_pennants(
        self,
        swing_highs: List[dict],
        swing_lows: List[dict],
        candles: List[dict],
        current_index: int,
        current_price: float,
    ):
        """Detect Bear Pennant patterns (converging consolidation after down pole)."""
        if len(swing_highs) < 3 or len(swing_lows) < 3:
            return
        
        for i in range(len(swing_highs) - 1):
            pole_start = swing_highs[i]
            
            # Find pole end
            pole_end = None
            for l in swing_lows:
                if l.get('index', 0) > pole_start.get('index', 0):
                    pole_end = l
                    break
            
            if pole_end is None:
                continue
            
            pole_start_price = pole_start.get('price', 0)
            pole_end_price = pole_end.get('price', 0)
            pole_start_idx = pole_start.get('index', 0)
            pole_end_idx = pole_end.get('index', 0)
            
            pole_height = pole_start_price - pole_end_price
            pole_move_pct = pole_height / pole_start_price if pole_start_price > 0 else 0
            pole_duration = pole_end_idx - pole_start_idx
            
            if pole_move_pct < self.min_pole_height_pct:
                continue
            if pole_duration > self.max_pole_duration or pole_duration < self.min_pole_duration:
                continue
            
            # Check pole cleanness
            is_clean, max_pullback = self._check_pole_cleanness(
                candles, pole_start_idx, pole_end_idx, is_bullish=False
            )
            if not is_clean:
                continue
            
            # Get pennant swings
            pennant_highs = [h for h in swing_highs if pole_end_idx < h.get('index', 0) <= current_index][:4]
            pennant_lows = [l for l in swing_lows if pole_end_idx < l.get('index', 0) <= current_index][:4]
            
            if len(pennant_highs) < 2 or len(pennant_lows) < 2:
                continue
            
            # Check pennant duration
            pennant_duration = pennant_lows[-1].get('index', 0) - pole_end_idx
            if pennant_duration > self.max_pennant_duration or pennant_duration < self.min_pennant_duration:
                continue
            
            # Construct channels
            upper_channel = self._construct_trendline(pennant_highs)
            lower_channel = self._construct_trendline(pennant_lows)
            
            # Validate pennant structure (converging channels)
            is_valid, reason = self._validate_pennant_structure(upper_channel, lower_channel)
            if not is_valid:
                continue
            
            # Calculate apex
            apex = self._calculate_apex(upper_channel, lower_channel)
            
            # Check timing
            is_time_valid, timing_quality, progress = self._validate_pennant_timing(
                upper_channel, current_index, apex
            )
            if not is_time_valid:
                continue
            
            # Build pattern
            first_idx = pole_start_idx
            last_idx = max(pennant_highs[-1].get('index', 0), pennant_lows[-1].get('index', 0))
            
            breakout_level = lower_channel['slope'] * current_index + lower_channel['intercept']
            target_price = breakout_level - pole_height
            
            # Calculate quality score
            validity_score = self._calculate_quality_score(
                pole_move_pct=pole_move_pct,
                is_pole_clean=is_clean,
                timing_quality=timing_quality,
                upper_touches=upper_channel.get('touches', 2) if upper_channel else 2,
                lower_touches=lower_channel.get('touches', 2) if lower_channel else 2,
            )
            
            is_recent = (current_index - last_idx) < 10
            status = PatternStatus.FORMING if is_recent else PatternStatus.COMPLETE
            
            if current_price < breakout_level:
                status = PatternStatus.TRIGGERED
            
            points = [
                PatternPoint(pole_start_idx, pole_start.get('timestamp', 0), pole_start_price, "peak"),
                PatternPoint(pole_end_idx, pole_end.get('timestamp', 0), pole_end_price, "trough"),
            ]
            for h in pennant_highs[:2]:
                points.append(PatternPoint(h.get('index', 0), h.get('timestamp', 0), h.get('price', 0), "peak"))
            for l in pennant_lows[:2]:
                points.append(PatternPoint(l.get('index', 0), l.get('timestamp', 0), l.get('price', 0), "trough"))
            points.sort(key=lambda p: p.index)
            
            pattern = ChartPattern(
                id=f"bear_pennant_{pole_start.get('timestamp', pole_start_idx)}",
                pattern_type=PatternType.BEAR_PENNANT,
                status=status,
                signal="bearish",
                points=points,
                start_index=first_idx,
                end_index=last_idx,
                start_timestamp=pole_start.get('timestamp', 0),
                end_timestamp=pennant_highs[-1].get('timestamp', 0),
                neckline_price=breakout_level,
                neckline_slope=lower_channel['slope'],
                breakout_level=breakout_level,
                breakout_direction="down",
                target_price=target_price,
                pattern_height=pole_height,
                validity_score=validity_score,
            )
            
            self.patterns.append(pattern)
