"""
Triangle Pattern Detector (Continuation Patterns)

Detects Ascending and Descending Triangle patterns with proper validation.
Note: Symmetrical Triangle is in neutral_patterns folder since it has no directional bias.

Ascending Triangle:
- Flat horizontal resistance (highs at similar level)
- Rising support (progressively higher lows)
- Bullish bias (typically breaks upward)

Descending Triangle:
- Declining resistance (progressively lower highs)
- Flat horizontal support (lows at similar level)
- Bearish bias (typically breaks downward)

Key Features:
- Trendline construction with touch-based scoring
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


class TriangleDetector:
    """Detects ascending and descending triangle patterns with comprehensive validation"""
    
    def __init__(
        self,
        # Trendline tolerances
        touch_tolerance: float = 0.02,  # 2% deviation counts as touch
        horizontal_tolerance: float = 0.02,  # 2% for flat lines
        # Pattern structure
        min_swings: int = 4,  # Min total swings (2 highs + 2 lows)
        min_highs: int = 2,
        min_lows: int = 2,
        min_triangle_height_pct: float = 0.03,  # 3% minimum height
        min_compression_ratio: float = 0.70,  # End gap / start gap < 0.7
        max_slope_asymmetry: float = 0.50,  # For symmetrical triangles
        # Timing parameters
        min_triangle_duration: int = 10,  # Minimum bars
        max_triangle_duration: int = 100,  # Maximum bars
        min_apex_progress: float = 0.30,  # 30% to apex minimum
        max_apex_progress: float = 0.80,  # 80% to apex maximum
        # Breakout requirements
        breakout_percentage: float = 0.02,  # 2% beyond trendline
        breakout_time_bars: int = 2,  # Bars sustained
        breakout_volume_multiplier: float = 1.5,  # Volume vs average
        confirmations_required: int = 2,  # Confirmations needed
    ):
        self.touch_tolerance = touch_tolerance
        self.horizontal_tolerance = horizontal_tolerance
        self.min_swings = min_swings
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
        self.breakout_volume_multiplier = breakout_volume_multiplier
        self.confirmations_required = confirmations_required
        self.patterns: List[ChartPattern] = []
    
    # ==================== TRENDLINE CONSTRUCTION ====================
    
    def _construct_horizontal_line(
        self,
        swings: List[dict],
        use_max: bool = True,
    ) -> dict:
        """
        Construct horizontal line from swing points.
        
        Args:
            swings: List of swing points
            use_max: True for resistance (use max), False for support (use min)
        
        Returns:
            Horizontal line dict with price, touches, and deviation info.
        """
        if len(swings) < 2:
            return None
        
        prices = [s.get('price', 0) for s in swings]
        avg_price = sum(prices) / len(prices)
        
        # Check if all swings are within tolerance of average
        max_deviation = 0.0
        valid_touches = 0
        
        for price in prices:
            if avg_price > 0:
                deviation = abs(price - avg_price) / avg_price
                max_deviation = max(max_deviation, deviation)
                
                if deviation <= self.horizontal_tolerance:
                    valid_touches += 1
            else:
                return None
        
        # Check if line is sufficiently flat
        if max_deviation > self.horizontal_tolerance * 1.5:
            return None  # Not flat enough
        
        # Use extreme value as the level
        level_price = max(prices) if use_max else min(prices)
        
        return {
            'price': level_price,
            'type': 'horizontal',
            'slope': 0,
            'intercept': level_price,
            'touches': valid_touches,
            'max_deviation': max_deviation,
            'start_idx': swings[0].get('index', 0),
            'end_idx': swings[-1].get('index', 0),
        }
    
    def _score_trendline(
        self,
        swings: List[dict],
        slope: float,
        intercept: float,
    ) -> float:
        """
        Score trendline based on touches and deviations.
        
        Formula: (touches * 15) - (avg_deviation * 100)
        """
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
        """
        Construct trendline from swing points using linear regression.
        
        Uses least-squares regression for proper line fitting instead of 
        simple 2-point calculation, reducing crooked/skewed lines.
        
        Args:
            swings: List of swing points
            expected_slope_direction: 'rising', 'declining', or 'any'
        
        Returns:
            Trendline dict with slope, intercept, touches, and score.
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
        
        # Validate slope direction
        if expected_slope_direction == 'rising' and slope <= 0:
            # For rising: try to find best upward-sloping line through subset
            # Filter to only include swing pairs that give positive slope
            best_line = self._find_best_directional_line(swings, 'rising')
            if best_line:
                return best_line
            return None
        elif expected_slope_direction == 'declining' and slope >= 0:
            # For declining: find best downward-sloping line
            best_line = self._find_best_directional_line(swings, 'declining')
            if best_line:
                return best_line
            return None
        
        # Calculate start and end points
        start_idx = min(xs)
        end_idx = max(xs)
        start_price = slope * start_idx + intercept
        end_price = slope * end_idx + intercept
        
        # Score this line
        score = self._score_trendline(swings, slope, intercept)
        touches = self._count_touches(swings, slope, intercept)
        
        return {
            'slope': slope,
            'intercept': intercept,
            'type': expected_slope_direction,
            'touches': touches,
            'score': score,
            'start_idx': start_idx,
            'end_idx': end_idx,
            'start_price': start_price,
            'end_price': end_price,
        }
    
    def _find_best_directional_line(
        self,
        swings: List[dict],
        direction: str,
    ) -> dict:
        """
        Find the best line with a specific slope direction when regression fails.
        Uses pairs of swings that satisfy the direction constraint.
        """
        if len(swings) < 2:
            return None
        
        best_line = None
        best_score = -float('inf')
        
        for i in range(len(swings)):
            for j in range(i + 1, len(swings)):
                x1, y1 = swings[i].get('index', 0), swings[i].get('price', 0)
                x2, y2 = swings[j].get('index', 0), swings[j].get('price', 0)
                
                if x2 == x1:
                    continue
                
                slope = (y2 - y1) / (x2 - x1)
                
                # Check direction constraint
                if direction == 'rising' and slope <= 0:
                    continue
                elif direction == 'declining' and slope >= 0:
                    continue
                
                intercept = y1 - slope * x1
                score = self._score_trendline(swings, slope, intercept)
                
                if score > best_score:
                    best_score = score
                    touches = self._count_touches(swings, slope, intercept)
                    best_line = {
                        'slope': slope,
                        'intercept': intercept,
                        'type': direction,
                        'touches': touches,
                        'score': score,
                        'start_idx': min(x1, x2),
                        'end_idx': max(x1, x2),
                        'start_price': min(y1, y2) if direction == 'rising' else max(y1, y2),
                        'end_price': max(y1, y2) if direction == 'rising' else min(y1, y2),
                    }
        
        return best_line
    
    # ==================== APEX CALCULATION ====================
    
    def _calculate_apex(
        self,
        upper_line: dict,
        lower_line: dict,
    ) -> dict:
        """
        Calculate intersection point of two trendlines (apex).
        
        Returns:
            Apex dict with index and price, or None if lines don't converge.
        """
        if not upper_line or not lower_line:
            return None
        
        slope_r = upper_line.get('slope', 0)
        slope_s = lower_line.get('slope', 0)
        intercept_r = upper_line.get('intercept', 0)
        intercept_s = lower_line.get('intercept', 0)
        
        # If slopes are equal, lines are parallel
        if abs(slope_r - slope_s) < 0.0001:
            return None
        
        # Calculate intersection
        apex_idx = (intercept_s - intercept_r) / (slope_r - slope_s)
        apex_price = slope_r * apex_idx + intercept_r
        
        return {
            'index': apex_idx,
            'price': apex_price,
        }
    
    def _get_price_at_index(
        self,
        line: dict,
        idx: int,
    ) -> float:
        """Get trendline price at a given index."""
        if not line:
            return 0.0
        
        if line.get('type') == 'horizontal':
            return line.get('price', 0)
        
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
        """
        Validate that trendlines are converging.
        
        Returns:
            (is_converging, compression_ratio)
        """
        if not upper_line or not lower_line:
            return False, 0.0
        
        # Calculate gap at start and end
        start_upper = self._get_price_at_index(upper_line, start_idx)
        start_lower = self._get_price_at_index(lower_line, start_idx)
        start_gap = start_upper - start_lower
        
        end_upper = self._get_price_at_index(upper_line, end_idx)
        end_lower = self._get_price_at_index(lower_line, end_idx)
        end_gap = end_upper - end_lower
        
        if start_gap <= 0:
            return False, 0.0
        
        # Compression ratio: end_gap / start_gap (should be < 0.7 for good triangle)
        compression_ratio = end_gap / start_gap
        
        # Gap should be decreasing
        is_converging = compression_ratio < self.min_compression_ratio
        
        return is_converging, compression_ratio
    
    def _validate_compression(
        self,
        highs: List[dict],
        lows: List[dict],
    ) -> tuple[bool, float]:
        """
        Validate decreasing volatility (each swing smaller than previous).
        
        Returns:
            (is_compressing, compression_quality)
        """
        if len(highs) < 2 or len(lows) < 2:
            return True, 0.5  # Too early to validate
        
        # Calculate swing sizes
        swing_sizes = []
        n = min(len(highs), len(lows))
        
        for i in range(n):
            high_price = highs[i].get('price', 0)
            low_price = lows[i].get('price', 0)
            swing_sizes.append(abs(high_price - low_price))
        
        if len(swing_sizes) < 2:
            return True, 0.5
        
        # Compare first half to second half
        mid_point = len(swing_sizes) // 2
        if mid_point == 0:
            mid_point = 1
        
        first_half_avg = sum(swing_sizes[:mid_point]) / mid_point
        second_half_avg = sum(swing_sizes[mid_point:]) / max(1, len(swing_sizes) - mid_point)
        
        if first_half_avg <= 0:
            return False, 0.0
        
        # Second half should be smaller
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
        """
        Validate that swings touch trendlines.
        
        Returns:
            (is_valid, touch_ratio)
        """
        if not upper_line or not lower_line:
            return False, 0.0
        
        total_swings = len(highs) + len(lows)
        if total_swings == 0:
            return False, 0.0
        
        valid_touches = 0
        
        # Check highs against upper line
        for high in highs:
            idx = high.get('index', 0)
            price = high.get('price', 0)
            expected = self._get_price_at_index(upper_line, idx)
            
            if expected > 0:
                deviation = abs(price - expected) / expected
                if deviation <= self.touch_tolerance:
                    valid_touches += 1
        
        # Check lows against lower line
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
        """
        Validate pattern is at appropriate distance from apex.
        
        Returns:
            (is_valid, timing_quality, progress_pct)
        """
        if not apex:
            return True, "unknown", 0.0
        
        apex_idx = apex['index']
        total_distance = apex_idx - start_idx
        
        if total_distance <= 0:
            return False, "invalid", 0.0
        
        current_distance = current_idx - start_idx
        progress_pct = current_distance / total_distance
        
        # Should be between 30-80% to apex
        if progress_pct < self.min_apex_progress:
            return True, "early", progress_pct
        
        if progress_pct > self.max_apex_progress:
            return False, "too_close_to_apex", progress_pct
        
        # Ideal: 50-75%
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
    ) -> float:
        """
        Calculate 0-1 quality score for triangle pattern.
        """
        score = 0.0
        
        # Touch quality (30 points)
        score += touch_ratio * 30
        
        # Trendline quality based on touches (25 points)
        trendline_quality = min(1.0, (upper_touches + lower_touches) / 6)
        score += trendline_quality * 25
        
        # Compression quality (20 points)
        score += compression_quality * 20
        
        # Convergence quality (15 points)
        convergence_quality = max(0, 1 - compression_ratio)
        score += convergence_quality * 15
        
        # Timing quality (10 points)
        timing_bonus = {
            'ideal': 10,
            'acceptable': 6,
            'early': 4,
            'unknown': 5,
            'too_close_to_apex': 0,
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
        breakout_start_idx: int = None,
    ) -> tuple[bool, str, int]:
        """
        Check for triangle breakout with confirmation criteria.
        
        Returns:
            (is_confirmed, direction, confirmations)
        """
        if not upper_line or not lower_line:
            return False, None, 0
        
        upper_price = self._get_price_at_index(upper_line, current_idx)
        lower_price = self._get_price_at_index(lower_line, current_idx)
        
        confirmations = 0
        direction = None
        
        # Check for upward breakout
        if current_price > upper_price:
            direction = "up"
            
            # Criterion 1: Price above resistance
            confirmations += 1
            
            # Criterion 2: Percentage breakout
            breakout_pct = (current_price - upper_price) / upper_price
            if breakout_pct >= self.breakout_percentage:
                confirmations += 1
            
            # Criterion 3: Time confirmation
            if breakout_start_idx and (current_idx - breakout_start_idx) >= self.breakout_time_bars:
                confirmations += 1
        
        # Check for downward breakout
        elif current_price < lower_price:
            direction = "down"
            
            # Criterion 1: Price below support
            confirmations += 1
            
            # Criterion 2: Percentage breakout
            breakout_pct = (lower_price - current_price) / lower_price
            if breakout_pct >= self.breakout_percentage:
                confirmations += 1
            
            # Criterion 3: Time confirmation
            if breakout_start_idx and (current_idx - breakout_start_idx) >= self.breakout_time_bars:
                confirmations += 1
        
        is_confirmed = confirmations >= self.confirmations_required
        
        return is_confirmed, direction, confirmations
    
    # ==================== INVALIDATION DETECTION ====================
    
    def _check_invalidation(
        self,
        highs: List[dict],
        lows: List[dict],
        upper_line: dict,
        lower_line: dict,
        current_price: float,
        current_idx: int,
        start_idx: int,
        apex: dict,
        pattern_type: str,
        status: str,
    ) -> tuple[bool, str]:
        """
        Check if triangle pattern is invalidated.
        
        Returns:
            (is_invalidated, reason)
        """
        # 1. Apex reached without breakout
        if apex and status == "forming":
            apex_idx = apex['index']
            if current_idx >= apex_idx * 0.95:
                return True, "reached_apex_without_break"
        
        # 2. Duration exceeded
        duration = current_idx - start_idx
        if duration > self.max_triangle_duration:
            return True, "pattern_too_long"
        
        # 3. Trendline invalidation (new swing doesn't fit)
        if pattern_type == 'ascending' and len(lows) >= 2:
            # Support should keep rising
            if lows[-1].get('price', 0) < lows[-2].get('price', 0):
                return True, "support_not_rising"
        
        if pattern_type == 'descending' and len(highs) >= 2:
            # Resistance should keep declining
            if highs[-1].get('price', 0) > highs[-2].get('price', 0):
                return True, "resistance_not_declining"
        
        # 4. Broke wrong trendline during formation
        if status == "forming":
            upper_price = self._get_price_at_index(upper_line, current_idx)
            lower_price = self._get_price_at_index(lower_line, current_idx)
            
            if pattern_type == 'ascending':
                # Support should hold
                if lower_price > 0 and current_price < lower_price * 0.98:
                    return True, "support_broken_during_formation"
            
            if pattern_type == 'descending':
                # Resistance should hold
                if upper_price > 0 and current_price > upper_price * 1.02:
                    return True, "resistance_broken_during_formation"
        
        # 5. Expansion instead of compression (volatility expanding)
        if len(highs) >= 3 and len(lows) >= 3:
            recent_swing = abs(highs[-1].get('price', 0) - lows[-1].get('price', 0))
            early_swing = abs(highs[0].get('price', 0) - lows[0].get('price', 0))
            
            if early_swing > 0 and recent_swing > early_swing * 1.1:
                return True, "volatility_expanding"
        
        return False, ""
    
    # ==================== TARGET CALCULATION ====================
    
    def _calculate_targets(
        self,
        triangle_height: float,
        breakout_price: float,
        breakout_direction: str,
        apex: dict = None,
    ) -> dict:
        """
        Calculate price targets using measured move.
        
        Returns:
            Dict with conservative, primary, and extended targets.
        """
        targets = {}
        
        if breakout_direction == "up":
            targets['conservative'] = breakout_price + (triangle_height * 0.5)
            targets['primary'] = breakout_price + triangle_height
            targets['extended'] = breakout_price + (triangle_height * 1.5)
        else:  # down
            targets['conservative'] = breakout_price - (triangle_height * 0.5)
            targets['primary'] = breakout_price - triangle_height
            targets['extended'] = breakout_price - (triangle_height * 1.5)
        
        # Alternative apex-based target
        if apex and breakout_price > 0:
            apex_price = apex.get('price', 0)
            apex_distance = abs(breakout_price - apex_price)
            
            if breakout_direction == "up":
                targets['apex_based'] = breakout_price + apex_distance
            else:
                targets['apex_based'] = breakout_price - apex_distance
        
        targets['triangle_height'] = triangle_height
        targets['breakout_price'] = breakout_price
        
        return targets
    
    # ==================== MAIN DETECTION METHODS ====================
    
    def detect(
        self,
        swing_highs: List[dict],
        swing_lows: List[dict],
        candles: List[dict],
        current_index: int,
        current_price: float,
    ) -> List[ChartPattern]:
        """Detect ascending and descending triangle patterns and return list of patterns."""
        self.patterns = []
        self._detect_ascending_triangles(swing_highs, swing_lows, candles, current_index, current_price)
        self._detect_descending_triangles(swing_highs, swing_lows, candles, current_index, current_price)
        return self.patterns
    
    def _detect_ascending_triangles(
        self,
        swing_highs: List[dict],
        swing_lows: List[dict],
        candles: List[dict],
        current_index: int,
        current_price: float,
    ):
        """
        Detect Ascending Triangle patterns.
        
        Structure:
        - Flat horizontal resistance (highs at similar level)
        - Rising support (progressively higher lows)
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
        
        # 1. Construct horizontal resistance from highs
        resistance = self._construct_horizontal_line(recent_highs, use_max=True)
        if not resistance:
            return
        
        # 2. Construct rising support from lows
        support = self._construct_trendline(recent_lows, expected_slope_direction='rising')
        if not support:
            return
        if support['slope'] <= 0:
            return
        
        # 3. Validate convergence
        is_converging, compression_ratio = self._validate_convergence(
            resistance, support, first_idx, last_idx
        )
        if not is_converging:
            return
        
        # 4. Calculate apex
        apex = self._calculate_apex(resistance, support)
        
        # 5. Validate apex timing
        is_timing_valid, timing_quality, progress = self._validate_apex_timing(
            current_index, first_idx, apex
        )
        if not is_timing_valid:
            return
        
        # 6. Validate compression
        is_compressing, compression_quality = self._validate_compression(recent_highs, recent_lows)
        
        # 7. Validate touches
        is_touch_valid, touch_ratio = self._validate_touches(
            recent_highs, recent_lows, resistance, support
        )
        
        # 8. Calculate quality score
        quality_score = self._calculate_quality_score(
            touch_ratio=touch_ratio,
            compression_quality=compression_quality,
            compression_ratio=compression_ratio,
            timing_quality=timing_quality,
            upper_touches=resistance.get('touches', 2),
            lower_touches=support.get('touches', 2),
        )
        
        if quality_score < 0.5:
            return
        
        # 9. Determine status and breakout
        resistance_price = resistance['price']
        support_price = self._get_price_at_index(support, current_index)
        triangle_height = resistance_price - self._get_price_at_index(support, first_idx)
        
        is_recent = (current_index - last_idx) < 10
        status = PatternStatus.FORMING if is_recent else PatternStatus.COMPLETE
        
        # Check for breakout
        is_broken, break_direction, _ = self._check_breakout(
            current_price, current_index, resistance, support
        )
        if is_broken and break_direction == "up":
            status = PatternStatus.TRIGGERED
        
        # 10. Build pattern
        target_price = resistance_price + triangle_height
        
        points = []
        for h in recent_highs:
            points.append(PatternPoint(h.get('index', 0), h.get('timestamp', 0), h.get('price', 0), "peak"))
        for l in recent_lows:
            points.append(PatternPoint(l.get('index', 0), l.get('timestamp', 0), l.get('price', 0), "trough"))
        points.sort(key=lambda p: p.index)
        
        pattern = ChartPattern(
            id=f"ascending_triangle_{first_idx}",
            pattern_type=PatternType.ASCENDING_TRIANGLE,
            status=status,
            signal="bullish",
            points=points,
            start_index=first_idx,
            end_index=last_idx,
            start_timestamp=recent_highs[0].get('timestamp', 0),
            end_timestamp=recent_highs[-1].get('timestamp', 0),
            neckline_price=resistance_price,
            neckline_slope=0,
            breakout_level=resistance_price,
            breakout_direction="up",
            target_price=target_price,
            pattern_height=triangle_height,
            validity_score=quality_score,
        )
        
        self.patterns.append(pattern)
    
    def _detect_descending_triangles(
        self,
        swing_highs: List[dict],
        swing_lows: List[dict],
        candles: List[dict],
        current_index: int,
        current_price: float,
    ):
        """
        Detect Descending Triangle patterns.
        
        Structure:
        - Declining resistance (progressively lower highs)
        - Flat horizontal support (lows at similar level)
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
        if not resistance:
            return
        if resistance['slope'] >= 0:
            return
        
        # 2. Construct horizontal support from lows
        support = self._construct_horizontal_line(recent_lows, use_max=False)
        if not support:
            return
        
        # 3. Validate convergence
        is_converging, compression_ratio = self._validate_convergence(
            resistance, support, first_idx, last_idx
        )
        if not is_converging:
            return
        
        # 4. Calculate apex
        apex = self._calculate_apex(resistance, support)
        
        # 5. Validate apex timing
        is_timing_valid, timing_quality, progress = self._validate_apex_timing(
            current_index, first_idx, apex
        )
        if not is_timing_valid:
            return
        
        # 6. Validate compression
        is_compressing, compression_quality = self._validate_compression(recent_highs, recent_lows)
        
        # 7. Validate touches
        is_touch_valid, touch_ratio = self._validate_touches(
            recent_highs, recent_lows, resistance, support
        )
        
        # 8. Calculate quality score
        quality_score = self._calculate_quality_score(
            touch_ratio=touch_ratio,
            compression_quality=compression_quality,
            compression_ratio=compression_ratio,
            timing_quality=timing_quality,
            upper_touches=resistance.get('touches', 2),
            lower_touches=support.get('touches', 2),
        )
        
        if quality_score < 0.5:
            return
        
        # 9. Determine status and breakout
        support_price = support['price']
        resistance_price = self._get_price_at_index(resistance, current_index)
        triangle_height = self._get_price_at_index(resistance, first_idx) - support_price
        
        is_recent = (current_index - last_idx) < 10
        status = PatternStatus.FORMING if is_recent else PatternStatus.COMPLETE
        
        # Check for breakout
        is_broken, break_direction, _ = self._check_breakout(
            current_price, current_index, resistance, support
        )
        if is_broken and break_direction == "down":
            status = PatternStatus.TRIGGERED
        
        # 10. Build pattern
        target_price = support_price - triangle_height
        
        points = []
        for h in recent_highs:
            points.append(PatternPoint(h.get('index', 0), h.get('timestamp', 0), h.get('price', 0), "peak"))
        for l in recent_lows:
            points.append(PatternPoint(l.get('index', 0), l.get('timestamp', 0), l.get('price', 0), "trough"))
        points.sort(key=lambda p: p.index)
        
        pattern = ChartPattern(
            id=f"descending_triangle_{first_idx}",
            pattern_type=PatternType.DESCENDING_TRIANGLE,
            status=status,
            signal="bearish",
            points=points,
            start_index=first_idx,
            end_index=last_idx,
            start_timestamp=recent_lows[0].get('timestamp', 0),
            end_timestamp=recent_lows[-1].get('timestamp', 0),
            neckline_price=support_price,
            neckline_slope=0,
            breakout_level=support_price,
            breakout_direction="down",
            target_price=target_price,
            pattern_height=triangle_height,
            validity_score=quality_score,
        )
        
        self.patterns.append(pattern)
