"""Trendline Pattern Detector - Unified pattern detection using trendlines.

Detects chart patterns by analyzing support/resistance trendline angles:
- Rising Wedge: Both lines ascending, converging
- Falling Wedge: Both lines descending, converging
- Ascending Triangle: Rising support, flat resistance
- Descending Triangle: Flat support, falling resistance
- Symmetrical Triangle: Rising support, falling resistance, converging
- Rectangle/Range: Both lines flat

Uses existing TrendlineDetector for line detection, then classifies based on geometry.
"""

from dataclasses import dataclass, field
from typing import List, Optional, Tuple
from enum import Enum

from backend.chart.engines.price_action.detectors.trendline_detector import (
    TrendlineDetector, Trendline, Channel, TrendlineType
)
from backend.chart.engines.price_action.detectors.pattern_schemas import (
    PatternType, PatternStatus, PatternPoint, ChartPattern
)


class TrendlinePatternType(str, Enum):
    """Pattern types detected from trendline analysis."""
    RISING_WEDGE = "rising_wedge"
    FALLING_WEDGE = "falling_wedge"
    ASCENDING_TRIANGLE = "ascending_triangle"
    DESCENDING_TRIANGLE = "descending_triangle"
    SYMMETRICAL_TRIANGLE = "symmetrical_triangle"
    PENNANT = "pennant"
    RECTANGLE = "rectangle"
    ASCENDING_CHANNEL = "ascending_channel"
    DESCENDING_CHANNEL = "descending_channel"
    HORIZONTAL_CHANNEL = "horizontal_channel"


@dataclass
class TrendlinePattern:
    """A detected pattern formed by support and resistance trendlines."""
    pattern_type: TrendlinePatternType
    
    # Component trendlines
    support_line: Trendline
    resistance_line: Trendline
    
    # Angles
    support_angle: float    # Degrees
    resistance_angle: float # Degrees
    
    # Convergence
    is_converging: bool = False
    apex_index: Optional[int] = None  # Where lines would meet
    apex_price: Optional[float] = None
    
    # Compression
    start_width: float = 0.0
    current_width: float = 0.0
    compression_ratio: float = 1.0  # current/start (< 1 = compressing)
    
    # Quality and timing
    quality_score: float = 0.0  # 0-1
    pattern_age_bars: int = 0
    
    # Prior trend context (crucial for trading implications)
    prior_trend: str = "neutral"  # "bullish", "bearish", "neutral"
    pattern_role: str = "unknown"  # "continuation", "reversal", "consolidation"
    
    # Bias (expected breakout direction)
    bias: str = "neutral"  # "bullish", "bearish", "neutral"
    
    # Status
    is_active: bool = True
    is_broken: bool = False
    breakout_direction: Optional[str] = None  # "up" or "down"


class TrendlinePatternDetector:
    """Detect chart patterns by analyzing trendline geometry."""
    
    def __init__(
        self,
        flat_angle_threshold: float = 5.0,  # Degrees - below this is "flat"
        min_convergence_angle: float = 10.0,  # Min difference for convergence
        min_compression_ratio: float = 0.8,  # Must compress to at least 80%
        min_pattern_bars: int = 10,  # Minimum pattern duration
    ):
        self.flat_angle_threshold = flat_angle_threshold
        self.min_convergence_angle = min_convergence_angle
        self.min_compression_ratio = min_compression_ratio
        self.min_pattern_bars = min_pattern_bars
        
        # Use existing trendline detector
        self.trendline_detector = TrendlineDetector()
    
    def detect(
        self,
        swings: List[dict],
        candles: List[dict],
        current_price: float = None,
    ) -> List[TrendlinePattern]:
        """Detect patterns from swing points.
        
        Args:
            swings: Swing points with index, price, kind, label
            candles: Candle data
            current_price: Current market price
            
        Returns:
            List of detected TrendlinePattern
        """
        if not swings or not candles:
            return []
        
        if current_price is None:
            current_price = candles[-1].get('close', candles[-1].close if hasattr(candles[-1], 'close') else 0)
        
        # Get trendlines and channels from existing detector
        trendlines, channels = self.trendline_detector.detect(
            swings, candles, current_price
        )
        
        patterns = []
        
        # Classify each channel as a pattern
        for channel in channels:
            pattern = self._classify_channel(channel, candles)
            if pattern:
                patterns.append(pattern)
        
        # Also look for patterns from independent trendlines
        # (support and resistance that aren't paired as a channel)
        additional = self._find_unpaired_patterns(trendlines, candles, current_price)
        patterns.extend(additional)
        
        return patterns
    
    def _classify_channel(self, channel: Channel, candles: List[dict]) -> Optional[TrendlinePattern]:
        """Classify a channel as a specific pattern type."""
        support = channel.support_line
        resistance = channel.resistance_line
        
        s_angle = support.angle_degrees
        r_angle = resistance.angle_degrees
        
        # Determine if lines are converging
        is_converging, apex_idx, apex_price = self._check_convergence(support, resistance)
        
        # Calculate compression
        start_width, current_width, compression_ratio = self._calculate_compression(
            support, resistance, candles
        )
        
        # Classify pattern
        pattern_type, bias = self._classify_by_angles(
            s_angle, r_angle, is_converging, compression_ratio
        )
        
        if pattern_type is None:
            return None
        
        # Calculate quality score
        quality = self._calculate_quality(
            support, resistance, is_converging, compression_ratio
        )
        
        # Pattern age
        pattern_age = max(support.current_index - support.start_index,
                          resistance.current_index - resistance.start_index)
        
        if pattern_age < self.min_pattern_bars:
            return None
        
        # === Detect prior trend context ===
        pattern_start_idx = min(support.start_index, resistance.start_index)
        prior_trend = self._detect_prior_trend(candles, pattern_start_idx)
        
        # === Determine pattern role (continuation vs reversal) ===
        pattern_role = self._determine_pattern_role(pattern_type, prior_trend, bias)
        
        return TrendlinePattern(
            pattern_type=pattern_type,
            support_line=support,
            resistance_line=resistance,
            support_angle=round(s_angle, 2),
            resistance_angle=round(r_angle, 2),
            is_converging=is_converging,
            apex_index=apex_idx,
            apex_price=apex_price,
            start_width=round(start_width, 4),
            current_width=round(current_width, 4),
            compression_ratio=round(compression_ratio, 3),
            quality_score=round(quality, 3),
            pattern_age_bars=pattern_age,
            prior_trend=prior_trend,
            pattern_role=pattern_role,
            bias=bias,
            is_active=not (support.is_broken and resistance.is_broken),
            is_broken=support.is_broken or resistance.is_broken,
        )
    
    def _classify_by_angles(
        self,
        s_angle: float,
        r_angle: float,
        is_converging: bool,
        compression_ratio: float,
    ) -> Tuple[Optional[TrendlinePatternType], str]:
        """Classify pattern based on trendline angles.
        
        Returns:
            (pattern_type, bias)
        """
        s_flat = abs(s_angle) < self.flat_angle_threshold
        r_flat = abs(r_angle) < self.flat_angle_threshold
        s_up = s_angle > self.flat_angle_threshold
        s_down = s_angle < -self.flat_angle_threshold
        r_up = r_angle > self.flat_angle_threshold
        r_down = r_angle < -self.flat_angle_threshold
        
        # Both flat = Rectangle/Horizontal Channel
        if s_flat and r_flat:
            return TrendlinePatternType.RECTANGLE, "neutral"
        
        # Both up = Rising Wedge or Ascending Channel
        if s_up and r_up:
            if is_converging and compression_ratio < self.min_compression_ratio:
                return TrendlinePatternType.RISING_WEDGE, "bearish"
            else:
                return TrendlinePatternType.ASCENDING_CHANNEL, "bullish"
        
        # Both down = Falling Wedge or Descending Channel
        if s_down and r_down:
            if is_converging and compression_ratio < self.min_compression_ratio:
                return TrendlinePatternType.FALLING_WEDGE, "bullish"
            else:
                return TrendlinePatternType.DESCENDING_CHANNEL, "bearish"
        
        # Rising support + flat resistance = Ascending Triangle
        if s_up and r_flat:
            if is_converging:
                return TrendlinePatternType.ASCENDING_TRIANGLE, "bullish"
        
        # Flat support + falling resistance = Descending Triangle
        if s_flat and r_down:
            if is_converging:
                return TrendlinePatternType.DESCENDING_TRIANGLE, "bearish"
        
        # Rising support + falling resistance = Symmetrical Triangle (or Pennant)
        if s_up and r_down:
            if is_converging:
                # Pennant is a short-duration symmetrical triangle
                if compression_ratio < 0.5:  # Very compressed
                    return TrendlinePatternType.PENNANT, "neutral"
                return TrendlinePatternType.SYMMETRICAL_TRIANGLE, "neutral"
        
        return None, "neutral"
    
    def _check_convergence(
        self,
        support: Trendline,
        resistance: Trendline,
    ) -> Tuple[bool, Optional[int], Optional[float]]:
        """Check if trendlines are converging and find apex.
        
        Returns:
            (is_converging, apex_index, apex_price)
        """
        # Lines converge if they have opposite relative slopes
        # Support rising + resistance falling = converging
        # Both rising but resistance faster = converging
        # Both falling but support faster = converging
        
        slope_diff = resistance.slope - support.slope
        
        # For convergence, resistance slope must be less than support slope
        # (lines getting closer together)
        if slope_diff >= 0:
            # Parallel or diverging
            return False, None, None
        
        # Calculate apex (where lines would meet)
        # support: y = support.start_price + support.slope * (x - support.start_index)
        # resistance: y = resistance.start_price + resistance.slope * (x - resistance.start_index)
        
        # Solve for x where they're equal
        # s.start_price + s.slope*(x - s.start_idx) = r.start_price + r.slope*(x - r.start_idx)
        
        s_intercept = support.start_price - support.slope * support.start_index
        r_intercept = resistance.start_price - resistance.slope * resistance.start_index
        
        if abs(support.slope - resistance.slope) < 0.0001:
            return False, None, None
        
        apex_idx = int((r_intercept - s_intercept) / (support.slope - resistance.slope))
        apex_price = s_intercept + support.slope * apex_idx
        
        # Must converge in the future
        if apex_idx <= max(support.current_index, resistance.current_index):
            return False, None, None
        
        return True, apex_idx, round(apex_price, 4)
    
    def _calculate_compression(
        self,
        support: Trendline,
        resistance: Trendline,
        candles: List[dict],
    ) -> Tuple[float, float, float]:
        """Calculate channel compression (width reduction).
        
        Returns:
            (start_width, current_width, compression_ratio)
        """
        start_idx = max(support.start_index, resistance.start_index)
        current_idx = min(support.current_index, resistance.current_index)
        
        # Width at start
        s_start = support.start_price
        r_start = resistance.start_price
        start_width = abs(r_start - s_start)
        
        # Width at current
        current_width = abs(resistance.current_price - support.current_price)
        
        if start_width == 0:
            return 0, 0, 1.0
        
        compression_ratio = current_width / start_width
        
        return start_width, current_width, compression_ratio
    
    def _calculate_quality(
        self,
        support: Trendline,
        resistance: Trendline,
        is_converging: bool,
        compression_ratio: float,
    ) -> float:
        """Calculate pattern quality score (0-1)."""
        quality = 0.0
        
        # Touch points (more = better)
        total_touches = support.touch_count + resistance.touch_count
        touch_score = min(1.0, total_touches / 6)  # 6+ touches = max
        quality += touch_score * 0.3
        
        # Validity scores from trendlines
        validity = (support.validity_score + resistance.validity_score) / 2
        quality += validity * 0.3
        
        # Convergence bonus
        if is_converging:
            quality += 0.2
        
        # Compression (more compressed = better for triangles/wedges)
        if compression_ratio < 1.0:
            compression_score = 1.0 - compression_ratio  # 0.6 ratio = 0.4 score
            quality += compression_score * 0.2
        
        return min(1.0, quality)
    
    def _detect_prior_trend(self, candles: List[dict], pattern_start_idx: int) -> str:
        """Detect the trend direction before the pattern started.
        
        Looks at price movement leading into the pattern to determine
        if market came from bullish or bearish move.
        
        Args:
            candles: Candle data
            pattern_start_idx: Index where pattern started
            
        Returns:
            "bullish", "bearish", or "neutral"
        """
        if pattern_start_idx < 20 or not candles:
            return "neutral"
        
        # Look at 20-50 candles before pattern started
        lookback = min(50, pattern_start_idx)
        lookback_start = pattern_start_idx - lookback
        
        # Get prices
        start_price = candles[lookback_start].get('close', 
                       candles[lookback_start].close if hasattr(candles[lookback_start], 'close') else 0)
        end_price = candles[pattern_start_idx].get('close',
                    candles[pattern_start_idx].close if hasattr(candles[pattern_start_idx], 'close') else 0)
        
        if start_price == 0:
            return "neutral"
        
        # Calculate percentage change
        pct_change = (end_price - start_price) / start_price * 100
        
        # Threshold for trend determination (5% move = meaningful trend)
        if pct_change > 5.0:
            return "bullish"
        elif pct_change < -5.0:
            return "bearish"
        else:
            return "neutral"
    
    def _determine_pattern_role(
        self,
        pattern_type: TrendlinePatternType,
        prior_trend: str,
        bias: str,
    ) -> str:
        """Determine if pattern is continuation or reversal based on context.
        
        Key rules:
        - Rising Wedge after bull run = REVERSAL (bearish)
        - Rising Wedge after bear run = CONTINUATION of corrective move
        - Falling Wedge after bear run = REVERSAL (bullish)
        - Falling Wedge after bull run = CONTINUATION of corrective move
        - Symmetrical Triangle = depends on prior trend (usually continuation)
        - Rectangle = consolidation (neutral)
        
        Args:
            pattern_type: The detected pattern type
            prior_trend: "bullish", "bearish", or "neutral"
            bias: Pattern's inherent bias
            
        Returns:
            "continuation", "reversal", or "consolidation"
        """
        # Rectangles and horizontal channels are consolidation
        if pattern_type in [TrendlinePatternType.RECTANGLE, 
                            TrendlinePatternType.HORIZONTAL_CHANNEL]:
            return "consolidation"
        
        # Rising Wedge
        if pattern_type == TrendlinePatternType.RISING_WEDGE:
            if prior_trend == "bullish":
                return "reversal"  # Bearish reversal after bull run
            elif prior_trend == "bearish":
                return "continuation"  # Corrective rally, will continue down
            return "reversal"  # Default bearish bias
        
        # Falling Wedge
        if pattern_type == TrendlinePatternType.FALLING_WEDGE:
            if prior_trend == "bearish":
                return "reversal"  # Bullish reversal after bear run
            elif prior_trend == "bullish":
                return "continuation"  # Corrective dip, will continue up
            return "reversal"  # Default bullish bias
        
        # Ascending Triangle (bullish bias)
        if pattern_type == TrendlinePatternType.ASCENDING_TRIANGLE:
            if prior_trend == "bullish":
                return "continuation"  # Bull flag variant
            return "reversal"  # Accumulation after drop
        
        # Descending Triangle (bearish bias)
        if pattern_type == TrendlinePatternType.DESCENDING_TRIANGLE:
            if prior_trend == "bearish":
                return "continuation"  # Bear flag variant
            return "reversal"  # Distribution after rise
        
        # Symmetrical Triangle (neutral, follows prior trend)
        if pattern_type == TrendlinePatternType.SYMMETRICAL_TRIANGLE:
            if prior_trend in ["bullish", "bearish"]:
                return "continuation"
            return "consolidation"
        
        # Pennant (typically continuation)
        if pattern_type == TrendlinePatternType.PENNANT:
            return "continuation"
        
        # Channels (follow their direction)
        if pattern_type == TrendlinePatternType.ASCENDING_CHANNEL:
            return "continuation" if prior_trend == "bullish" else "reversal"
        if pattern_type == TrendlinePatternType.DESCENDING_CHANNEL:
            return "continuation" if prior_trend == "bearish" else "reversal"
        
        return "unknown"
    
    def _find_unpaired_patterns(
        self,
        trendlines: List[Trendline],
        candles: List[dict],
        current_price: float,
    ) -> List[TrendlinePattern]:
        """Find patterns from trendlines not already in channels."""
        # For now, return empty - channels should capture most patterns
        # This could be extended to find support/resistance pairs that
        # weren't detected as formal channels
        return []


def detect_trendline_patterns(
    swings: List[dict],
    candles: List[dict],
    current_price: float = None,
) -> List[TrendlinePattern]:
    """Convenience function to detect trendline-based patterns.
    
    Args:
        swings: Swing points
        candles: Candle data
        current_price: Current price
        
    Returns:
        List of TrendlinePattern
    """
    detector = TrendlinePatternDetector()
    return detector.detect(swings, candles, current_price)
