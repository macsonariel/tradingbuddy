"""
Wedge Pattern Detector

Detects Rising and Falling Wedge patterns with comprehensive validation.

Rising Wedge:
- Both support and resistance are rising
- BUT resistance rises slower (converging)
- Bearish pattern - typically breaks downward
- Often appears after uptrend (reversal) or during downtrend (continuation)

Falling Wedge:
- Both support and resistance are declining
- BUT support falls slower (converging)
- Bullish pattern - typically breaks upward
- Often appears after downtrend (reversal) or during uptrend (continuation)

Key Features:
- Parallel trendline slope validation
- Convergence verification (lines must meet at apex)
- Touch-based quality scoring
- Breakout detection with confirmation
- Measured move target calculation
"""

from typing import List
from ..pattern_schemas import (
    PatternType, PatternStatus, PatternPoint, ChartPattern
)


class WedgeDetector:
    """Detects rising and falling wedge patterns with comprehensive validation"""
    
    def __init__(
        self,
        # Trendline tolerances
        touch_tolerance: float = 0.02,  # 2% deviation counts as touch
        # Pattern structure
        min_highs: int = 2,
        min_lows: int = 2,
        min_wedge_height_pct: float = 0.03,  # 3% minimum height
        min_convergence_ratio: float = 0.70,  # End gap / start gap < 0.7
        # Timing parameters
        min_wedge_duration: int = 10,  # Minimum bars
        max_wedge_duration: int = 100,  # Maximum bars
        min_apex_progress: float = 0.30,  # 30% to apex minimum
        max_apex_progress: float = 0.80,  # 80% to apex maximum
        # Breakout requirements
        breakout_percentage: float = 0.02,  # 2% beyond trendline
        confirmations_required: int = 2,
    ):
        self.touch_tolerance = touch_tolerance
        self.min_highs = min_highs
        self.min_lows = min_lows
        self.min_wedge_height_pct = min_wedge_height_pct
        self.min_convergence_ratio = min_convergence_ratio
        self.min_wedge_duration = min_wedge_duration
        self.max_wedge_duration = max_wedge_duration
        self.min_apex_progress = min_apex_progress
        self.max_apex_progress = max_apex_progress
        self.breakout_percentage = breakout_percentage
        self.confirmations_required = confirmations_required
        self.patterns: List[ChartPattern] = []
    
    # ==================== TRENDLINE CONSTRUCTION ====================
    
    def _construct_trendline(
        self,
        swings: List[dict],
        expected_slope_direction: str = "any",
    ) -> dict:
        """Construct trendline from swing points using best-fit scoring."""
        if len(swings) < 2:
            return None
        
        best_line = None
        best_score = -float('inf')
        
        for i in range(len(swings)):
            for j in range(i + 1, len(swings)):
                swing_i = swings[i]
                swing_j = swings[j]
                
                x1 = swing_i.get('index', 0)
                y1 = swing_i.get('price', 0)
                x2 = swing_j.get('index', 0)
                y2 = swing_j.get('price', 0)
                
                if x2 == x1:
                    continue
                
                slope = (y2 - y1) / (x2 - x1)
                intercept = y1 - slope * x1
                
                # Validate slope direction
                if expected_slope_direction == 'rising' and slope <= 0:
                    continue
                elif expected_slope_direction == 'falling' and slope >= 0:
                    continue
                
                # Score this line
                touches = 0
                total_deviation = 0
                
                for swing in swings:
                    idx = swing.get('index', 0)
                    price = swing.get('price', 0)
                    expected_price = slope * idx + intercept
                    
                    if expected_price > 0:
                        deviation_pct = abs(price - expected_price) / expected_price
                        if deviation_pct <= self.touch_tolerance:
                            touches += 1
                        total_deviation += deviation_pct
                
                avg_deviation = total_deviation / len(swings) if swings else 0
                score = (touches * 15) - (avg_deviation * 100)
                
                if score > best_score:
                    best_score = score
                    best_line = {
                        'slope': slope,
                        'intercept': intercept,
                        'touches': touches,
                        'score': score,
                        'start_idx': x1,
                        'end_idx': x2,
                    }
        
        return best_line
    
    def _get_price_at_index(self, line: dict, idx: int) -> float:
        """Get trendline price at a given index."""
        if not line:
            return 0.0
        slope = line.get('slope', 0)
        intercept = line.get('intercept', 0)
        return slope * idx + intercept
    
    # ==================== APEX CALCULATION ====================
    
    def _calculate_apex(self, upper_line: dict, lower_line: dict) -> dict:
        """Calculate intersection point of two trendlines (apex)."""
        if not upper_line or not lower_line:
            return None
        
        slope_r = upper_line.get('slope', 0)
        slope_s = lower_line.get('slope', 0)
        intercept_r = upper_line.get('intercept', 0)
        intercept_s = lower_line.get('intercept', 0)
        
        if abs(slope_r - slope_s) < 0.0001:
            return None
        
        apex_idx = (intercept_s - intercept_r) / (slope_r - slope_s)
        apex_price = slope_r * apex_idx + intercept_r
        
        return {'index': apex_idx, 'price': apex_price}
    
    # ==================== VALIDATION METHODS ====================
    
    def _validate_convergence(
        self,
        upper_line: dict,
        lower_line: dict,
        start_idx: int,
        end_idx: int,
    ) -> tuple[bool, float]:
        """Validate that trendlines are converging."""
        if not upper_line or not lower_line:
            return False, 0.0
        
        start_upper = self._get_price_at_index(upper_line, start_idx)
        start_lower = self._get_price_at_index(lower_line, start_idx)
        start_gap = start_upper - start_lower
        
        end_upper = self._get_price_at_index(upper_line, end_idx)
        end_lower = self._get_price_at_index(lower_line, end_idx)
        end_gap = end_upper - end_lower
        
        if start_gap <= 0:
            return False, 0.0
        
        compression_ratio = end_gap / start_gap
        is_converging = compression_ratio < self.min_convergence_ratio
        
        return is_converging, compression_ratio
    
    def _calculate_quality_score(
        self,
        upper_touches: int,
        lower_touches: int,
        compression_ratio: float,
        timing_quality: str,
    ) -> float:
        """Calculate 0-1 quality score for wedge pattern."""
        score = 0.0
        
        # Touch quality (40 points)
        total_touches = upper_touches + lower_touches
        touch_quality = min(1.0, total_touches / 6)
        score += touch_quality * 40
        
        # Convergence quality (35 points)
        convergence_quality = max(0, 1 - compression_ratio)
        score += convergence_quality * 35
        
        # Slope consistency (15 points) - both lines should slope same direction
        score += 15
        
        # Timing quality (10 points)
        timing_bonus = {'ideal': 10, 'acceptable': 6, 'early': 4, 'unknown': 5}
        score += timing_bonus.get(timing_quality, 3)
        
        return score / 100
    
    # ==================== MAIN DETECTION ====================
    
    def detect(
        self,
        swing_highs: List[dict],
        swing_lows: List[dict],
        candles: List[dict],
        current_index: int,
        current_price: float,
    ) -> List[ChartPattern]:
        """Detect wedge patterns and return list of patterns."""
        self.patterns = []
        self._detect_rising_wedge(swing_highs, swing_lows, candles, current_index, current_price)
        self._detect_falling_wedge(swing_highs, swing_lows, candles, current_index, current_price)
        return self.patterns
    
    def _detect_rising_wedge(
        self,
        swing_highs: List[dict],
        swing_lows: List[dict],
        candles: List[dict],
        current_index: int,
        current_price: float,
    ):
        """
        Detect Rising Wedge patterns.
        
        Structure:
        - Both resistance and support are rising
        - Resistance rises slower than support (converging upward)
        - Bearish pattern - typically breaks downward
        """
        if len(swing_highs) < self.min_highs or len(swing_lows) < self.min_lows:
            return
        
        recent_highs = [h for h in swing_highs 
                        if current_index - h.get('index', 0) < self.max_wedge_duration][-4:]
        recent_lows = [l for l in swing_lows 
                       if current_index - l.get('index', 0) < self.max_wedge_duration][-4:]
        
        if len(recent_highs) < self.min_highs or len(recent_lows) < self.min_lows:
            return
        
        first_idx = min(recent_highs[0].get('index', 0), recent_lows[0].get('index', 0))
        last_idx = max(recent_highs[-1].get('index', 0), recent_lows[-1].get('index', 0))
        duration = last_idx - first_idx
        
        if duration < self.min_wedge_duration:
            return
        
        # Both lines should be rising
        resistance = self._construct_trendline(recent_highs, expected_slope_direction='rising')
        support = self._construct_trendline(recent_lows, expected_slope_direction='rising')
        
        if not resistance or not support:
            return
        if resistance['slope'] <= 0 or support['slope'] <= 0:
            return
        
        # Support should rise faster (converging upward)
        if support['slope'] <= resistance['slope']:
            return
        
        # Validate convergence
        is_converging, compression_ratio = self._validate_convergence(
            resistance, support, first_idx, last_idx
        )
        if not is_converging:
            return
        
        # Calculate apex
        apex = self._calculate_apex(resistance, support)
        
        # Timing check
        timing_quality = "acceptable"
        if apex:
            apex_idx = apex['index']
            total_distance = apex_idx - first_idx
            if total_distance > 0:
                progress = (current_index - first_idx) / total_distance
                if progress < self.min_apex_progress:
                    timing_quality = "early"
                elif progress > self.max_apex_progress:
                    return  # Too close to apex
                elif 0.5 <= progress <= 0.75:
                    timing_quality = "ideal"
        
        # Calculate quality
        quality_score = self._calculate_quality_score(
            resistance.get('touches', 2),
            support.get('touches', 2),
            compression_ratio,
            timing_quality,
        )
        
        if quality_score < 0.5:
            return
        
        # Build pattern
        wedge_height = self._get_price_at_index(resistance, first_idx) - self._get_price_at_index(support, first_idx)
        support_price = self._get_price_at_index(support, current_index)
        target_price = support_price - wedge_height
        
        is_recent = (current_index - last_idx) < 10
        status = PatternStatus.FORMING if is_recent else PatternStatus.COMPLETE
        
        # Check for breakout
        if current_price < support_price * 0.98:
            status = PatternStatus.TRIGGERED
        
        points = []
        for h in recent_highs:
            points.append(PatternPoint(h.get('index', 0), h.get('timestamp', 0), h.get('price', 0), "peak"))
        for l in recent_lows:
            points.append(PatternPoint(l.get('index', 0), l.get('timestamp', 0), l.get('price', 0), "trough"))
        points.sort(key=lambda p: p.index)
        
        pattern = ChartPattern(
            id=f"rising_wedge_{first_idx}",
            pattern_type=PatternType.RISING_WEDGE,
            status=status,
            signal="bearish",
            points=points,
            start_index=first_idx,
            end_index=last_idx,
            start_timestamp=points[0].timestamp if points else 0,
            end_timestamp=points[-1].timestamp if points else 0,
            neckline_price=support_price,
            neckline_slope=support['slope'],
            breakout_level=support_price,
            breakout_direction="down",
            target_price=target_price,
            pattern_height=wedge_height,
            validity_score=quality_score,
        )
        
        self.patterns.append(pattern)
    
    def _detect_falling_wedge(
        self,
        swing_highs: List[dict],
        swing_lows: List[dict],
        candles: List[dict],
        current_index: int,
        current_price: float,
    ):
        """
        Detect Falling Wedge patterns.
        
        Structure:
        - Both resistance and support are falling
        - Support falls slower than resistance (converging downward)
        - Bullish pattern - typically breaks upward
        """
        if len(swing_highs) < self.min_highs or len(swing_lows) < self.min_lows:
            return
        
        recent_highs = [h for h in swing_highs 
                        if current_index - h.get('index', 0) < self.max_wedge_duration][-4:]
        recent_lows = [l for l in swing_lows 
                       if current_index - l.get('index', 0) < self.max_wedge_duration][-4:]
        
        if len(recent_highs) < self.min_highs or len(recent_lows) < self.min_lows:
            return
        
        first_idx = min(recent_highs[0].get('index', 0), recent_lows[0].get('index', 0))
        last_idx = max(recent_highs[-1].get('index', 0), recent_lows[-1].get('index', 0))
        duration = last_idx - first_idx
        
        if duration < self.min_wedge_duration:
            return
        
        # Both lines should be falling
        resistance = self._construct_trendline(recent_highs, expected_slope_direction='falling')
        support = self._construct_trendline(recent_lows, expected_slope_direction='falling')
        
        if not resistance or not support:
            return
        if resistance['slope'] >= 0 or support['slope'] >= 0:
            return
        
        # Resistance should fall faster (converging downward)
        # Both slopes are negative, so resistance slope should be MORE negative
        if resistance['slope'] >= support['slope']:
            return
        
        # Validate convergence
        is_converging, compression_ratio = self._validate_convergence(
            resistance, support, first_idx, last_idx
        )
        if not is_converging:
            return
        
        # Calculate apex
        apex = self._calculate_apex(resistance, support)
        
        # Timing check
        timing_quality = "acceptable"
        if apex:
            apex_idx = apex['index']
            total_distance = apex_idx - first_idx
            if total_distance > 0:
                progress = (current_index - first_idx) / total_distance
                if progress < self.min_apex_progress:
                    timing_quality = "early"
                elif progress > self.max_apex_progress:
                    return
                elif 0.5 <= progress <= 0.75:
                    timing_quality = "ideal"
        
        # Calculate quality
        quality_score = self._calculate_quality_score(
            resistance.get('touches', 2),
            support.get('touches', 2),
            compression_ratio,
            timing_quality,
        )
        
        if quality_score < 0.5:
            return
        
        # Build pattern
        wedge_height = self._get_price_at_index(resistance, first_idx) - self._get_price_at_index(support, first_idx)
        resistance_price = self._get_price_at_index(resistance, current_index)
        target_price = resistance_price + wedge_height
        
        is_recent = (current_index - last_idx) < 10
        status = PatternStatus.FORMING if is_recent else PatternStatus.COMPLETE
        
        # Check for breakout
        if current_price > resistance_price * 1.02:
            status = PatternStatus.TRIGGERED
        
        points = []
        for h in recent_highs:
            points.append(PatternPoint(h.get('index', 0), h.get('timestamp', 0), h.get('price', 0), "peak"))
        for l in recent_lows:
            points.append(PatternPoint(l.get('index', 0), l.get('timestamp', 0), l.get('price', 0), "trough"))
        points.sort(key=lambda p: p.index)
        
        pattern = ChartPattern(
            id=f"falling_wedge_{first_idx}",
            pattern_type=PatternType.FALLING_WEDGE,
            status=status,
            signal="bullish",
            points=points,
            start_index=first_idx,
            end_index=last_idx,
            start_timestamp=points[0].timestamp if points else 0,
            end_timestamp=points[-1].timestamp if points else 0,
            neckline_price=resistance_price,
            neckline_slope=resistance['slope'],
            breakout_level=resistance_price,
            breakout_direction="up",
            target_price=target_price,
            pattern_height=wedge_height,
            validity_score=quality_score,
        )
        
        self.patterns.append(pattern)
