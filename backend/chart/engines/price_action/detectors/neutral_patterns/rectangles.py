"""
Rectangle Pattern Detector (Neutral Patterns)

Detects Rectangle/Range patterns where price oscillates between
flat support and resistance levels.

Rectangle:
- Flat horizontal resistance (highs at similar level)
- Flat horizontal support (lows at similar level)
- Neutral bias (can break either direction)
- Often continuation patterns but direction uncertain until breakout

Key Features:
- Horizontal line detection with tolerance
- Touch-based quality scoring
- Range validation (not too narrow/wide)
- Multi-criteria breakout confirmation
- Measured move target calculation
"""

from typing import List
from ..pattern_schemas import (
    PatternType, PatternStatus, PatternPoint, ChartPattern
)


class RectangleDetector:
    """Detects rectangle/range patterns with comprehensive validation"""
    
    def __init__(
        self,
        # Tolerance levels
        horizontal_tolerance: float = 0.02,  # 2% for flat line detection
        touch_tolerance: float = 0.015,  # 1.5% counts as touch
        # Pattern requirements
        min_highs: int = 2,
        min_lows: int = 2,
        min_range_pct: float = 0.02,  # 2% minimum range height
        max_range_pct: float = 0.15,  # 15% maximum range height
        # Timing parameters
        min_rectangle_duration: int = 10,  # Minimum bars
        max_rectangle_duration: int = 100,  # Maximum bars
        # Breakout requirements
        breakout_percentage: float = 0.02,  # 2% beyond level
        confirmations_required: int = 2,
    ):
        self.horizontal_tolerance = horizontal_tolerance
        self.touch_tolerance = touch_tolerance
        self.min_highs = min_highs
        self.min_lows = min_lows
        self.min_range_pct = min_range_pct
        self.max_range_pct = max_range_pct
        self.min_rectangle_duration = min_rectangle_duration
        self.max_rectangle_duration = max_rectangle_duration
        self.breakout_percentage = breakout_percentage
        self.confirmations_required = confirmations_required
        self.patterns: List[ChartPattern] = []
    
    # ==================== HORIZONTAL LINE DETECTION ====================
    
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
            Horizontal line dict with price, touches, and quality metrics.
        """
        if len(swings) < 2:
            return None
        
        prices = [s.get('price', 0) for s in swings]
        avg_price = sum(prices) / len(prices)
        
        if avg_price <= 0:
            return None
        
        # Check if all swings are within tolerance of average
        max_deviation = 0.0
        valid_touches = 0
        
        for price in prices:
            deviation = abs(price - avg_price) / avg_price
            max_deviation = max(max_deviation, deviation)
            
            if deviation <= self.touch_tolerance:
                valid_touches += 1
        
        # Check if line is sufficiently flat
        if max_deviation > self.horizontal_tolerance * 1.5:
            return None
        
        # Use extreme value as the level
        level_price = max(prices) if use_max else min(prices)
        
        return {
            'price': level_price,
            'avg_price': avg_price,
            'type': 'horizontal',
            'touches': valid_touches,
            'max_deviation': max_deviation,
            'start_idx': swings[0].get('index', 0),
            'end_idx': swings[-1].get('index', 0),
        }
    
    def _count_touches(
        self,
        swings: List[dict],
        level_price: float,
    ) -> int:
        """Count how many swings touch the horizontal level."""
        if level_price <= 0:
            return 0
        
        touches = 0
        for swing in swings:
            price = swing.get('price', 0)
            deviation = abs(price - level_price) / level_price
            if deviation <= self.touch_tolerance:
                touches += 1
        
        return touches
    
    # ==================== VALIDATION METHODS ====================
    
    def _validate_range_height(
        self,
        resistance_price: float,
        support_price: float,
        current_price: float,
    ) -> tuple[bool, float]:
        """
        Validate that range height is appropriate.
        
        Returns:
            (is_valid, range_percentage)
        """
        if support_price <= 0 or current_price <= 0:
            return False, 0.0
        
        range_height = resistance_price - support_price
        range_pct = range_height / support_price
        
        if range_pct < self.min_range_pct:
            return False, range_pct  # Too narrow
        
        if range_pct > self.max_range_pct:
            return False, range_pct  # Too wide
        
        return True, range_pct
    
    def _validate_duration(
        self,
        start_idx: int,
        end_idx: int,
    ) -> tuple[bool, int]:
        """Validate pattern duration is appropriate."""
        duration = end_idx - start_idx
        
        if duration < self.min_rectangle_duration:
            return False, duration
        
        if duration > self.max_rectangle_duration:
            return False, duration
        
        return True, duration
    
    def _calculate_quality_score(
        self,
        resistance_touches: int,
        support_touches: int,
        resistance_deviation: float,
        support_deviation: float,
        range_pct: float,
        duration: int,
    ) -> float:
        """
        Calculate 0-1 quality score for rectangle pattern.
        """
        score = 0.0
        
        # Touch quality (40 points)
        total_touches = resistance_touches + support_touches
        touch_quality = min(1.0, total_touches / 6)
        score += touch_quality * 40
        
        # Line flatness (30 points)
        avg_deviation = (resistance_deviation + support_deviation) / 2
        flatness_quality = max(0, 1 - (avg_deviation / self.horizontal_tolerance))
        score += flatness_quality * 30
        
        # Range quality - prefer middle of acceptable range (20 points)
        ideal_range = (self.min_range_pct + self.max_range_pct) / 2
        range_diff = abs(range_pct - ideal_range)
        range_quality = max(0, 1 - (range_diff / ideal_range))
        score += range_quality * 20
        
        # Duration quality - prefer longer patterns (10 points)
        duration_quality = min(1.0, duration / 50)
        score += duration_quality * 10
        
        return score / 100
    
    # ==================== BREAKOUT DETECTION ====================
    
    def _check_breakout(
        self,
        current_price: float,
        resistance_price: float,
        support_price: float,
    ) -> tuple[bool, str, int]:
        """
        Check for rectangle breakout.
        
        Returns:
            (is_confirmed, direction, confirmations)
        """
        confirmations = 0
        direction = None
        
        # Check for upward breakout (above resistance)
        if current_price > resistance_price:
            direction = "up"
            confirmations += 1
            
            breakout_pct = (current_price - resistance_price) / resistance_price
            if breakout_pct >= self.breakout_percentage:
                confirmations += 1
        
        # Check for downward breakout (below support)
        elif current_price < support_price:
            direction = "down"
            confirmations += 1
            
            breakout_pct = (support_price - current_price) / support_price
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
        """
        Detect Rectangle/Range patterns.
        
        Structure:
        - Flat horizontal resistance (highs at similar level)
        - Flat horizontal support (lows at similar level)
        - Neutral bias - can break either direction
        """
        if len(swing_highs) < self.min_highs or len(swing_lows) < self.min_lows:
            return
        
        # Get recent swings within max duration
        recent_highs = [h for h in swing_highs 
                        if current_index - h.get('index', 0) < self.max_rectangle_duration][-4:]
        recent_lows = [l for l in swing_lows 
                       if current_index - l.get('index', 0) < self.max_rectangle_duration][-4:]
        
        if len(recent_highs) < self.min_highs or len(recent_lows) < self.min_lows:
            return
        
        # 1. Construct horizontal resistance from highs
        resistance = self._construct_horizontal_line(recent_highs, use_max=True)
        if not resistance:
            return
        
        # 2. Construct horizontal support from lows
        support = self._construct_horizontal_line(recent_lows, use_max=False)
        if not support:
            return
        
        resistance_price = resistance['price']
        support_price = support['price']
        
        # 3. Validate range height
        is_valid_range, range_pct = self._validate_range_height(
            resistance_price, support_price, current_price
        )
        if not is_valid_range:
            return
        
        # 4. Validate duration
        first_idx = min(recent_highs[0].get('index', 0), recent_lows[0].get('index', 0))
        last_idx = max(recent_highs[-1].get('index', 0), recent_lows[-1].get('index', 0))
        
        is_valid_duration, duration = self._validate_duration(first_idx, last_idx)
        if not is_valid_duration:
            return
        
        # 5. Calculate quality score
        quality_score = self._calculate_quality_score(
            resistance_touches=resistance['touches'],
            support_touches=support['touches'],
            resistance_deviation=resistance['max_deviation'],
            support_deviation=support['max_deviation'],
            range_pct=range_pct,
            duration=duration,
        )
        
        if quality_score < 0.5:
            return
        
        # 6. Determine status and breakout
        pattern_height = resistance_price - support_price
        
        is_recent = (current_index - last_idx) < 10
        status = PatternStatus.FORMING if is_recent else PatternStatus.COMPLETE
        
        is_broken, break_direction, _ = self._check_breakout(
            current_price, resistance_price, support_price
        )
        if is_broken:
            status = PatternStatus.TRIGGERED
        
        # 7. Build pattern
        midpoint = (resistance_price + support_price) / 2
        target_price = None
        breakout_direction = None
        signal = "neutral"
        
        if break_direction == "up":
            target_price = resistance_price + pattern_height
            breakout_direction = "up"
            signal = "bullish"
        elif break_direction == "down":
            target_price = support_price - pattern_height
            breakout_direction = "down"
            signal = "bearish"
        
        points = []
        for h in recent_highs:
            points.append(PatternPoint(h.get('index', 0), h.get('timestamp', 0), h.get('price', 0), "peak"))
        for l in recent_lows:
            points.append(PatternPoint(l.get('index', 0), l.get('timestamp', 0), l.get('price', 0), "trough"))
        points.sort(key=lambda p: p.index)
        
        pattern = ChartPattern(
            id=f"rectangle_{first_idx}",
            pattern_type=PatternType.RECTANGLE,
            status=status,
            signal=signal,
            points=points,
            start_index=first_idx,
            end_index=last_idx,
            start_timestamp=points[0].timestamp if points else 0,
            end_timestamp=points[-1].timestamp if points else 0,
            neckline_price=midpoint,
            neckline_slope=0,
            breakout_level=resistance_price if break_direction == "up" else support_price,
            breakout_direction=breakout_direction,
            target_price=target_price,
            pattern_height=pattern_height,
            validity_score=quality_score,
        )
        
        self.patterns.append(pattern)
