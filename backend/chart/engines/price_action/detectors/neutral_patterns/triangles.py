"""
Symmetrical Triangle Detector

Detects Symmetrical Triangle patterns - neutral coiling patterns that can break either direction.

Structure:
- Declining resistance (progressively lower highs)
- Rising support (progressively higher lows)
- Both lines converge to apex
- Neutral bias - breaks in direction of prior trend (continuation)

Key Features:
- Touch-based trendline construction
- Apex calculation (convergence point)
- Compression validation (decreasing volatility)
- Multi-criteria breakout confirmation
- Pattern invalidation detection
- Measured move target calculation
"""

from typing import List
from ..pattern_schemas import (
    PatternType, PatternStatus, PatternPoint, ChartPattern
)


class SymmetricalTriangleDetector:
    """Detects symmetrical triangle patterns with comprehensive validation"""
    
    def __init__(
        self,
        # Trendline tolerances
        touch_tolerance: float = 0.02,  # 2% deviation counts as touch
        # Pattern structure
        min_highs: int = 2,
        min_lows: int = 2,
        min_triangle_height_pct: float = 0.03,  # 3% minimum height
        min_compression_ratio: float = 0.70,  # End gap / start gap < 0.7
        max_slope_asymmetry: float = 0.50,  # Slopes should be similar magnitude
        # Timing parameters
        min_triangle_duration: int = 10,  # Minimum bars
        max_triangle_duration: int = 100,  # Maximum bars
        min_apex_progress: float = 0.30,  # 30% to apex minimum
        max_apex_progress: float = 0.80,  # 80% to apex maximum
        # Breakout requirements
        breakout_percentage: float = 0.02,  # 2% beyond trendline
        breakout_time_bars: int = 2,  # Bars sustained
        confirmations_required: int = 2,  # Confirmations needed
    ):
        self.touch_tolerance = touch_tolerance
        self.min_highs = min_highs
        self.min_lows = min_lows
        self.min_triangle_height_pct = min_triangle_height_pct
        self.min_compression_ratio = min_compression_ratio
        self.max_slope_asymmetry = max_slope_asymmetry
        self.min_triangle_duration = min_triangle_duration
        self.max_triangle_duration = max_triangle_duration
        self.min_apex_progress = min_apex_progress
        self.max_apex_progress = max_apex_progress
        self.breakout_percentage = breakout_percentage
        self.breakout_time_bars = breakout_time_bars
        self.confirmations_required = confirmations_required
        self.patterns: List[ChartPattern] = []
    
    # ==================== TRENDLINE CONSTRUCTION ====================
    
    def _score_trendline(
        self,
        swings: List[dict],
        slope: float,
        intercept: float,
    ) -> float:
        """Score trendline based on touches and deviations."""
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
        
        return (touches * 15) - (avg_deviation * 100)
    
    def _count_touches(
        self,
        swings: List[dict],
        slope: float,
        intercept: float,
    ) -> int:
        """Count how many swings touch the trendline."""
        touches = 0
        
        for swing in swings:
            idx = swing.get('index', 0)
            price = swing.get('price', 0)
            expected_price = slope * idx + intercept
            
            if expected_price > 0:
                deviation_pct = abs(price - expected_price) / expected_price
                if deviation_pct <= self.touch_tolerance:
                    touches += 1
        
        return touches
    
    def _construct_trendline(
        self,
        swings: List[dict],
        expected_slope_direction: str = "any",
    ) -> dict:
        """Construct trendline from swing points using touch-based scoring."""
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
                elif expected_slope_direction == 'declining' and slope >= 0:
                    continue
                
                score = self._score_trendline(swings, slope, intercept)
                
                if score > best_score:
                    best_score = score
                    touches = self._count_touches(swings, slope, intercept)
                    best_line = {
                        'slope': slope,
                        'intercept': intercept,
                        'type': expected_slope_direction,
                        'touches': touches,
                        'score': score,
                        'start_idx': x1,
                        'end_idx': x2,
                    }
        
        return best_line
    
    # ==================== APEX CALCULATION ====================
    
    def _calculate_apex(
        self,
        upper_line: dict,
        lower_line: dict,
    ) -> dict:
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
        
        return {
            'index': apex_idx,
            'price': apex_price,
        }
    
    def _get_price_at_index(self, line: dict, idx: int) -> float:
        """Get trendline price at a given index."""
        if not line:
            return 0.0
        slope = line.get('slope', 0)
        intercept = line.get('intercept', 0)
        return slope * idx + intercept
    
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
        is_converging = compression_ratio < self.min_compression_ratio
        
        return is_converging, compression_ratio
    
    def _validate_compression(
        self,
        highs: List[dict],
        lows: List[dict],
    ) -> tuple[bool, float]:
        """Validate decreasing volatility."""
        if len(highs) < 2 or len(lows) < 2:
            return True, 0.5
        
        swing_sizes = []
        n = min(len(highs), len(lows))
        
        for i in range(n):
            high_price = highs[i].get('price', 0)
            low_price = lows[i].get('price', 0)
            swing_sizes.append(abs(high_price - low_price))
        
        if len(swing_sizes) < 2:
            return True, 0.5
        
        mid_point = max(1, len(swing_sizes) // 2)
        first_half_avg = sum(swing_sizes[:mid_point]) / mid_point
        second_half_avg = sum(swing_sizes[mid_point:]) / max(1, len(swing_sizes) - mid_point)
        
        if first_half_avg <= 0:
            return False, 0.0
        
        compression_quality = 1 - (second_half_avg / first_half_avg)
        is_compressing = second_half_avg < first_half_avg * 0.85
        
        return is_compressing, max(0, compression_quality)
    
    def _validate_touches(
        self,
        highs: List[dict],
        lows: List[dict],
        upper_line: dict,
        lower_line: dict,
    ) -> tuple[bool, float]:
        """Validate that swings touch trendlines."""
        if not upper_line or not lower_line:
            return False, 0.0
        
        total_swings = len(highs) + len(lows)
        if total_swings == 0:
            return False, 0.0
        
        valid_touches = 0
        
        for high in highs:
            idx = high.get('index', 0)
            price = high.get('price', 0)
            expected = self._get_price_at_index(upper_line, idx)
            
            if expected > 0:
                deviation = abs(price - expected) / expected
                if deviation <= self.touch_tolerance:
                    valid_touches += 1
        
        for low in lows:
            idx = low.get('index', 0)
            price = low.get('price', 0)
            expected = self._get_price_at_index(lower_line, idx)
            
            if expected > 0:
                deviation = abs(price - expected) / expected
                if deviation <= self.touch_tolerance:
                    valid_touches += 1
        
        touch_ratio = valid_touches / total_swings
        is_valid = touch_ratio >= 0.75
        
        return is_valid, touch_ratio
    
    def _validate_apex_timing(
        self,
        current_idx: int,
        start_idx: int,
        apex: dict,
    ) -> tuple[bool, str, float]:
        """Validate pattern is at appropriate distance from apex."""
        if not apex:
            return True, "unknown", 0.0
        
        apex_idx = apex['index']
        total_distance = apex_idx - start_idx
        
        if total_distance <= 0:
            return False, "invalid", 0.0
        
        current_distance = current_idx - start_idx
        progress_pct = current_distance / total_distance
        
        if progress_pct < self.min_apex_progress:
            return True, "early", progress_pct
        
        if progress_pct > self.max_apex_progress:
            return False, "too_close_to_apex", progress_pct
        
        if 0.5 <= progress_pct <= 0.75:
            return True, "ideal", progress_pct
        else:
            return True, "acceptable", progress_pct
    
    def _calculate_quality_score(
        self,
        touch_ratio: float,
        compression_quality: float,
        compression_ratio: float,
        timing_quality: str,
        upper_touches: int,
        lower_touches: int,
        slope_ratio: float,
    ) -> float:
        """Calculate 0-1 quality score for symmetrical triangle."""
        score = 0.0
        
        # Touch quality (25 points)
        score += touch_ratio * 25
        
        # Trendline quality (20 points)
        trendline_quality = min(1.0, (upper_touches + lower_touches) / 6)
        score += trendline_quality * 20
        
        # Compression quality (20 points)
        score += compression_quality * 20
        
        # Convergence quality (15 points)
        convergence_quality = max(0, 1 - compression_ratio)
        score += convergence_quality * 15
        
        # Symmetry quality (10 points) - slopes should be similar
        symmetry_quality = max(0, slope_ratio - 0.5) * 2
        score += symmetry_quality * 10
        
        # Timing quality (10 points)
        timing_bonus = {
            'ideal': 10,
            'acceptable': 6,
            'early': 4,
            'unknown': 5,
        }
        score += timing_bonus.get(timing_quality, 3)
        
        return score / 100
    
    # ==================== BREAKOUT DETECTION ====================
    
    def _check_breakout(
        self,
        current_price: float,
        current_idx: int,
        upper_line: dict,
        lower_line: dict,
    ) -> tuple[bool, str, int]:
        """Check for triangle breakout with confirmation criteria."""
        if not upper_line or not lower_line:
            return False, None, 0
        
        upper_price = self._get_price_at_index(upper_line, current_idx)
        lower_price = self._get_price_at_index(lower_line, current_idx)
        
        confirmations = 0
        direction = None
        
        if current_price > upper_price:
            direction = "up"
            confirmations += 1
            
            breakout_pct = (current_price - upper_price) / upper_price
            if breakout_pct >= self.breakout_percentage:
                confirmations += 1
        
        elif current_price < lower_price:
            direction = "down"
            confirmations += 1
            
            breakout_pct = (lower_price - current_price) / lower_price
            if breakout_pct >= self.breakout_percentage:
                confirmations += 1
        
        is_confirmed = confirmations >= self.confirmations_required
        
        return is_confirmed, direction, confirmations
    
    # ==================== MAIN DETECTION ====================
    
    def detect(
        self,
        swing_highs: List[dict],
        swing_lows: List[dict],
        candles: List[dict],
        current_index: int,
        current_price: float,
    ) -> List[ChartPattern]:
        """Detect symmetrical triangle patterns and return list of patterns."""
        self.patterns = []
        self._detect_symmetrical_triangles(swing_highs, swing_lows, candles, current_index, current_price)
        return self.patterns
    
    def _detect_symmetrical_triangles(
        self,
        swing_highs: List[dict],
        swing_lows: List[dict],
        candles: List[dict],
        current_index: int,
        current_price: float,
    ):
        """
        Detect Symmetrical Triangle patterns.
        
        Structure:
        - Declining resistance (progressively lower highs)
        - Rising support (progressively higher lows)
        - Neutral bias - can break either direction
        """
        if len(swing_highs) < self.min_highs or len(swing_lows) < self.min_lows:
            return
        
        # Get recent swings within max duration
        recent_highs = [h for h in swing_highs 
                        if current_index - h.get('index', 0) < self.max_triangle_duration][-4:]
        recent_lows = [l for l in swing_lows 
                       if current_index - l.get('index', 0) < self.max_triangle_duration][-4:]
        
        if len(recent_highs) < self.min_highs or len(recent_lows) < self.min_lows:
            return
        
        # Check duration
        first_idx = min(recent_highs[0].get('index', 0), recent_lows[0].get('index', 0))
        last_idx = max(recent_highs[-1].get('index', 0), recent_lows[-1].get('index', 0))
        duration = last_idx - first_idx
        
        if duration < self.min_triangle_duration:
            return
        
        # 1. Construct declining resistance from highs
        resistance = self._construct_trendline(recent_highs, expected_slope_direction='declining')
        if not resistance or resistance['slope'] >= 0:
            return
        
        # 2. Construct rising support from lows
        support = self._construct_trendline(recent_lows, expected_slope_direction='rising')
        if not support or support['slope'] <= 0:
            return
        
        # 3. Validate symmetry (slopes should be similar magnitude)
        resistance_slope_abs = abs(resistance['slope'])
        support_slope_abs = abs(support['slope'])
        
        if max(resistance_slope_abs, support_slope_abs) > 0:
            slope_ratio = min(resistance_slope_abs, support_slope_abs) / max(resistance_slope_abs, support_slope_abs)
        else:
            slope_ratio = 0
        
        if slope_ratio < self.max_slope_asymmetry:
            return
        
        # 4. Validate convergence
        is_converging, compression_ratio = self._validate_convergence(
            resistance, support, first_idx, last_idx
        )
        if not is_converging:
            return
        
        # 5. Calculate apex
        apex = self._calculate_apex(resistance, support)
        
        # 6. Validate apex timing
        is_timing_valid, timing_quality, progress = self._validate_apex_timing(
            current_index, first_idx, apex
        )
        if not is_timing_valid:
            return
        
        # 7. Validate compression
        is_compressing, compression_quality = self._validate_compression(recent_highs, recent_lows)
        
        # 8. Validate touches
        is_touch_valid, touch_ratio = self._validate_touches(
            recent_highs, recent_lows, resistance, support
        )
        
        # 9. Calculate quality score
        quality_score = self._calculate_quality_score(
            touch_ratio=touch_ratio,
            compression_quality=compression_quality,
            compression_ratio=compression_ratio,
            timing_quality=timing_quality,
            upper_touches=resistance.get('touches', 2),
            lower_touches=support.get('touches', 2),
            slope_ratio=slope_ratio,
        )
        
        if quality_score < 0.5:
            return
        
        # 10. Determine status and breakout
        resistance_price = self._get_price_at_index(resistance, current_index)
        support_price = self._get_price_at_index(support, current_index)
        triangle_height = self._get_price_at_index(resistance, first_idx) - self._get_price_at_index(support, first_idx)
        
        is_recent = (current_index - last_idx) < 10
        status = PatternStatus.FORMING if is_recent else PatternStatus.COMPLETE
        
        is_broken, break_direction, _ = self._check_breakout(
            current_price, current_index, resistance, support
        )
        if is_broken:
            status = PatternStatus.TRIGGERED
        
        # 11. Build pattern
        midpoint = (resistance_price + support_price) / 2
        target_price = None
        breakout_direction = None
        signal = "neutral"
        
        if break_direction == "up":
            target_price = current_price + triangle_height
            breakout_direction = "up"
            signal = "bullish"
        elif break_direction == "down":
            target_price = current_price - triangle_height
            breakout_direction = "down"
            signal = "bearish"
        
        points = []
        for h in recent_highs:
            points.append(PatternPoint(h.get('index', 0), h.get('timestamp', 0), h.get('price', 0), "peak"))
        for l in recent_lows:
            points.append(PatternPoint(l.get('index', 0), l.get('timestamp', 0), l.get('price', 0), "trough"))
        points.sort(key=lambda p: p.index)
        
        pattern = ChartPattern(
            id=f"symmetrical_triangle_{first_idx}",
            pattern_type=PatternType.SYMMETRICAL_TRIANGLE,
            status=status,
            signal=signal,
            points=points,
            start_index=first_idx,
            end_index=last_idx,
            start_timestamp=points[0].timestamp if points else 0,
            end_timestamp=points[-1].timestamp if points else 0,
            neckline_price=midpoint,
            neckline_slope=resistance['slope'],
            breakout_level=midpoint,
            breakout_direction=breakout_direction,
            target_price=target_price,
            pattern_height=triangle_height,
            validity_score=quality_score,
        )
        
        self.patterns.append(pattern)
