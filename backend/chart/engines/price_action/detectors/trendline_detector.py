"""Trendline and Channel Detector.

Detects trendlines and channels using swing point data:
- Ascending Trendline: Connects higher lows (dynamic support)
- Descending Trendline: Connects lower highs (dynamic resistance)
- Channels: Parallel trendlines containing price action

Uses swing points from Core Engine for accurate market structure alignment.
"""

from dataclasses import dataclass, field
from typing import List, Optional, Tuple
from enum import Enum
import math


class TrendlineType(str, Enum):
    """Types of trendlines."""
    ASCENDING = "ascending"      # Connects lows (support)
    DESCENDING = "descending"    # Connects highs (resistance)


class ChannelType(str, Enum):
    """Types of channels."""
    ASCENDING = "ascending_channel"
    DESCENDING = "descending_channel"
    HORIZONTAL = "horizontal_channel"


@dataclass
class TouchPoint:
    """A point where price touches the trendline."""
    index: int
    timestamp: int
    price: float
    swing_id: Optional[str] = None


@dataclass
class Trendline:
    """A detected trendline."""
    id: str
    trendline_type: TrendlineType
    signal: str                     # "bullish" or "bearish"
    
    # Start and end points
    start_index: int
    start_timestamp: int
    start_price: float
    end_index: int
    end_timestamp: int
    end_price: float
    
    # Projection to current price
    current_index: int
    current_price: float            # Projected price at current bar
    
    # Touch points (minimum 2)
    touch_points: List[TouchPoint] = field(default_factory=list)
    
    # Line properties
    slope: float = 0.0              # Price change per bar
    angle_degrees: float = 0.0      # Angle in degrees
    
    # Validity
    touch_count: int = 0
    validity_score: float = 0.0     # 0-1 based on touches and time span
    
    # First break status
    is_broken: bool = False
    break_index: Optional[int] = None
    break_price: Optional[float] = None
    break_timestamp: Optional[int] = None
    
    # S/R role after first break
    # Ascending (support) line becomes RESISTANCE after break
    # Descending (resistance) line becomes SUPPORT after break
    becomes_sr: bool = False        # True after first break
    sr_role: Optional[str] = None   # "support" or "resistance"
    
    # Second break - terminates the trendline
    second_break: bool = False
    second_break_index: Optional[int] = None
    second_break_price: Optional[float] = None
    second_break_timestamp: Optional[int] = None
    terminated: bool = False        # True when second break occurs


@dataclass
class Channel:
    """A detected price channel."""
    id: str
    channel_type: ChannelType
    signal: str
    
    # Component trendlines
    support_line: Trendline
    resistance_line: Trendline
    
    # Channel properties
    width: float                    # Price distance between lines
    midline_price: float           # Current midline price
    
    # Position within channel (0-1, 0=support, 1=resistance)
    current_position: float = 0.5
    
    # Quality score (higher = better)
    # Based on swing touches (+2 each) minus violations (-5 each)
    quality_score: float = 0.0


class TrendlineDetector:
    """Detector for trendlines and channels using swing points."""
    
    def __init__(
        self,
        min_touches: int = 2,
        max_deviation_pct: float = 0.003,  # 0.3% max deviation from line
        min_bars: int = 10,                # Min bars for valid trendline
        max_angle: float = 75,             # Max angle degrees
    ):
        self.min_touches = min_touches
        self.max_deviation_pct = max_deviation_pct
        self.min_bars = min_bars
        self.max_angle = max_angle
        
        self.trendlines: List[Trendline] = []
        self.channels: List[Channel] = []
    
    def detect(
        self,
        swings: List[dict],
        candles: List[dict],
        current_price: float = None,
    ) -> Tuple[List[Trendline], List[Channel]]:
        """Detect trendlines and channels from swing points.
        
        Args:
            swings: List of swing point dicts with index, price, kind, label
            candles: List of candle dicts for price context
            current_price: Current market price for projections
            
        Returns:
            Tuple of (trendlines, channels)
        """
        if len(swings) < 2 or len(candles) < 2:
            return [], []
        
        self.trendlines = []
        self.channels = []
        
        current_index = len(candles) - 1
        if current_price is None:
            current_price = candles[-1].get('close', 0)
        
        # Separate highs and lows
        swing_highs = [s for s in swings if s.get('kind') == 'high']
        swing_lows = [s for s in swings if s.get('kind') == 'low']
        
        # Sort by index
        swing_highs.sort(key=lambda s: s.get('index', 0))
        swing_lows.sort(key=lambda s: s.get('index', 0))
        
        # Detect ascending trendlines (connecting lows)
        ascending = self._detect_trendlines(
            swing_lows, 
            TrendlineType.ASCENDING,
            "bullish",
            current_index,
            current_price,
            candles,
        )
        self.trendlines.extend(ascending)
        
        # Detect descending trendlines (connecting highs)
        descending = self._detect_trendlines(
            swing_highs,
            TrendlineType.DESCENDING,
            "bearish", 
            current_index,
            current_price,
            candles,
        )
        self.trendlines.extend(descending)
        
        # Detect channels (parallel support + resistance lines)
        self._detect_channels_v2(
            swing_lows, swing_highs, current_index, current_price, candles
        )
        
        return self.trendlines, self.channels
    
    def _detect_trendlines(
        self,
        swings: List[dict],
        line_type: TrendlineType,
        signal: str,
        current_index: int,
        current_price: float,
        candles: List[dict],
    ) -> List[Trendline]:
        """Detect trendlines from a set of swings."""
        trendlines = []
        
        if len(swings) < 2:
            return trendlines
        
        # Prefer connecting consecutive swings first, then try skipping if needed
        # Only allow skipping a swing if the intermediate swing lies ON the line
        for i in range(len(swings) - 1):
            # Try consecutive first (j = i + 1)
            # Only try j = i + 2 if i + 1 lies on the line
            for j in range(i + 1, min(i + 4, len(swings))):  # Reduced to max 3 swings ahead
                s1 = swings[i]
                s2 = swings[j]
                
                idx1 = s1.get('index', 0)
                idx2 = s2.get('index', 0)
                price1 = s1.get('price', 0)
                price2 = s2.get('price', 0)
                
                # Check minimum bars
                if idx2 - idx1 < self.min_bars:
                    continue
                
                # Calculate slope
                slope = (price2 - price1) / (idx2 - idx1) if idx2 != idx1 else 0
                
                # Check direction matches line type
                if line_type == TrendlineType.ASCENDING and slope < 0:
                    continue
                if line_type == TrendlineType.DESCENDING and slope > 0:
                    continue
                
                # Calculate angle
                angle = math.degrees(math.atan(slope / (current_price * 0.001))) if current_price > 0 else 0
                if abs(angle) > self.max_angle:
                    continue
                
                # CRITICAL: Check if we're skipping swings (j > i + 1)
                # If so, verify that ALL intermediate swings lie ON the line
                # Otherwise this creates lines that cut through valid swing points
                skip_this_combo = False
                if j > i + 1:
                    for k in range(i + 1, j):
                        sk = swings[k]
                        idx_k = sk.get('index', 0)
                        price_k = sk.get('price', 0)
                        
                        expected_price = price1 + slope * (idx_k - idx1)
                        deviation = abs(price_k - expected_price) / expected_price if expected_price > 0 else 1
                        
                        # Intermediate swing must be ON the line or BELOW it (for ascending)
                        # or ABOVE it (for descending)
                        if line_type == TrendlineType.ASCENDING:
                            # For ascending (support), intermediate lows should be above the line
                            if price_k < expected_price * (1 - self.max_deviation_pct * 2):
                                skip_this_combo = True
                                break
                        else:
                            # For descending (resistance), intermediate highs should be below the line
                            if price_k > expected_price * (1 + self.max_deviation_pct * 2):
                                skip_this_combo = True
                                break
                
                if skip_this_combo:
                    continue
                
                # CRITICAL: Validate that the line doesn't pass through candle bodies
                # between the two anchor points
                passes_through_candles = self._line_passes_through_candles(
                    idx1, price1, slope, idx2, candles, line_type
                )
                if passes_through_candles:
                    continue
                
                # Optimize line to maximize touch points
                # Start with initial slope between s1 and s2, then adjust
                optimized_slope, touch_points = self._optimize_line_for_touches(
                    anchor_idx=idx1,
                    anchor_price=price1,
                    initial_slope=slope,
                    swings=swings,
                    line_type=line_type,
                    candles=candles,
                )
                
                # Update slope with optimized value
                slope = optimized_slope
                
                # Update s1 timestamp in first touch point if needed
                if touch_points and touch_points[0].timestamp == 0:
                    touch_points[0] = TouchPoint(
                        idx1, s1.get('timestamp', 0), price1, s1.get('id')
                    )
                
                touch_points.sort(key=lambda t: t.index)
                
                if len(touch_points) < self.min_touches:
                    continue
                
                # Calculate projected price at current bar
                projected_price = price1 + slope * (current_index - idx1)
                
                # Check if broken
                is_broken, break_info = self._check_break(
                    touch_points[-1].index,
                    current_index,
                    candles,
                    slope,
                    price1,
                    idx1,
                    line_type,
                )
                
                # Calculate validity score
                validity = self._calculate_validity(
                    touch_points,
                    current_index,
                    is_broken,
                )
                
                # Create trendline ID
                tl_id = f"tl_{line_type.value[:3]}_{touch_points[0].timestamp}_{len(trendlines)}"
                
                trendline = Trendline(
                    id=tl_id,
                    trendline_type=line_type,
                    signal=signal,
                    start_index=idx1,
                    start_timestamp=s1.get('timestamp', 0),
                    start_price=price1,
                    end_index=touch_points[-1].index,
                    end_timestamp=touch_points[-1].timestamp,
                    end_price=touch_points[-1].price,
                    current_index=current_index,
                    current_price=projected_price,
                    touch_points=touch_points,
                    slope=slope,
                    angle_degrees=angle,
                    touch_count=len(touch_points),
                    validity_score=validity,
                    is_broken=is_broken,
                    break_index=break_info[0] if break_info else None,
                    break_price=break_info[1] if break_info else None,
                    break_timestamp=break_info[2] if break_info else None,
                )
                
                # If first break occurred, check for second break (S/R violation)
                if is_broken and break_info:
                    trendline.becomes_sr = True
                    # Ascending (was support) becomes RESISTANCE after break
                    # Descending (was resistance) becomes SUPPORT after break
                    trendline.sr_role = "resistance" if line_type == TrendlineType.ASCENDING else "support"
                    
                    # Check for second break
                    second_broken, second_break_info = self._check_second_break(
                        first_break_idx=break_info[0],
                        current_index=current_index,
                        candles=candles,
                        slope=slope,
                        start_price=price1,
                        start_index=idx1,
                        line_type=line_type,
                    )
                    
                    if second_broken and second_break_info:
                        trendline.second_break = True
                        trendline.second_break_index = second_break_info[0]
                        trendline.second_break_price = second_break_info[1]
                        trendline.second_break_timestamp = second_break_info[2]
                        trendline.terminated = True
                        
                        # Update end point to where second break occurred
                        trendline.end_index = second_break_info[0]
                        trendline.end_price = price1 + slope * (second_break_info[0] - idx1)
                        trendline.end_timestamp = second_break_info[2]
                
                trendlines.append(trendline)
        
        # Sort by validity and filter overlapping
        trendlines.sort(key=lambda t: t.validity_score, reverse=True)
        
        # Keep best non-overlapping trendlines
        # Also track used origin indices - each origin can only produce one trendline
        filtered = []
        used_origin_indices = set()  # Track swing points already used as origins
        
        for tl in trendlines:
            # Skip if this origin already produced a trendline
            if tl.start_index in used_origin_indices:
                continue
            
            # Check for overlap with existing trendlines
            overlaps = False
            for existing in filtered:
                if self._trendlines_overlap(tl, existing):
                    overlaps = True
                    break
            
            if not overlaps:
                filtered.append(tl)
                # Mark this origin as used
                used_origin_indices.add(tl.start_index)
            
            if len(filtered) >= 5:  # Max 5 per type
                break
        
        return filtered
    
    def _line_passes_through_candles(
        self,
        start_idx: int,
        start_price: float,
        slope: float,
        end_idx: int,
        candles: List[dict],
        line_type: TrendlineType,
    ) -> bool:
        """
        Check if a trendline passes through candle bodies.
        
        For ascending (support) lines: line should NOT pass ABOVE candle lows
        For descending (resistance) lines: line should NOT pass BELOW candle highs
        
        Returns:
            True if line passes through candles (invalid), False otherwise
        """
        # Check each candle between the two anchor points
        for i in range(start_idx + 1, min(end_idx, len(candles))):
            if i >= len(candles):
                break
            
            candle = candles[i]
            line_price = start_price + slope * (i - start_idx)
            
            candle_low = candle.get('low', 0)
            candle_high = candle.get('high', 0)
            candle_open = candle.get('open', 0)
            candle_close = candle.get('close', 0)
            body_low = min(candle_open, candle_close)
            body_high = max(candle_open, candle_close)
            
            if line_type == TrendlineType.ASCENDING:
                # For ascending (support) line: should be at or below candle lows
                # If line is ABOVE the candle low, it cuts through the candle
                tolerance = candle_low * 0.002  # 0.2% tolerance
                if line_price > candle_low + tolerance:
                    return True  # Line passes through candle
            else:
                # For descending (resistance) line: should be at or above candle highs
                # If line is BELOW the candle high, it cuts through the candle
                tolerance = candle_high * 0.002
                if line_price < candle_high - tolerance:
                    return True  # Line passes through candle
        
        return False  # Line is valid
    
    def _check_break(
        self,
        last_touch_idx: int,
        current_index: int,
        candles: List[dict],
        slope: float,
        start_price: float,
        start_index: int,
        line_type: TrendlineType,
    ) -> Tuple[bool, Optional[Tuple[int, float, int]]]:
        """Check if trendline has been broken."""
        for i in range(last_touch_idx + 1, min(current_index + 1, len(candles))):
            candle = candles[i]
            line_price = start_price + slope * (i - start_index)
            
            # Check close for break
            close = candle.get('close', 0)
            timestamp = candle.get('timestamp', 0)
            
            if line_type == TrendlineType.ASCENDING:
                # Ascending broken when price closes below
                if close < line_price * 0.997:  # 0.3% buffer
                    return True, (i, close, timestamp)
            else:
                # Descending broken when price closes above
                if close > line_price * 1.003:
                    return True, (i, close, timestamp)
        
        return False, None
    
    def _check_second_break(
        self,
        first_break_idx: int,
        current_index: int,
        candles: List[dict],
        slope: float,
        start_price: float,
        start_index: int,
        line_type: TrendlineType,
    ) -> Tuple[bool, Optional[Tuple[int, float, int]]]:
        """Check if trendline has been broken a second time (S/R violation).
        
        After first break:
        - Ascending (was support) becomes RESISTANCE: second break is when price CLOSES ABOVE
        - Descending (was resistance) becomes SUPPORT: second break is when price CLOSES BELOW
        
        Returns:
            Tuple of (is_second_break, (break_index, break_price, break_timestamp))
        """
        for i in range(first_break_idx + 1, min(current_index + 1, len(candles))):
            candle = candles[i]
            line_price = start_price + slope * (i - start_index)
            
            close = candle.get('close', 0)
            timestamp = candle.get('timestamp', 0)
            
            if line_type == TrendlineType.ASCENDING:
                # Ascending line now acts as RESISTANCE after first break
                # Second break when price closes ABOVE (breaks the resistance)
                if close > line_price * 1.003:  # 0.3% buffer
                    return True, (i, close, timestamp)
            else:
                # Descending line now acts as SUPPORT after first break
                # Second break when price closes BELOW (breaks the support)
                if close < line_price * 0.997:
                    return True, (i, close, timestamp)
        
        return False, None
    
    def _optimize_line_for_touches(
        self,
        anchor_idx: int,
        anchor_price: float,
        initial_slope: float,
        swings: List[dict],
        line_type: TrendlineType,
        candles: List[dict],
    ) -> Tuple[float, List[TouchPoint]]:
        """Optimize line slope to maximize touch points.
        
        Uses iterative refinement anchored at the first point:
        1. Find all swings within a relaxed tolerance of initial line
        2. Use linear regression on those candidates
        3. Verify the optimized line still respects constraints
        
        Args:
            anchor_idx: Index of first (anchor) point
            anchor_price: Price of anchor point
            initial_slope: Initial slope from two-point calculation
            swings: All swing points to consider
            line_type: ASCENDING or DESCENDING
            candles: Candle data for validation
            
        Returns:
            Tuple of (optimized_slope, list of TouchPoints)
        """
        # ENVELOPE-BASED APPROACH:
        # For ascending (support): Line must be AT OR BELOW all swing lows
        # For descending (resistance): Line must be AT OR ABOVE all swing highs
        # Find the slope that touches most swings while respecting this constraint
        
        # Collect all swing points after anchor
        future_swings = []
        for swing in swings:
            idx = swing.get('index', 0)
            price = swing.get('price', 0)
            if idx > anchor_idx:
                future_swings.append((idx, price, swing.get('timestamp', 0), swing.get('id')))
        
        if len(future_swings) < 1:
            return initial_slope, [TouchPoint(anchor_idx, 0, anchor_price, None)]
        
        # Sort by index
        future_swings.sort(key=lambda x: x[0])
        
        # Find valid slopes that don't violate the envelope constraint
        valid_slopes = []
        
        for target_idx, target_price, target_ts, target_id in future_swings:
            if target_idx == anchor_idx:
                continue
            
            # Calculate slope to this swing
            test_slope = (target_price - anchor_price) / (target_idx - anchor_idx)
            
            # Check direction constraint
            if line_type == TrendlineType.ASCENDING and test_slope < 0:
                continue
            if line_type == TrendlineType.DESCENDING and test_slope > 0:
                continue
            
            # Check angle constraint
            angle = abs(math.degrees(math.atan(test_slope / (anchor_price * 0.001)))) if anchor_price > 0 else 0
            if angle > self.max_angle:
                continue
            
            # CRITICAL: Check envelope constraint
            # The line with this slope must not violate any swing point
            violates_envelope = False
            
            for check_idx, check_price, _, _ in future_swings:
                line_price_at_check = anchor_price + test_slope * (check_idx - anchor_idx)
                
                if line_type == TrendlineType.ASCENDING:
                    # For support: line must be AT OR BELOW all swing lows
                    # Allow tiny tolerance for the touch point itself
                    tolerance = check_price * self.max_deviation_pct
                    if line_price_at_check > check_price + tolerance:
                        violates_envelope = True
                        break
                else:
                    # For resistance: line must be AT OR ABOVE all swing highs
                    tolerance = check_price * self.max_deviation_pct
                    if line_price_at_check < check_price - tolerance:
                        violates_envelope = True
                        break
            
            if violates_envelope:
                continue
            
            # Count touches with this slope
            touches = [TouchPoint(anchor_idx, 0, anchor_price, None)]
            
            for c_idx, c_price, c_ts, c_id in future_swings:
                line_price = anchor_price + test_slope * (c_idx - anchor_idx)
                if line_price <= 0:
                    continue
                deviation = abs(c_price - line_price) / line_price
                
                if deviation <= self.max_deviation_pct:
                    touches.append(TouchPoint(c_idx, c_ts, c_price, c_id))
            
            valid_slopes.append((test_slope, touches, target_idx, target_price))
        
        if not valid_slopes:
            # No valid slopes found, return with just anchor
            return initial_slope, [TouchPoint(anchor_idx, 0, anchor_price, None)]
        
        # Pick the slope with most touches
        # Among slopes with same touch count, prefer steeper ones (more reactive)
        best = max(valid_slopes, key=lambda x: (len(x[1]), abs(x[0])))
        
        return best[0], best[1]
    
    def _calculate_validity(
        self,
        touch_points: List[TouchPoint],
        current_index: int,
        is_broken: bool,
    ) -> float:
        """Calculate trendline validity score."""
        score = 0.0
        
        # Touch points (0.2 per touch, max 0.6)
        score += min(len(touch_points) * 0.2, 0.6)
        
        # Time span (longer = better)
        span = touch_points[-1].index - touch_points[0].index
        if span >= 50:
            score += 0.2
        elif span >= 20:
            score += 0.1
        
        # Recency (recent touches = better)
        recency = current_index - touch_points[-1].index
        if recency <= 10:
            score += 0.2
        elif recency <= 30:
            score += 0.1
        
        # Penalty for broken
        if is_broken:
            score *= 0.5
        
        return min(score, 1.0)
    
    def _trendlines_overlap(self, tl1: Trendline, tl2: Trendline) -> bool:
        """Check if two trendlines significantly overlap.
        
        Considers trendlines overlapping if:
        1. They share 2+ touch points (swing IDs)
        2. One trendline's start/end points lie on the other's path
        3. They have similar slopes and overlapping time ranges
        """
        # Check 1: Shared swing points
        ids1 = {tp.swing_id for tp in tl1.touch_points if tp.swing_id}
        ids2 = {tp.swing_id for tp in tl2.touch_points if tp.swing_id}
        shared_count = len(ids1 & ids2)
        
        if shared_count >= 2:
            return True
        
        # Check 2: Similar slope and overlapping time range
        # If slopes are similar, they're likely the same trend structure
        if abs(tl1.slope) > 0.00001 and abs(tl2.slope) > 0.00001:
            slope_ratio = tl1.slope / tl2.slope if tl2.slope != 0 else 0
            slopes_similar = 0.5 < slope_ratio < 2.0  # Within 2x of each other
        else:
            slopes_similar = abs(tl1.slope - tl2.slope) < 0.00001  # Both nearly flat
        
        # Check time overlap
        start_overlap = max(tl1.start_index, tl2.start_index)
        end_overlap = min(tl1.end_index, tl2.end_index)
        overlap_bars = end_overlap - start_overlap
        
        # Check 3: One trendline's points lie on the other's path
        if slopes_similar and overlap_bars >= self.min_bars:
            # Check if tl2's start point is on tl1's line
            expected_price_at_tl2_start = tl1.start_price + tl1.slope * (tl2.start_index - tl1.start_index)
            deviation = abs(tl2.start_price - expected_price_at_tl2_start) / max(expected_price_at_tl2_start, 0.001)
            
            if deviation <= self.max_deviation_pct * 3:  # 3x tolerance for overlap check
                return True
            
            # Check if tl1's end point is on tl2's line
            expected_price_at_tl1_end = tl2.start_price + tl2.slope * (tl1.end_index - tl2.start_index)
            deviation = abs(tl1.end_price - expected_price_at_tl1_end) / max(expected_price_at_tl1_end, 0.001)
            
            if deviation <= self.max_deviation_pct * 3:
                return True
        
        # Check 4: One trendline is a subset of another in time
        # If tl2 starts after tl1 starts AND ends before tl1's projected end
        tl1_contains_tl2_time = (tl1.start_index <= tl2.start_index and tl2.end_index <= tl1.end_index + 10)
        tl2_contains_tl1_time = (tl2.start_index <= tl1.start_index and tl1.end_index <= tl2.end_index + 10)
        
        if (tl1_contains_tl2_time or tl2_contains_tl1_time) and slopes_similar:
            # Check if the later-starting one's points lie on the earlier one's path
            if tl1_contains_tl2_time and tl1.start_index < tl2.start_index:
                expected = tl1.start_price + tl1.slope * (tl2.start_index - tl1.start_index)
                deviation = abs(tl2.start_price - expected) / max(expected, 0.001)
                if deviation <= self.max_deviation_pct * 5:
                    return True
            elif tl2_contains_tl1_time and tl2.start_index < tl1.start_index:
                expected = tl2.start_price + tl2.slope * (tl1.start_index - tl2.start_index)
                deviation = abs(tl1.start_price - expected) / max(expected, 0.001)
                if deviation <= self.max_deviation_pct * 5:
                    return True
        
        return False
    
    def _detect_channels(self, current_price: float):
        """Detect channels from parallel trendlines."""
        ascending = [t for t in self.trendlines if t.trendline_type == TrendlineType.ASCENDING and not t.is_broken]
        descending = [t for t in self.trendlines if t.trendline_type == TrendlineType.DESCENDING and not t.is_broken]
        
        for support in ascending:
            for resistance in descending:
                # Check if roughly parallel (similar angle)
                angle_diff = abs(support.angle_degrees - resistance.angle_degrees)
                if angle_diff > 15:  # Allow 15 degree difference
                    continue
                
                # Check if they overlap in time
                start_overlap = max(support.start_index, resistance.start_index)
                end_overlap = min(support.end_index, resistance.end_index)
                if end_overlap - start_overlap < self.min_bars:
                    continue
                
                # Calculate channel width
                width = resistance.current_price - support.current_price
                if width <= 0:
                    continue
                
                # Calculate position within channel
                position = (current_price - support.current_price) / width if width > 0 else 0.5
                
                channel_type = ChannelType.ASCENDING if support.slope > 0 else ChannelType.DESCENDING
                
                channel = Channel(
                    id=f"ch_{support.id}_{resistance.id}",
                    channel_type=channel_type,
                    signal="bullish" if channel_type == ChannelType.ASCENDING else "bearish",
                    support_line=support,
                    resistance_line=resistance,
                    width=width,
                    midline_price=(support.current_price + resistance.current_price) / 2,
                    current_position=max(0, min(1, position)),
                )
                
                self.channels.append(channel)
    
    def _detect_channels_v2(
        self,
        swing_lows: List[dict],
        swing_highs: List[dict],
        current_index: int,
        current_price: float,
        candles: List[dict],
    ):
        """Detect the single best channel using extreme swing points.
        
        Creates a channel that:
        - Uses external swing lows for support (falls back to all if none)
        - Uses external swing highs for resistance (falls back to all if none)
        - At least one anchor point on each side must be external or near-extreme
        - Does not pass through any candle bodies
        - Returns up to 3 best channels
        """
        if len(swing_lows) < 2 or len(swing_highs) < 2:
            return
        
        # PRIORITIZE EXTERNAL SWINGS
        # Filter for external swings first
        external_lows = [s for s in swing_lows if s.get('degree') == 'external']
        external_highs = [s for s in swing_highs if s.get('degree') == 'external']
        
        # If we have external swings, use only those for initial anchoring
        # Otherwise fall back to all swings
        anchor_lows = external_lows if len(external_lows) >= 2 else swing_lows
        anchor_highs = external_highs if len(external_highs) >= 2 else swing_highs
        
        # Collect all valid channels with scores
        channel_candidates = []
        
        # Try different pairs of swing lows for support line
        for i in range(len(anchor_lows) - 1):
            for j in range(i + 1, min(i + 5, len(anchor_lows))):
                s1 = anchor_lows[i]
                s2 = anchor_lows[j]
                
                idx1 = s1.get('index', 0)
                idx2 = s2.get('index', 0)
                price1 = s1.get('price', 0)
                price2 = s2.get('price', 0)
                
                if idx2 - idx1 < self.min_bars:
                    continue
                
                # Calculate initial support slope
                initial_support_slope = (price2 - price1) / (idx2 - idx1)
                
                # OPTIMIZE SUPPORT SLOPE for maximum touches
                optimized_support_slope, support_touches = self._optimize_line_for_touches(
                    anchor_idx=idx1,
                    anchor_price=price1,
                    initial_slope=initial_support_slope,
                    swings=swing_lows,  # Use all swing lows for optimization
                    line_type=TrendlineType.ASCENDING,  # Support stays below
                    candles=candles,
                )
                support_slope = optimized_support_slope
                
                # Find matching resistance line with similar slope
                for p in range(len(anchor_highs) - 1):
                    for q in range(p + 1, min(p + 5, len(anchor_highs))):
                        h1 = anchor_highs[p]
                        h2 = anchor_highs[q]
                        
                        hidx1 = h1.get('index', 0)
                        hidx2 = h2.get('index', 0)
                        hprice1 = h1.get('price', 0)
                        hprice2 = h2.get('price', 0)
                        
                        if hidx2 - hidx1 < self.min_bars:
                            continue
                        
                        # Calculate initial resistance slope
                        initial_resistance_slope = (hprice2 - hprice1) / (hidx2 - hidx1)
                        
                        # OPTIMIZE RESISTANCE SLOPE for maximum touches
                        optimized_resistance_slope, resistance_touches = self._optimize_line_for_touches(
                            anchor_idx=hidx1,
                            anchor_price=hprice1,
                            initial_slope=initial_resistance_slope,
                            swings=swing_highs,  # Use all swing highs for optimization
                            line_type=TrendlineType.DESCENDING,  # Resistance stays above
                            candles=candles,
                        )
                        resistance_slope = optimized_resistance_slope
                        
                        # Check if roughly parallel (after optimization)
                        slope_diff = abs(support_slope - resistance_slope)
                        avg_slope = (abs(support_slope) + abs(resistance_slope)) / 2
                        
                        if avg_slope > 0.00001 and slope_diff / avg_slope > 0.5:
                            continue
                        
                        # Check time overlap
                        overlap_start = max(idx1, hidx1)
                        overlap_end = min(idx2, hidx2)
                        if overlap_end - overlap_start < self.min_bars:
                            continue
                        
                        # Verify channel validity using swing points
                        is_valid, score = self._validate_channel_swings(
                            support_start_idx=idx1,
                            support_start_price=price1,
                            support_slope=support_slope,
                            resistance_start_idx=hidx1,
                            resistance_start_price=hprice1,
                            resistance_slope=resistance_slope,
                            swing_lows=swing_lows,
                            swing_highs=swing_highs,
                            support_end_idx=idx2,
                            resistance_end_idx=hidx2,
                        )
                        
                        if not is_valid:
                            continue
                        
                        # Check resistance is above support
                        mid_idx = (overlap_start + overlap_end) // 2
                        support_at_mid = price1 + support_slope * (mid_idx - idx1)
                        resistance_at_mid = hprice1 + resistance_slope * (mid_idx - hidx1)
                        
                        if resistance_at_mid <= support_at_mid:
                            continue
                        
                        channel_width = resistance_at_mid - support_at_mid
                        if channel_width < current_price * 0.003:  # At least 0.3% width
                            continue
                        
                        # Calculate total score (prefer wider channels with more recent touches)
                        recency = current_index - max(idx2, hidx2)
                        total_score = score - (recency * 0.01) + (channel_width / current_price * 100)
                        
                        # Calculate current prices
                        support_current = price1 + support_slope * (current_index - idx1)
                        resistance_current = hprice1 + resistance_slope * (current_index - hidx1)
                        current_width = resistance_current - support_current
                        
                        if current_width <= 0:
                            continue
                        
                        position = (current_price - support_current) / current_width if current_width > 0 else 0.5
                        
                        avg_slope_val = (support_slope + resistance_slope) / 2
                        if avg_slope_val > 0.0001:
                            channel_type = ChannelType.ASCENDING
                            signal = "bullish"
                        elif avg_slope_val < -0.0001:
                            channel_type = ChannelType.DESCENDING
                            signal = "bearish"
                        else:
                            channel_type = ChannelType.HORIZONTAL
                            signal = "neutral"
                        
                        support_tl = Trendline(
                            id=f"ch_support_{s1.get('timestamp', 0)}",
                            trendline_type=TrendlineType.ASCENDING if avg_slope_val >= 0 else TrendlineType.DESCENDING,
                            signal="bullish",
                            start_index=idx1,
                            start_timestamp=s1.get('timestamp', 0),
                            start_price=price1,
                            end_index=idx2,
                            end_timestamp=s2.get('timestamp', 0),
                            end_price=price2,
                            current_index=current_index,
                            current_price=support_current,
                            slope=support_slope,
                            touch_count=2,
                            validity_score=0.7,
                        )
                        
                        resistance_tl = Trendline(
                            id=f"ch_resistance_{h1.get('timestamp', 0)}",
                            trendline_type=TrendlineType.DESCENDING if avg_slope_val >= 0 else TrendlineType.ASCENDING,
                            signal="bearish",
                            start_index=hidx1,
                            start_timestamp=h1.get('timestamp', 0),
                            start_price=hprice1,
                            end_index=hidx2,
                            end_timestamp=h2.get('timestamp', 0),
                            end_price=hprice2,
                            current_index=current_index,
                            current_price=resistance_current,
                            slope=resistance_slope,
                            touch_count=2,
                            validity_score=0.7,
                        )
                        
                        channel = Channel(
                            id=f"channel_{s1.get('timestamp', 0)}_{h1.get('timestamp', 0)}",
                            channel_type=channel_type,
                            signal=signal,
                            support_line=support_tl,
                            resistance_line=resistance_tl,
                            width=current_width,
                            midline_price=(support_current + resistance_current) / 2,
                            current_position=max(0, min(1, position)),
                            quality_score=score,
                        )
                        
                        # Store channel with its swing indices for duplicate detection
                        # Calculate time span (number of candles covered)
                        time_span = max(idx2, hidx2) - min(idx1, hidx1)
                        
                        channel_candidates.append((
                            time_span,             # Primary sort: more candles = better
                            total_score,           # Secondary sort: higher score = better
                            channel,
                            (idx1, idx2),          # Support swing indices
                            (hidx1, hidx2),        # Resistance swing indices
                        ))
        
        # Sort by time span first (most candles), then by score
        channel_candidates.sort(key=lambda x: (x[0], x[1]), reverse=True)
        
        # Get the maximum time span for filtering
        if not channel_candidates:
            return
        max_span = channel_candidates[0][0]
        min_acceptable_span = max_span * 0.6  # Only keep channels with 60%+ of max span
        
        # Select channels ensuring no swing point is used twice
        used_swing_indices = set()
        for time_span, score, channel, support_indices, resistance_indices in channel_candidates:
            # Ignore channels covering fewer candles than threshold
            if time_span < min_acceptable_span:
                continue  # Too small compared to the widest channel
            
            # Check if any swing index is already used
            all_indices = set(support_indices) | set(resistance_indices)
            if all_indices & used_swing_indices:
                continue  # Skip - at least one swing already used
            
            # Add this channel
            self.channels.append(channel)
            used_swing_indices.update(all_indices)
            
            # Limit to 3 channels max
            if len(self.channels) >= 3:
                break
    
    def _validate_channel_swings(
        self,
        support_start_idx: int,
        support_start_price: float,
        support_slope: float,
        resistance_start_idx: int,
        resistance_start_price: float,
        resistance_slope: float,
        swing_lows: List[dict],
        swing_highs: List[dict],
        support_end_idx: int,
        resistance_end_idx: int,
    ) -> Tuple[bool, float]:
        """Validate channel using swing points.
        
        Checks:
        - Support line should be at or slightly below swing lows
        - Resistance line should be at or slightly above swing highs
        - Counts additional swing point touches for scoring
        
        Returns:
            Tuple of (is_valid, score)
            Score is higher for channels that touch more swing points
        """
        support_touches = 0
        resistance_touches = 0
        support_violations = 0
        resistance_violations = 0
        
        # Check swing lows against support line
        for sw in swing_lows:
            sw_idx = sw.get('index', 0)
            sw_price = sw.get('price', 0)
            
            # Only check swings within the channel time range
            if sw_idx < min(support_start_idx, resistance_start_idx):
                continue
            if sw_idx > max(support_end_idx, resistance_end_idx):
                continue
            
            # Skip the anchor points themselves
            if sw_idx == support_start_idx or sw_idx == support_end_idx:
                continue
            
            # Calculate support line price at this swing's index
            line_price = support_start_price + support_slope * (sw_idx - support_start_idx)
            
            # Support line should be at or below swing low
            tolerance = sw_price * 0.002  # 0.2% tolerance
            
            if line_price > sw_price + tolerance:
                support_violations += 1  # Line is above swing low - violation
            elif abs(line_price - sw_price) <= tolerance:
                support_touches += 1  # Near touch - good!
        
        # Check swing highs against resistance line
        for sw in swing_highs:
            sw_idx = sw.get('index', 0)
            sw_price = sw.get('price', 0)
            
            # Only check swings within the channel time range
            if sw_idx < min(support_start_idx, resistance_start_idx):
                continue
            if sw_idx > max(support_end_idx, resistance_end_idx):
                continue
            
            # Skip the anchor points themselves
            if sw_idx == resistance_start_idx or sw_idx == resistance_end_idx:
                continue
            
            # Calculate resistance line price at this swing's index
            line_price = resistance_start_price + resistance_slope * (sw_idx - resistance_start_idx)
            
            # Resistance line should be at or above swing high
            tolerance = sw_price * 0.002  # 0.2% tolerance
            
            if line_price < sw_price - tolerance:
                resistance_violations += 1  # Line is below swing high - violation
            elif abs(line_price - sw_price) <= tolerance:
                resistance_touches += 1  # Near touch - good!
        
        # Calculate validity
        total_violations = support_violations + resistance_violations
        total_touches = support_touches + resistance_touches
        
        # Channel is valid if fewer than 2 violations
        is_valid = total_violations < 2
        
        # Score based on touches (bonus) minus violations (penalty)
        score = (total_touches * 2) - (total_violations * 5)
        
        return is_valid, score


def detect_trendlines(
    swings: List[dict],
    candles: List[dict],
    current_price: float = None,
) -> Tuple[List[Trendline], List[Channel]]:
    """Convenience function to detect trendlines and channels.
    
    Args:
        swings: List of swing point dicts
        candles: List of candle dicts
        current_price: Current market price
        
    Returns:
        Tuple of (trendlines, channels)
    """
    detector = TrendlineDetector()
    return detector.detect(swings, candles, current_price)
