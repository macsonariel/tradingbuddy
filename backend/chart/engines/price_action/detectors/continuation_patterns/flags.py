"""
Flag Pattern Detector

Detects Bull Flag and Bear Flag patterns.

Bull Flag:
- Sharp upward move (pole) followed by downward/sideways consolidation

Bear Flag:
- Sharp downward move (pole) followed by upward/sideways consolidation
"""

from typing import List
from ..pattern_schemas import (
    PatternType, PatternStatus, PatternPoint, ChartPattern
)


class FlagDetector:
    """Detects flag patterns (bull and bear flags) with proper validation"""
    
    def __init__(
        self,
        price_tolerance: float = 0.004,
        min_pole_height_pct: float = 0.03,  # 3% minimum pole move
        max_pole_duration: int = 25,  # Max bars for pole
        min_pole_duration: int = 3,  # Min bars for pole
        max_pole_pullback: float = 0.20,  # 20% max pullback during pole
        min_flag_retracement: float = 0.20,  # 20% min retrace
        max_flag_retracement: float = 0.65,  # 65% max retrace
        max_flag_duration: int = 30,  # Max bars for flag
        min_flag_duration: int = 5,  # Min bars for flag
        max_channel_divergence: float = 0.5,  # Channel slope similarity
        min_channel_width_pct: float = 0.02,  # 2% min channel width
        max_channel_width_pct: float = 0.15,  # 15% max channel width
    ):
        self.price_tolerance = price_tolerance
        self.min_pole_height_pct = min_pole_height_pct
        self.max_pole_duration = max_pole_duration
        self.min_pole_duration = min_pole_duration
        self.max_pole_pullback = max_pole_pullback
        self.min_flag_retracement = min_flag_retracement
        self.max_flag_retracement = max_flag_retracement
        self.max_flag_duration = max_flag_duration
        self.min_flag_duration = min_flag_duration
        self.max_channel_divergence = max_channel_divergence
        self.min_channel_width_pct = min_channel_width_pct
        self.max_channel_width_pct = max_channel_width_pct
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
        if pole_start_idx >= pole_end_idx or pole_end_idx >= len(candles):
            return False, 1.0
        
        max_pullback_pct = 0.0
        
        if is_bullish:
            # Bull pole: track peak price and max pullback
            peak_price = 0.0
            for i in range(pole_start_idx, pole_end_idx + 1):
                if i < len(candles):
                    high = candles[i].get('high', 0)
                    low = candles[i].get('low', 0)
                    
                    if high > peak_price:
                        peak_price = high
                    
                    if peak_price > 0:
                        pullback = (peak_price - low) / peak_price
                        max_pullback_pct = max(max_pullback_pct, pullback)
        else:
            # Bear pole: track trough price and max rally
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
        """
        Score trendline based on touches and deviations.
        
        Rewards touches, penalizes deviations.
        """
        touches = 0
        total_deviation = 0
        
        for swing in swings:
            idx = swing.get('index', 0)
            price = swing.get('price', 0)
            expected_price = slope * idx + intercept
            
            if expected_price > 0:
                deviation = abs(price - expected_price) / expected_price
                
                # Count as touch if within tolerance
                if deviation < touch_tolerance:
                    touches += 1
                
                total_deviation += deviation
        
        # Score = touches * 10 - total_deviation * 5
        score = touches * 10 - total_deviation * 5
        
        return score
    
    def _count_touches(
        self,
        swings: List[dict],
        channel: dict,
        tolerance: float = 0.015,
    ) -> int:
        """
        Count how many swings touch the channel line.
        
        Args:
            tolerance: % price deviation to count as touch (default 1.5%)
        """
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
        """
        Construct trendline from swing points using touch-based scoring.
        
        Finds the trendline that maximizes touches while minimizing deviations.
        """
        if len(swings) < 2:
            return None
        
        if not use_touch_scoring or len(swings) == 2:
            # Simple method: connect first and last swing
            first_swing = swings[0]
            last_swing = swings[-1]
            
            x1 = first_swing.get('index', 0)
            y1 = first_swing.get('price', 0)
            x2 = last_swing.get('index', 0)
            y2 = last_swing.get('price', 0)
            
            slope = (y2 - y1) / (x2 - x1) if x2 != x1 else 0
            intercept = y1 - slope * x1
            
            return {
                'slope': slope,
                'intercept': intercept,
                'start_idx': x1,
                'end_idx': x2,
                'start_price': y1,
                'end_price': y2,
                'touches': self._count_touches(swings, {'slope': slope, 'intercept': intercept}),
            }
        
        # Touch-based scoring: try all pairs of swings as anchor points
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
                
                # Score this line
                score = self._score_trendline(swings, slope, intercept)
                
                if score > best_score:
                    best_score = score
                    best_line = {
                        'slope': slope,
                        'intercept': intercept,
                        'start_idx': x1,
                        'end_idx': x2,
                        'start_price': y1,
                        'end_price': y2,
                        'score': score,
                        'touches': self._count_touches(swings, {'slope': slope, 'intercept': intercept}),
                    }
        
        return best_line
    
    def _validate_flag_channels(
        self,
        upper_channel: dict,
        lower_channel: dict,
        pole_height: float,
        pole_end_price: float,
        flag_lows: List[dict],
        is_bullish: bool = True,
    ) -> tuple[bool, str]:
        """
        Validate that flag channels form proper flag structure.
        
        Returns (is_valid, reason).
        """
        if not upper_channel or not lower_channel:
            return False, "Missing channel data"
        
        upper_slope = upper_channel['slope']
        lower_slope = lower_channel['slope']
        
        if is_bullish:
            # Bull flag: both slopes should be negative or flat
            max_upward_slope = 0.001  # Very slight upward acceptable
            if upper_slope > max_upward_slope:
                return False, f"Upper channel sloping up ({upper_slope:.4f})"
            if lower_slope > max_upward_slope:
                return False, f"Lower channel sloping up ({lower_slope:.4f})"
        else:
            # Bear flag: both slopes should be positive or flat
            min_downward_slope = -0.001
            if upper_slope < min_downward_slope:
                return False, f"Upper channel sloping down ({upper_slope:.4f})"
            if lower_slope < min_downward_slope:
                return False, f"Lower channel sloping down ({lower_slope:.4f})"
        
        # Check parallelism
        slope_difference = abs(upper_slope - lower_slope)
        avg_slope = (abs(upper_slope) + abs(lower_slope)) / 2
        
        if avg_slope > 0.0001:
            slope_divergence = slope_difference / avg_slope
            if slope_divergence > self.max_channel_divergence:
                return False, f"Channels not parallel (divergence: {slope_divergence:.2f})"
        
        # Check retracement depth
        if pole_height > 0 and flag_lows:
            if is_bullish:
                deepest_low = min(l.get('price', float('inf')) for l in flag_lows)
                retracement = pole_end_price - deepest_low
            else:
                highest_high = max(h.get('price', 0) for h in flag_lows)  # flag_lows is actually highs for bear
                retracement = highest_high - pole_end_price
            
            retracement_pct = retracement / pole_height
            
            if retracement_pct < self.min_flag_retracement:
                return False, f"Too shallow ({retracement_pct*100:.1f}% retrace)"
            
            if retracement_pct > self.max_flag_retracement:
                return False, f"Too deep ({retracement_pct*100:.1f}% retrace)"
        
        # Check channel width
        mid_idx = (upper_channel.get('start_idx', 0) + upper_channel.get('end_idx', 0)) / 2
        upper_price_at_mid = upper_slope * mid_idx + upper_channel['intercept']
        lower_price_at_mid = lower_slope * mid_idx + lower_channel['intercept']
        
        if upper_price_at_mid > 0 and lower_price_at_mid > 0:
            channel_width = abs(upper_price_at_mid - lower_price_at_mid)
            avg_price = (upper_price_at_mid + lower_price_at_mid) / 2
            channel_width_pct = channel_width / avg_price
            
            # Channel should be wide enough to be meaningful
            if channel_width_pct < self.min_channel_width_pct:
                return False, f"Channel too narrow ({channel_width_pct*100:.1f}%)"
            
            # But not too wide (might be ranging, not consolidating)
            if channel_width_pct > self.max_channel_width_pct:
                return False, f"Channel too wide ({channel_width_pct*100:.1f}%)"
        
        # Check touch count on channels
        upper_touches = upper_channel.get('touches', 0)
        lower_touches = lower_channel.get('touches', 0)
        
        if upper_touches < 2:
            return False, f"Insufficient upper channel touches ({upper_touches})"
        if lower_touches < 2:
            return False, f"Insufficient lower channel touches ({lower_touches})"
        
        return True, ""
    
    def _validate_time_proportions(
        self,
        pole_duration: int,
        flag_duration: int,
    ) -> tuple[bool, str]:
        """
        Flag should be shorter than pole.
        
        Ideal ratio: Flag = 10-100% of pole duration
        """
        if pole_duration <= 0:
            return False, "Invalid pole duration"
        
        time_ratio = flag_duration / pole_duration
        
        # Flag shouldn't be too quick (< 10% of pole)
        if time_ratio < 0.1:
            return False, f"Flag too short ({time_ratio*100:.0f}% of pole)"
        
        # Flag shouldn't drag on (> 100% of pole)
        if time_ratio > 1.0:
            return False, f"Flag too long ({time_ratio*100:.0f}% of pole)"
        
        return True, ""
    
    def _validate_volume_pattern(
        self,
        candles: List[dict],
        pole_start_idx: int,
        pole_end_idx: int,
        flag_start_idx: int,
        flag_end_idx: int,
    ) -> tuple[bool, str]:
        """
        Ideal volume pattern:
        - High volume during pole (momentum)
        - Declining volume during flag (consolidation)
        """
        # Get pole volume
        pole_volumes = []
        for i in range(pole_start_idx, pole_end_idx + 1):
            if 0 <= i < len(candles):
                pole_volumes.append(candles[i].get('volume', 0))
        
        # Get flag volume
        flag_volumes = []
        for i in range(flag_start_idx, flag_end_idx + 1):
            if 0 <= i < len(candles):
                flag_volumes.append(candles[i].get('volume', 0))
        
        if not pole_volumes or not flag_volumes:
            return True, ""  # Can't validate without volume data
        
        avg_pole_volume = sum(pole_volumes) / len(pole_volumes)
        avg_flag_volume = sum(flag_volumes) / len(flag_volumes)
        
        if avg_pole_volume <= 0:
            return True, ""  # No volume data
        
        # Flag volume should be lower than pole volume (20% decline ideal)
        volume_ratio = avg_flag_volume / avg_pole_volume
        
        if volume_ratio < 0.8:  # Flag volume is 80% or less of pole = good
            return True, ""
        else:
            return False, f"No volume contraction (flag vol {volume_ratio*100:.0f}% of pole)"
    
    def _validate_prior_trend(
        self,
        candles: List[dict],
        pole_start_idx: int,
        is_bullish: bool = True,
        lookback: int = 30,
    ) -> tuple[bool, str]:
        """
        Flag should form in context of existing trend.
        
        Bull flag: Should have uptrend before pole
        Bear flag: Should have downtrend before pole
        """
        start_idx = max(0, pole_start_idx - lookback)
        
        if start_idx >= pole_start_idx or start_idx >= len(candles):
            return True, ""  # Can't validate, assume ok
        
        # Get prices before pole
        early_prices = []
        late_prices = []
        mid_point = start_idx + (pole_start_idx - start_idx) // 2
        
        for i in range(start_idx, mid_point):
            if i < len(candles):
                early_prices.append(candles[i].get('close', 0))
        
        for i in range(mid_point, pole_start_idx):
            if i < len(candles):
                late_prices.append(candles[i].get('close', 0))
        
        if not early_prices or not late_prices:
            return True, ""
        
        early_avg = sum(early_prices) / len(early_prices)
        late_avg = sum(late_prices) / len(late_prices)
        
        if early_avg <= 0:
            return True, ""
        
        trend_change = (late_avg - early_avg) / early_avg
        
        if is_bullish:
            # Bull flag: should have uptrend or neutral before
            if trend_change < -0.02:  # More than 2% decline = wrong context
                return False, f"Downtrend before bull flag ({trend_change*100:.1f}%)"
        else:
            # Bear flag: should have downtrend or neutral before
            if trend_change > 0.02:  # More than 2% rise = wrong context
                return False, f"Uptrend before bear flag ({trend_change*100:.1f}%)"
        
        return True, ""
    
    def _calculate_flag_quality_score(
        self,
        pole_move_pct: float,
        is_pole_clean: bool,
        retracement_pct: float,
        time_ratio: float,
        upper_touches: int,
        lower_touches: int,
        volume_valid: bool = True,
        context_valid: bool = True,
    ) -> float:
        """
        Calculate 0-1 quality score for flag pattern.
        """
        score = 0.0
        
        # Pole quality (40 points max)
        # Pole strength: bigger moves = higher score
        pole_score = min(20, pole_move_pct * 300)  # 6.67% move = 20 points
        pole_score += 20 if is_pole_clean else 10  # Clean pole bonus
        score += pole_score
        
        # Channel quality (25 points max)
        # More touches = better channel
        touch_score = min(15, (upper_touches + lower_touches - 4) * 3)
        touch_score = max(0, touch_score)
        score += touch_score + 10  # Base 10 for valid channel
        
        # Retracement quality (15 points max)
        # Ideal: 50%, acceptable: 30-70%
        if 0.45 <= retracement_pct <= 0.55:
            score += 15
        elif 0.38 <= retracement_pct <= 0.62:
            score += 12
        elif 0.30 <= retracement_pct <= 0.70:
            score += 8
        elif 0.20 <= retracement_pct <= 0.80:
            score += 4
        
        # Time proportion quality (10 points max)
        # Ideal: 30-50%
        if 0.3 <= time_ratio <= 0.5:
            score += 10
        elif 0.2 <= time_ratio <= 0.7:
            score += 6
        elif 0.1 <= time_ratio <= 1.0:
            score += 3
        
        # Volume quality (5 points)
        if volume_valid:
            score += 5
        
        # Context quality (5 points)
        if context_valid:
            score += 5
        
        return min(1.0, score / 100)

    def _check_breakout_confirmation(
        self,
        candles: List[dict],
        upper_channel: dict,
        lower_channel: dict,
        current_idx: int,
        current_price: float,
        breakout_start_idx: int,
        is_bullish: bool = True,
        min_bars: int = 2,
        min_breakout_pct: float = 0.015,
    ) -> tuple[bool, int, str]:
        """
        Confirm flag breakout with multiple criteria.
        
        Returns (is_confirmed, confirmations, reason).
        
        Criteria:
        1. Close above/below channel line
        2. Percentage breakout (clear break)
        3. Time confirmation (sustained)
        4. Volume confirmation
        """
        confirmations = 0
        required = 2
        
        # Get channel price at current index
        if is_bullish:
            if not upper_channel:
                return False, 0, "No upper channel"
            channel = upper_channel
            channel_price = channel['slope'] * current_idx + channel['intercept']
            is_broken = current_price > channel_price
        else:
            if not lower_channel:
                return False, 0, "No lower channel"
            channel = lower_channel
            channel_price = channel['slope'] * current_idx + channel['intercept']
            is_broken = current_price < channel_price
        
        if not is_broken:
            return False, 0, "Price not beyond channel"
        
        # 1. Close above/below channel
        if 0 <= current_idx < len(candles):
            close = candles[current_idx].get('close', current_price)
            if is_bullish:
                if close > channel_price:
                    confirmations += 1
            else:
                if close < channel_price:
                    confirmations += 1
        
        # 2. Percentage breakout (clear break)
        if channel_price > 0:
            breakout_distance = abs(current_price - channel_price)
            breakout_pct = breakout_distance / channel_price
            
            if breakout_pct >= min_breakout_pct:
                confirmations += 1
        
        # 3. Time confirmation (sustained bars beyond channel)
        bars_beyond = current_idx - breakout_start_idx
        if bars_beyond >= min_bars:
            confirmations += 1
        
        # 4. Volume confirmation
        if current_idx < len(candles):
            breakout_volume = candles[current_idx].get('volume', 0)
            
            # Get average flag volume
            flag_volumes = []
            for i in range(breakout_start_idx - 10, breakout_start_idx):
                if 0 <= i < len(candles):
                    flag_volumes.append(candles[i].get('volume', 0))
            
            if flag_volumes and breakout_volume > 0:
                avg_flag_vol = sum(flag_volumes) / len(flag_volumes)
                if avg_flag_vol > 0 and breakout_volume > avg_flag_vol * 1.3:
                    confirmations += 1
        
        # Confirmed if enough criteria met
        is_confirmed = confirmations >= required
        reason = f"{confirmations} of {required} criteria met" if is_confirmed else f"Only {confirmations} of {required} criteria"
        
        return is_confirmed, confirmations, reason
    
    def _calculate_targets(
        self,
        pole_height: float,
        breakout_price: float,
        is_bullish: bool = True,
        validity_score: float = 0.7,
        candles: List[dict] = None,
        pole_start_idx: int = 0,
        pole_end_idx: int = 0,
    ) -> dict:
        """
        Calculate multi-level price targets for flag breakout.
        
        Returns targets dict with conservative, primary, extended, and recommended.
        """
        if is_bullish:
            # Bull flag - project upward
            primary_target = breakout_price + pole_height
            conservative_target = breakout_price + (pole_height * 0.5)
            extended_target = breakout_price + (pole_height * 1.5)
        else:
            # Bear flag - project downward
            primary_target = breakout_price - pole_height
            conservative_target = breakout_price - (pole_height * 0.5)
            extended_target = breakout_price - (pole_height * 1.5)
        
        targets = {
            'primary': primary_target,
            'conservative': conservative_target,
            'extended': extended_target,
            'pole_height': pole_height,
            'breakout_price': breakout_price,
        }
        
        # Adjust recommended target based on quality score
        if validity_score >= 0.8:
            recommended = extended_target
            confidence = 'high'
        elif validity_score >= 0.6:
            recommended = primary_target
            confidence = 'medium'
        else:
            recommended = conservative_target
            confidence = 'low'
        
        # Volume adjustment check
        if candles and pole_start_idx < pole_end_idx:
            # Get average pole volume
            pole_volumes = []
            for i in range(pole_start_idx, pole_end_idx + 1):
                if 0 <= i < len(candles):
                    pole_volumes.append(candles[i].get('volume', 0))
            
            avg_pole_vol = sum(pole_volumes) / len(pole_volumes) if pole_volumes else 0
            
            # Get most recent volume (breakout volume)
            if len(candles) > 0:
                breakout_vol = candles[-1].get('volume', 0)
                
                if avg_pole_vol > 0:
                    volume_ratio = breakout_vol / avg_pole_vol
                    
                    if volume_ratio >= 2.0:
                        # Very high volume - extended target likely
                        targets['volume_signal'] = 'strong'
                        if confidence != 'high':
                            recommended = primary_target
                            confidence = 'medium'
                    elif volume_ratio >= 1.5:
                        targets['volume_signal'] = 'moderate'
                    else:
                        targets['volume_signal'] = 'weak'
                        if confidence == 'high':
                            recommended = primary_target
                            confidence = 'medium'
        
        targets['recommended'] = recommended
        targets['confidence'] = confidence
        
        return targets
    
    def _check_flag_invalidation(
        self,
        pole_start_price: float,
        pole_end_price: float,
        pole_height: float,
        pole_duration: int,
        flag_duration: int,
        upper_channel: dict,
        lower_channel: dict,
        current_price: float,
        current_idx: int,
        is_bullish: bool = True,
        status: str = "forming",
    ) -> tuple[bool, str, str]:
        """
        Check if flag pattern is invalidated.
        
        Returns (is_invalidated, reason, signal).
        
        Invalidation scenarios:
        1. Flag takes too long (> 150% of pole duration)
        2. Excessive retracement (> 80% of pole)
        3. Breaks wrong direction
        4. Failed breakout (price returns to flag)
        5. Exceeds pole start after breakout
        """
        
        # 1. Flag takes too long
        if pole_duration > 0:
            max_flag_duration = pole_duration * 1.5
            if flag_duration > max_flag_duration:
                return True, "flag_formation_too_slow", "NEUTRAL - consolidation, not flag"
        
        # 2. Excessive retracement
        if pole_height > 0:
            if is_bullish:
                # Bull flag: check how much has retraced down
                if upper_channel and lower_channel:
                    flag_low = lower_channel['slope'] * current_idx + lower_channel['intercept']
                    retracement = pole_end_price - flag_low
                    retracement_pct = retracement / pole_height
                    
                    if retracement_pct > 0.80:
                        return True, "excessive_retracement", "BEARISH - likely reversal"
            else:
                # Bear flag: check how much has rallied
                if upper_channel and lower_channel:
                    flag_high = upper_channel['slope'] * current_idx + upper_channel['intercept']
                    retracement = flag_high - pole_end_price
                    retracement_pct = retracement / pole_height
                    
                    if retracement_pct > 0.80:
                        return True, "excessive_retracement", "BULLISH - likely reversal"
        
        # 3. Breaks wrong direction
        if status in ["forming", "complete"]:
            if is_bullish:
                # Bull flag breaking below lower channel = invalidation
                if lower_channel:
                    lower_price = lower_channel['slope'] * current_idx + lower_channel['intercept']
                    if current_price < lower_price * 0.98:  # 2% below
                        return True, "broke_wrong_direction", "STRONG SELL - failed bull flag"
            else:
                # Bear flag breaking above upper channel = invalidation
                if upper_channel:
                    upper_price = upper_channel['slope'] * current_idx + upper_channel['intercept']
                    if current_price > upper_price * 1.02:  # 2% above
                        return True, "broke_wrong_direction", "STRONG BUY - failed bear flag"
        
        # 4. Failed breakout (price returns to flag after breaking out)
        if status == "triggered":
            if is_bullish:
                # Bull flag: price should stay above upper channel
                if upper_channel:
                    upper_price = upper_channel['slope'] * current_idx + upper_channel['intercept']
                    if current_price < upper_price:
                        return True, "failed_breakout", "SELL - failed bull breakout"
            else:
                # Bear flag: price should stay below lower channel
                if lower_channel:
                    lower_price = lower_channel['slope'] * current_idx + lower_channel['intercept']
                    if current_price > lower_price:
                        return True, "failed_breakout", "BUY - failed bear breakdown"
        
        # 5. Exceeds pole start (full pattern reversal)
        if status == "triggered":
            if is_bullish:
                # Bull flag: price should not drop below pole start
                if current_price < pole_start_price:
                    return True, "exceeded_pole_start", "STRONG SELL - full reversal"
            else:
                # Bear flag: price should not rise above pole start
                if current_price > pole_start_price:
                    return True, "exceeded_pole_start", "STRONG BUY - full reversal"
        
        return False, "", ""
    
    def detect(
        self,
        swing_highs: List[dict],
        swing_lows: List[dict],
        candles: List[dict],
        current_index: int,
        current_price: float,
    ) -> List[ChartPattern]:
        """Detect all flag patterns and return list of patterns."""
        self.patterns = []
        self._detect_bull_flags(swing_highs, swing_lows, candles, current_index, current_price)
        self._detect_bear_flags(swing_highs, swing_lows, candles, current_index, current_price)
        return self.patterns
    
    def _detect_bull_flags(
        self,
        swing_highs: List[dict],
        swing_lows: List[dict],
        candles: List[dict],
        current_index: int,
        current_price: float,
    ):
        """Detect Bull Flag patterns with proper validation.
        
        Structure:
        - Sharp upward move (pole) - minimum move with clean price action
        - Downward sloping or sideways consolidation (flag body)
        - Pole height = measured move target on breakout
        
        Points: [pole_start, pole_end, flag_high1, flag_low1, ...]
        """
        if len(swing_highs) < 2 or len(swing_lows) < 2:
            return
        
        for i in range(len(swing_lows) - 1):
            pole_start = swing_lows[i]
            
            # Find the swing high after this low (potential pole end)
            pole_end = None
            for h in swing_highs:
                h_idx = h.get('index', 0)
                if h_idx > pole_start.get('index', 0):
                    pole_end = h
                    break
            
            if pole_end is None:
                continue
            
            pole_start_price = pole_start.get('price', 0)
            pole_end_price = pole_end.get('price', 0)
            pole_start_idx = pole_start.get('index', 0)
            pole_end_idx = pole_end.get('index', 0)
            
            # Pole validation
            pole_height = pole_end_price - pole_start_price
            pole_move_pct = pole_height / pole_start_price if pole_start_price > 0 else 0
            pole_duration = pole_end_idx - pole_start_idx
            
            # Check pole requirements
            if pole_move_pct < self.min_pole_height_pct:
                continue
            if pole_duration > self.max_pole_duration or pole_duration < self.min_pole_duration:
                continue
            
            # Check pole cleanness (minimal pullbacks during formation)
            is_clean, max_pullback = self._check_pole_cleanness(
                candles, pole_start_idx, pole_end_idx, is_bullish=True
            )
            if not is_clean:
                continue
            
            # Look for flag formation after the pole (consolidation)
            flag_highs = [h for h in swing_highs if pole_end_idx < h.get('index', 0) <= current_index]
            flag_lows = [l for l in swing_lows if pole_end_idx < l.get('index', 0) <= current_index]
            
            # Need at least 2 swings on each side for proper channel
            if len(flag_highs) < 2 or len(flag_lows) < 2:
                continue
            
            # Limit flag swings to first 4 of each
            flag_highs = flag_highs[:4]
            flag_lows = flag_lows[:4]
            
            # Check flag duration
            flag_duration = flag_highs[-1].get('index', 0) - pole_end_idx
            if flag_duration > self.max_flag_duration:
                continue
            
            flag_high_prices = [h.get('price', 0) for h in flag_highs]
            flag_low_prices = [l.get('price', 0) for l in flag_lows]
            
            # Check that flag highs are below or at pole end (no breakout yet during formation)
            if max(flag_high_prices) > pole_end_price * 1.01:
                continue
            
            # Construct and validate flag channels
            upper_channel = self._construct_trendline(flag_highs)
            lower_channel = self._construct_trendline(flag_lows)
            
            is_valid_channel, channel_reason = self._validate_flag_channels(
                upper_channel=upper_channel,
                lower_channel=lower_channel,
                pole_height=pole_height,
                pole_end_price=pole_end_price,
                flag_lows=flag_lows,
                is_bullish=True,
            )
            
            if not is_valid_channel:
                continue
            
            # Build pattern
            first_idx = pole_start_idx
            last_idx = max(flag_highs[-1].get('index', 0), flag_lows[-1].get('index', 0))
            
            breakout_level = max(flag_high_prices)
            target_price = breakout_level + pole_height
            
            # Additional validations
            # 1. Time proportion validation
            is_time_valid, time_reason = self._validate_time_proportions(pole_duration, flag_duration)
            if not is_time_valid:
                continue
            
            # 2. Volume validation
            volume_valid, _ = self._validate_volume_pattern(
                candles, pole_start_idx, pole_end_idx, pole_end_idx + 1, last_idx
            )
            
            # 3. Context validation (prior trend)
            context_valid, _ = self._validate_prior_trend(candles, pole_start_idx, is_bullish=True)
            
            # Calculate retracement for quality score
            deepest_low = min(flag_low_prices)
            retracement_pct = (pole_end_price - deepest_low) / pole_height if pole_height > 0 else 0
            time_ratio = flag_duration / pole_duration if pole_duration > 0 else 0
            
            # Calculate comprehensive quality score
            validity_score = self._calculate_flag_quality_score(
                pole_move_pct=pole_move_pct,
                is_pole_clean=is_clean,
                retracement_pct=retracement_pct,
                time_ratio=time_ratio,
                upper_touches=upper_channel.get('touches', 2) if upper_channel else 2,
                lower_touches=lower_channel.get('touches', 2) if lower_channel else 2,
                volume_valid=volume_valid,
                context_valid=context_valid,
            )
            
            is_recent = (current_index - last_idx) < 10
            status = PatternStatus.FORMING if is_recent else PatternStatus.COMPLETE
            
            # Check for breakout with confirmation
            if current_price > breakout_level:
                is_confirmed, conf_count, _ = self._check_breakout_confirmation(
                    candles=candles,
                    upper_channel=upper_channel,
                    lower_channel=lower_channel,
                    current_idx=current_index,
                    current_price=current_price,
                    breakout_start_idx=last_idx,
                    is_bullish=True,
                )
                if is_confirmed:
                    status = PatternStatus.TRIGGERED
                    # Boost validity score for confirmed breakouts
                    validity_score = min(1.0, validity_score + 0.1)
                elif conf_count >= 1:
                    status = PatternStatus.COMPLETE  # Partial breakout
            
            points = [
                PatternPoint(pole_start_idx, pole_start.get('timestamp', 0), pole_start_price, "trough"),
                PatternPoint(pole_end_idx, pole_end.get('timestamp', 0), pole_end_price, "peak"),
            ]
            for h in flag_highs[:2]:
                points.append(PatternPoint(h.get('index', 0), h.get('timestamp', 0), h.get('price', 0), "peak"))
            for l in flag_lows[:2]:
                points.append(PatternPoint(l.get('index', 0), l.get('timestamp', 0), l.get('price', 0), "trough"))
            points.sort(key=lambda p: p.index)
            
            neckline_slope = upper_channel['slope'] if upper_channel else 0
            
            pattern = ChartPattern(
                id=f"bull_flag_{pole_start.get('timestamp', pole_start_idx)}",
                pattern_type=PatternType.BULL_FLAG,
                status=status,
                signal="bullish",
                points=points,
                start_index=first_idx,
                end_index=last_idx,
                start_timestamp=pole_start.get('timestamp', 0),
                end_timestamp=flag_lows[-1].get('timestamp', 0),
                neckline_price=breakout_level,
                neckline_slope=neckline_slope,
                breakout_level=breakout_level,
                breakout_direction="up",
                target_price=target_price,
                pattern_height=pole_height,
                validity_score=validity_score,
            )
            
            self.patterns.append(pattern)
    
    def _detect_bear_flags(
        self,
        swing_highs: List[dict],
        swing_lows: List[dict],
        candles: List[dict],
        current_index: int,
        current_price: float,
    ):
        """Detect Bear Flag patterns with proper validation.
        
        Structure:
        - Sharp downward move (pole) - minimum move with clean price action
        - Upward sloping or sideways consolidation (flag body)
        - Pole height = measured move target on breakout
        
        Points: [pole_start, pole_end, flag_low1, flag_high1, ...]
        """
        if len(swing_highs) < 2 or len(swing_lows) < 2:
            return
        
        for i in range(len(swing_highs) - 1):
            pole_start = swing_highs[i]
            
            pole_end = None
            for l in swing_lows:
                l_idx = l.get('index', 0)
                if l_idx > pole_start.get('index', 0):
                    pole_end = l
                    break
            
            if pole_end is None:
                continue
            
            pole_start_price = pole_start.get('price', 0)
            pole_end_price = pole_end.get('price', 0)
            pole_start_idx = pole_start.get('index', 0)
            pole_end_idx = pole_end.get('index', 0)
            
            # Pole validation
            pole_height = pole_start_price - pole_end_price
            pole_move_pct = pole_height / pole_start_price if pole_start_price > 0 else 0
            pole_duration = pole_end_idx - pole_start_idx
            
            # Check pole requirements
            if pole_move_pct < self.min_pole_height_pct:
                continue
            if pole_duration > self.max_pole_duration or pole_duration < self.min_pole_duration:
                continue
            
            # Check pole cleanness (minimal rallies during formation)
            is_clean, max_pullback = self._check_pole_cleanness(
                candles, pole_start_idx, pole_end_idx, is_bullish=False
            )
            if not is_clean:
                continue
            
            # Look for flag formation after the pole (consolidation)
            flag_highs = [h for h in swing_highs if pole_end_idx < h.get('index', 0) <= current_index]
            flag_lows = [l for l in swing_lows if pole_end_idx < l.get('index', 0) <= current_index]
            
            # Need at least 2 swings on each side for proper channel
            if len(flag_highs) < 2 or len(flag_lows) < 2:
                continue
            
            # Limit flag swings to first 4 of each
            flag_highs = flag_highs[:4]
            flag_lows = flag_lows[:4]
            
            # Check flag duration
            flag_duration = flag_lows[-1].get('index', 0) - pole_end_idx
            if flag_duration > self.max_flag_duration:
                continue
            
            flag_high_prices = [h.get('price', 0) for h in flag_highs]
            flag_low_prices = [l.get('price', 0) for l in flag_lows]
            
            # Check that flag lows are above or at pole end (no breakdown yet during formation)
            if min(flag_low_prices) < pole_end_price * 0.99:
                continue
            
            # Construct and validate flag channels
            upper_channel = self._construct_trendline(flag_highs)
            lower_channel = self._construct_trendline(flag_lows)
            
            is_valid_channel, channel_reason = self._validate_flag_channels(
                upper_channel=upper_channel,
                lower_channel=lower_channel,
                pole_height=pole_height,
                pole_end_price=pole_end_price,
                flag_lows=flag_highs,  # Pass highs for retracement check in bear flag
                is_bullish=False,
            )
            
            if not is_valid_channel:
                continue
            
            # Build pattern
            first_idx = pole_start_idx
            last_idx = max(flag_highs[-1].get('index', 0), flag_lows[-1].get('index', 0))
            
            breakout_level = min(flag_low_prices)
            target_price = breakout_level - pole_height
            
            # Additional validations
            # 1. Time proportion validation
            is_time_valid, time_reason = self._validate_time_proportions(pole_duration, flag_duration)
            if not is_time_valid:
                continue
            
            # 2. Volume validation
            volume_valid, _ = self._validate_volume_pattern(
                candles, pole_start_idx, pole_end_idx, pole_end_idx + 1, last_idx
            )
            
            # 3. Context validation (prior trend)
            context_valid, _ = self._validate_prior_trend(candles, pole_start_idx, is_bullish=False)
            
            # Calculate retracement for quality score
            highest_high = max(flag_high_prices)
            retracement_pct = (highest_high - pole_end_price) / pole_height if pole_height > 0 else 0
            time_ratio = flag_duration / pole_duration if pole_duration > 0 else 0
            
            # Calculate comprehensive quality score
            validity_score = self._calculate_flag_quality_score(
                pole_move_pct=pole_move_pct,
                is_pole_clean=is_clean,
                retracement_pct=retracement_pct,
                time_ratio=time_ratio,
                upper_touches=upper_channel.get('touches', 2) if upper_channel else 2,
                lower_touches=lower_channel.get('touches', 2) if lower_channel else 2,
                volume_valid=volume_valid,
                context_valid=context_valid,
            )
            
            is_recent = (current_index - last_idx) < 10
            status = PatternStatus.FORMING if is_recent else PatternStatus.COMPLETE
            
            # Check for breakout with confirmation
            if current_price < breakout_level:
                is_confirmed, conf_count, _ = self._check_breakout_confirmation(
                    candles=candles,
                    upper_channel=upper_channel,
                    lower_channel=lower_channel,
                    current_idx=current_index,
                    current_price=current_price,
                    breakout_start_idx=last_idx,
                    is_bullish=False,
                )
                if is_confirmed:
                    status = PatternStatus.TRIGGERED
                    # Boost validity score for confirmed breakouts
                    validity_score = min(1.0, validity_score + 0.1)
                elif conf_count >= 1:
                    status = PatternStatus.COMPLETE  # Partial breakdown
            
            points = [
                PatternPoint(pole_start_idx, pole_start.get('timestamp', 0), pole_start_price, "peak"),
                PatternPoint(pole_end_idx, pole_end.get('timestamp', 0), pole_end_price, "trough"),
            ]
            for h in flag_highs[:2]:
                points.append(PatternPoint(h.get('index', 0), h.get('timestamp', 0), h.get('price', 0), "peak"))
            for l in flag_lows[:2]:
                points.append(PatternPoint(l.get('index', 0), l.get('timestamp', 0), l.get('price', 0), "trough"))
            points.sort(key=lambda p: p.index)
            
            neckline_slope = lower_channel['slope'] if lower_channel else 0
            
            pattern = ChartPattern(
                id=f"bear_flag_{pole_start.get('timestamp', pole_start_idx)}",
                pattern_type=PatternType.BEAR_FLAG,
                status=status,
                signal="bearish",
                points=points,
                start_index=first_idx,
                end_index=last_idx,
                start_timestamp=pole_start.get('timestamp', 0),
                end_timestamp=flag_highs[-1].get('timestamp', 0),
                neckline_price=breakout_level,
                neckline_slope=neckline_slope,
                breakout_level=breakout_level,
                breakout_direction="down",
                target_price=target_price,
                pattern_height=pole_height,
                validity_score=validity_score,
            )
            
            self.patterns.append(pattern)
