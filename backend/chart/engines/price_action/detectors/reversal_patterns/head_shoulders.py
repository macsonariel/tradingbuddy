"""
Head and Shoulders Pattern Detector

Detects Head and Shoulders (bearish) and Inverse Head and Shoulders (bullish) patterns.

Head and Shoulders:
- Three peaks: Left Shoulder, Head (highest), Right Shoulder
- Neckline connects the two troughs between peaks
- Bearish reversal signal

Inverse Head and Shoulders:
- Three troughs: Left Shoulder, Head (lowest), Right Shoulder
- Neckline connects the two peaks between troughs
- Bullish reversal signal
"""

from typing import List
from ..pattern_schemas import (
    PatternType, PatternStatus, PatternPoint, ChartPattern
)


class HeadShouldersDetector:
    """Detects head and shoulders patterns"""
    
    def __init__(
        self,
        price_tolerance: float = 0.004,
        min_pattern_bars: int = 10,
        max_pattern_bars: int = 100,
        min_validity_score: float = 0.3,
    ):
        self.price_tolerance = price_tolerance
        self.min_pattern_bars = min_pattern_bars
        self.max_pattern_bars = max_pattern_bars
        self.min_validity_score = min_validity_score
        self.patterns: List[ChartPattern] = []
    
    def _prices_similar(self, p1: float, p2: float) -> bool:
        """Check if two prices are within tolerance"""
        if p1 == 0:
            return p2 == 0
        return abs(p1 - p2) / p1 < self.price_tolerance
    
    def _is_hs_temporally_valid(
        self,
        ls_idx: int,
        h_idx: int,
        rs_idx: int,
        current_index: int,
        timeframe: str = '1h',
        neckline_broken: bool = False,
    ) -> tuple[bool, str]:
        """
        Check temporal validity of H&S pattern.
        
        Returns (is_valid, invalidation_reason).
        
        Checks:
        1. Pattern duration - must not exceed timeframe-based limits
        2. Time asymmetry - left/right sides shouldn't differ by >4x
        3. Excessive delay - if pattern completes but doesn't trigger
        """
        
        # Maximum pattern duration by timeframe (in bars)
        max_durations = {
            '1m': 400,    # ~6.5 hours
            '5m': 350,    # ~1 day
            '15m': 300,   # ~3 days
            '30m': 250,   # ~5 days
            '1h': 200,    # ~8 days
            '2h': 175,    # ~14 days
            '4h': 150,    # ~25 days
            '1d': 100,    # ~3 months
            '1w': 50,     # ~1 year
        }
        
        # Maximum delay after RS before pattern stalls (in bars)
        max_delays = {
            '1m': 80,
            '5m': 60,
            '15m': 50,
            '30m': 40,
            '1h': 30,
            '2h': 25,
            '4h': 20,
            '1d': 10,
            '1w': 5,
        }
        
        # Get thresholds for this timeframe (default to 1h if unknown)
        max_duration = max_durations.get(timeframe, 200)
        max_delay = max_delays.get(timeframe, 30)
        
        # 1. Pattern Duration Check
        pattern_duration = rs_idx - ls_idx
        if pattern_duration > max_duration:
            return False, f"Pattern too extended ({pattern_duration} bars > {max_duration} max)"
        
        # 2. Time Asymmetry Check
        left_duration = h_idx - ls_idx
        right_duration = rs_idx - h_idx
        
        if left_duration > 0 and right_duration > 0:
            time_ratio = right_duration / left_duration
            if time_ratio > 4.0:
                return False, f"Right side too long (ratio: {time_ratio:.1f}x)"
            if time_ratio < 0.25:
                return False, f"Left side too long (ratio: {1/time_ratio:.1f}x)"
        
        # 3. Excessive Delay After Completion
        bars_since_rs = current_index - rs_idx
        if bars_since_rs > max_delay and not neckline_broken:
            return False, f"Pattern stalled ({bars_since_rs} bars since RS, no breakout)"
        
        return True, ""

    def _is_hs_context_valid(
        self,
        ls_price: float,
        h_price: float,
        rs_price: float,
        ls_idx: int,
        candles: List[dict],
        is_bearish: bool = True,
        min_trend_pct: float = 0.02,
        min_height_pct: float = 0.015,
    ) -> tuple[bool, str]:
        """
        Check context validity of H&S pattern.
        
        Returns (is_valid, invalidation_reason).
        
        Checks:
        1. Prior trend - H&S needs uptrend before, Inv H&S needs downtrend
        2. Pattern size - must be significant, not just noise
        """
        
        # 1. Check Prior Trend Context
        lookback = min(50, ls_idx)  # Look back up to 50 bars before LS
        if lookback >= 15:
            prices_before = []
            for i in range(ls_idx - lookback, ls_idx):
                if 0 <= i < len(candles):
                    prices_before.append(candles[i].get('close', 0))
            
            if len(prices_before) >= 15:
                early_avg = sum(prices_before[:15]) / 15
                late_avg = sum(prices_before[-15:]) / 15
                
                if early_avg > 0:
                    trend_change = (late_avg - early_avg) / early_avg
                    
                    if is_bearish:
                        # H&S (bearish) requires prior uptrend
                        if trend_change < min_trend_pct:
                            return False, f"No uptrend before pattern (trend: {trend_change*100:.1f}%)"
                    else:
                        # Inverse H&S (bullish) requires prior downtrend
                        if trend_change > -min_trend_pct:
                            return False, f"No downtrend before pattern (trend: {trend_change*100:.1f}%)"
        
        # 2. Check Pattern Size (not noise)
        if is_bearish:
            # H&S: head is highest, find lowest point
            lowest_point = min(ls_price, rs_price)  # Use shoulder lows as reference
            pattern_height = h_price - lowest_point
            reference_price = h_price
        else:
            # Inverse H&S: head is lowest, find highest point
            highest_point = max(ls_price, rs_price)  # Use shoulder highs as reference
            pattern_height = highest_point - h_price
            reference_price = highest_point
        
        if reference_price > 0:
            height_pct = pattern_height / reference_price
            if height_pct < min_height_pct:
                return False, f"Pattern too small ({height_pct*100:.2f}% height, need {min_height_pct*100}%)"
        
        return True, ""

    def _validate_neckline_break(
        self,
        neckline_price: float,
        neckline_at_current: float,
        pattern_height: float,
        rs_idx: int,
        current_index: int,
        current_price: float,
        candles: List[dict],
        is_bearish: bool = True,
    ) -> tuple[str, bool, str]:
        """
        Validate the quality of a neckline break.
        
        Returns (status, is_valid_break, reason).
        
        Status can be:
        - "TRIGGERED" - valid confirmed break
        - "FORMING" - break not confirmed yet
        - "FAILED" - false breakdown, pattern invalidated
        
        Checks:
        1. False breakdown - price returns above neckline
        2. Break confirmation - need close + penetration + time
        3. Gap breaks - large gaps are questionable
        """
        
        # Count bars and price behavior after RS
        bars_after_rs = current_index - rs_idx
        if bars_after_rs < 1:
            return "FORMING", True, ""
        
        # Get candle data after RS
        candles_after_rs = []
        for i in range(rs_idx + 1, min(current_index + 1, len(candles))):
            if i < len(candles):
                candles_after_rs.append(candles[i])
        
        if not candles_after_rs:
            return "FORMING", True, ""
        
        if is_bearish:
            # H&S: neckline break is price going BELOW neckline
            
            # Check current state
            close_price = current_price
            if close_price > neckline_at_current:
                # Price is above neckline now
                
                # Count how many bars were below neckline
                bars_below = 0
                min_low = float('inf')
                for c in candles_after_rs:
                    c_low = c.get('low', float('inf'))
                    c_close = c.get('close', float('inf'))
                    c_idx = c.get('index', current_index)
                    
                    # Calculate neckline at this bar's position
                    # (simplified - using current neckline level)
                    if c_low < neckline_at_current or c_close < neckline_at_current:
                        bars_below += 1
                    if c_low < min_low:
                        min_low = c_low
                
                # False breakdown check
                if bars_below > 0:
                    if bars_below < 3:
                        return "FAILED", False, f"False breakdown ({bars_below} bars below, price back above)"
                    
                    # Even if longer, if price rallies strongly back
                    if close_price > neckline_at_current * 1.02:
                        return "FAILED", False, "Failed breakdown (price 2%+ above neckline)"
                
                return "FORMING", True, ""  # Not yet broken
            
            else:
                # Price is below neckline - validate the break
                confirmations = 0
                
                # 1. Close below neckline
                if close_price < neckline_at_current:
                    confirmations += 1
                
                # 2. Penetration depth
                current_low = candles[-1].get('low', current_price) if candles else current_price
                if neckline_at_current > 0:
                    penetration = (neckline_at_current - current_low) / neckline_at_current
                    if penetration >= 0.03:  # 3% penetration
                        confirmations += 1
                
                # 3. Time below neckline
                bars_below = 0
                for c in candles_after_rs:
                    if c.get('close', float('inf')) < neckline_at_current:
                        bars_below += 1
                if bars_below >= 3:
                    confirmations += 1
                
                # 4. Gap check (for stocks mainly, rare in crypto)
                if len(candles_after_rs) >= 2:
                    prev_close = candles_after_rs[-2].get('close', 0) if len(candles_after_rs) >= 2 else 0
                    curr_open = candles_after_rs[-1].get('open', 0)
                    if prev_close > neckline_at_current and curr_open < neckline_at_current:
                        gap_size = prev_close - curr_open
                        if pattern_height > 0 and gap_size > pattern_height * 0.5:
                            # Large gap - questionable
                            confirmations -= 1  # Reduce confidence
                
                if confirmations >= 2:
                    return "TRIGGERED", True, ""
                else:
                    return "FORMING", True, f"Unconfirmed break ({confirmations}/2 confirmations)"
        
        else:
            # Inverse H&S: neckline break is price going ABOVE neckline
            
            close_price = current_price
            if close_price < neckline_at_current:
                # Price is below neckline now
                
                bars_above = 0
                for c in candles_after_rs:
                    c_high = c.get('high', 0)
                    c_close = c.get('close', 0)
                    if c_high > neckline_at_current or c_close > neckline_at_current:
                        bars_above += 1
                
                # False breakout check
                if bars_above > 0:
                    if bars_above < 3:
                        return "FAILED", False, f"False breakout ({bars_above} bars above, price back below)"
                    
                    if close_price < neckline_at_current * 0.98:
                        return "FAILED", False, "Failed breakout (price 2%+ below neckline)"
                
                return "FORMING", True, ""
            
            else:
                # Price is above neckline - validate
                confirmations = 0
                
                if close_price > neckline_at_current:
                    confirmations += 1
                
                current_high = candles[-1].get('high', current_price) if candles else current_price
                if neckline_at_current > 0:
                    penetration = (current_high - neckline_at_current) / neckline_at_current
                    if penetration >= 0.03:
                        confirmations += 1
                
                bars_above = 0
                for c in candles_after_rs:
                    if c.get('close', 0) > neckline_at_current:
                        bars_above += 1
                if bars_above >= 3:
                    confirmations += 1
                
                if confirmations >= 2:
                    return "TRIGGERED", True, ""
                else:
                    return "FORMING", True, f"Unconfirmed break ({confirmations}/2 confirmations)"
        
        return "FORMING", True, ""

    def _check_post_breakdown_validity(
        self,
        h_price: float,
        neckline_at_current: float,
        target_price: float,
        pattern_height: float,
        current_price: float,
        candles: List[dict],
        rs_idx: int,
        current_index: int,
        is_bearish: bool = True,
    ) -> tuple[str, str]:
        """
        Check post-breakdown validity of triggered patterns.
        
        Returns (status, signal).
        
        Status can be:
        - "VALID" - pattern proceeding as expected
        - "FAILED" - pattern invalidated
        - "WEAK" - pattern underperforming
        
        Checks:
        1. Neckline reclaim - price returns above/below neckline
        2. Head violation - price exceeds head level
        3. Target failure - price reverses before 50% of target
        """
        
        # Get price history after RS
        candles_after_rs = []
        for i in range(rs_idx + 1, min(current_index + 1, len(candles))):
            if i < len(candles):
                candles_after_rs.append(candles[i])
        
        if is_bearish:
            # H&S (bearish) - breakdown should send price lower
            
            # 1. Check for neckline reclaim (price back above neckline)
            if current_price > neckline_at_current:
                return "FAILED", "Neckline reclaimed - breakdown failed, bullish signal"
            
            # 2. Check if price exceeded head level (new high)
            if current_price > h_price:
                return "FAILED", "New high above head - pattern completely invalidated, strong buy"
            
            # Check if any candle after breakdown went above head
            for c in candles_after_rs:
                if c.get('high', 0) > h_price:
                    return "FAILED", "Price exceeded head - pattern invalidated"
            
            # 3. Check target progress (only if we have price movement)
            if candles_after_rs:
                lowest_price = min(c.get('low', float('inf')) for c in candles_after_rs)
                min_move_target = neckline_at_current - (pattern_height * 0.5)  # 50% of target
                
                # If price reversed before reaching 50% of target
                if lowest_price > min_move_target:
                    # Check if price is moving back up significantly
                    if current_price > lowest_price * 1.02:  # Bounced 2%+ from low
                        return "WEAK", f"Underperforming - only reached {((neckline_at_current - lowest_price) / pattern_height * 100):.0f}% of target"
            
            return "VALID", ""
        
        else:
            # Inverse H&S (bullish) - breakout should send price higher
            
            # 1. Check for neckline loss (price back below neckline)
            if current_price < neckline_at_current:
                return "FAILED", "Neckline lost - breakout failed, bearish signal"
            
            # 2. Check if price exceeded head level (new low)
            if current_price < h_price:
                return "FAILED", "New low below head - pattern completely invalidated, strong sell"
            
            # Check if any candle after breakout went below head
            for c in candles_after_rs:
                if c.get('low', float('inf')) < h_price:
                    return "FAILED", "Price exceeded head - pattern invalidated"
            
            # 3. Check target progress
            if candles_after_rs:
                highest_price = max(c.get('high', 0) for c in candles_after_rs)
                min_move_target = neckline_at_current + (pattern_height * 0.5)  # 50% of target
                
                if highest_price < min_move_target:
                    if current_price < highest_price * 0.98:  # Dropped 2%+ from high
                        return "WEAK", f"Underperforming - only reached {((highest_price - neckline_at_current) / pattern_height * 100):.0f}% of target"
            
            return "VALID", ""

    def _validate_volume_pattern(
        self,
        ls_idx: int,
        h_idx: int,
        rs_idx: int,
        candles: List[dict],
        current_index: int,
        neckline_broken: bool = False,
        breakdown_failed: bool = False,
        is_bearish: bool = True,
    ) -> tuple[str, list, str]:
        """
        Validate volume pattern for H&S.
        
        Returns (status, issues, signal).
        
        Status can be:
        - "VALID" - proper volume pattern
        - "QUESTIONABLE" - volume pattern has issues
        - "INVALIDATED" - high volume reversal (very bullish/bearish)
        
        Ideal H&S volume:
        - Head has highest volume (true exhaustion)
        - RS has declining volume (bulls giving up)
        - Breakdown has high volume (conviction)
        """
        
        issues = []
        
        # Get volumes at key points
        def get_volume_at_idx(idx: int) -> float:
            if 0 <= idx < len(candles):
                return candles[idx].get('volume', 0)
            return 0
        
        def get_avg_volume(lookback: int = 20) -> float:
            start = max(0, ls_idx - lookback)
            volumes = [candles[i].get('volume', 0) for i in range(start, ls_idx) if i < len(candles)]
            return sum(volumes) / len(volumes) if volumes else 0
        
        ls_volume = get_volume_at_idx(ls_idx)
        h_volume = get_volume_at_idx(h_idx)
        rs_volume = get_volume_at_idx(rs_idx)
        avg_volume = get_avg_volume()
        
        # Get breakdown volume (average of a few bars after RS)
        break_volumes = []
        for i in range(rs_idx + 1, min(rs_idx + 6, len(candles))):
            break_volumes.append(get_volume_at_idx(i))
        break_volume = sum(break_volumes) / len(break_volumes) if break_volumes else 0
        
        if is_bearish:
            # H&S: Check bearish volume confirmation
            
            # 1. Head should have highest volume (exhaustion)
            if h_volume > 0:
                if h_volume < ls_volume and h_volume < rs_volume:
                    issues.append("head_volume_not_highest")
            
            # 2. RS volume should decline (bulls giving up)
            if rs_volume > 0 and ls_volume > 0:
                if rs_volume > ls_volume * 1.2:  # RS volume 20%+ higher than LS
                    issues.append("rising_shoulder_volume")
            
            # 3. Breakdown should have high volume (conviction)
            if neckline_broken and avg_volume > 0:
                if break_volume < avg_volume * 1.2:
                    issues.append("weak_breakdown_volume")
            
            # 4. High volume failed breakdown - VERY bullish
            if breakdown_failed and avg_volume > 0:
                if break_volume > avg_volume * 2.0:
                    return "INVALIDATED", ["high_volume_reversal"], "STRONG BUY - capitulation reversal"
            
        else:
            # Inverse H&S: Check bullish volume confirmation
            
            # 1. Head should have highest volume (capitulation)
            if h_volume > 0:
                if h_volume < ls_volume and h_volume < rs_volume:
                    issues.append("head_volume_not_highest")
            
            # 2. RS volume should decline
            if rs_volume > 0 and ls_volume > 0:
                if rs_volume > ls_volume * 1.2:
                    issues.append("rising_shoulder_volume")
            
            # 3. Breakout should have high volume
            if neckline_broken and avg_volume > 0:
                if break_volume < avg_volume * 1.2:
                    issues.append("weak_breakout_volume")
            
            # 4. High volume failed breakout - VERY bearish
            if breakdown_failed and avg_volume > 0:
                if break_volume > avg_volume * 2.0:
                    return "INVALIDATED", ["high_volume_reversal"], "STRONG SELL - failed rally reversal"
        
        # Determine status
        if len(issues) >= 2:
            return "QUESTIONABLE", issues, "Volume pattern has multiple issues"
        elif len(issues) == 1:
            return "VALID", issues, f"Minor volume issue: {issues[0]}"
        else:
            return "VALID", [], ""

    def _check_htf_context(
        self,
        htf_candles: List[dict] = None,
        is_bearish: bool = True,
        min_trend_pct: float = 0.03,
    ) -> tuple[str, str]:
        """
        Check higher timeframe context.
        
        Returns (status, reason).
        
        Status can be:
        - "VALID" - HTF context supports pattern
        - "QUESTIONABLE" - HTF contradicts pattern
        - "UNKNOWN" - No HTF data available
        
        A bearish H&S in a strong HTF uptrend is likely just a pullback.
        A bullish Inv H&S in a strong HTF downtrend is likely just a bounce.
        """
        
        if not htf_candles or len(htf_candles) < 30:
            return "UNKNOWN", "No HTF data available"
        
        # Calculate HTF trend
        lookback = min(50, len(htf_candles))
        recent_candles = htf_candles[-lookback:]
        
        # Get early and late prices
        early_prices = [c.get('close', 0) for c in recent_candles[:15]]
        late_prices = [c.get('close', 0) for c in recent_candles[-15:]]
        
        early_avg = sum(early_prices) / len(early_prices) if early_prices else 0
        late_avg = sum(late_prices) / len(late_prices) if late_prices else 0
        
        if early_avg <= 0:
            return "UNKNOWN", "Invalid HTF price data"
        
        trend_change = (late_avg - early_avg) / early_avg
        
        # Check for higher highs / higher lows or lower highs / lower lows
        highs = [c.get('high', 0) for c in recent_candles]
        lows = [c.get('low', 0) for c in recent_candles]
        
        # Simple HH/HL check (last 3 swing points)
        recent_max = max(highs[-20:]) if len(highs) >= 20 else max(highs)
        prior_max = max(highs[:20]) if len(highs) >= 20 else max(highs)
        recent_min = min(lows[-20:]) if len(lows) >= 20 else min(lows)
        prior_min = min(lows[:20]) if len(lows) >= 20 else min(lows)
        
        # Determine HTF structure
        htf_uptrend = recent_max > prior_max and recent_min > prior_min
        htf_downtrend = recent_max < prior_max and recent_min < prior_min
        
        if is_bearish:
            # H&S (bearish pattern) - check if HTF is in strong uptrend
            if trend_change > min_trend_pct and htf_uptrend:
                return "QUESTIONABLE", f"HTF in uptrend ({trend_change*100:.1f}%) - pattern may be just a pullback"
            elif trend_change > min_trend_pct * 2:  # Very strong uptrend
                return "QUESTIONABLE", f"Strong HTF uptrend ({trend_change*100:.1f}%) contradicts bearish pattern"
        else:
            # Inverse H&S (bullish pattern) - check if HTF is in strong downtrend
            if trend_change < -min_trend_pct and htf_downtrend:
                return "QUESTIONABLE", f"HTF in downtrend ({trend_change*100:.1f}%) - pattern may be just a bounce"
            elif trend_change < -min_trend_pct * 2:  # Very strong downtrend
                return "QUESTIONABLE", f"Strong HTF downtrend ({trend_change*100:.1f}%) contradicts bullish pattern"
        
        return "VALID", ""

    def _is_hs_structurally_valid(
        self,
        ls_price: float,
        h_price: float,
        rs_price: float,
        trough1_price: float,
        trough2_price: float,
        ls_idx: int,
        h_idx: int,
        rs_idx: int,
        swing_highs: List[dict],
        is_bearish: bool = True,
    ) -> tuple[bool, str]:
        """
        Check structural validity of H&S pattern.
        
        Returns (is_valid, invalidation_reason).
        
        Checks:
        1. Head height violations - head must be apex
        2. Shoulder asymmetry - extreme asymmetry invalidates
        3. Neckline violation during formation
        4. RS exceeds head - pattern breaks
        5. Subsequent highs after RS (uptrend resuming)
        """
        
        if is_bearish:
            # 1. Head Height Violations - Head must be highest point
            if h_price <= ls_price:
                return False, "Head not higher than left shoulder"
            if h_price <= rs_price:
                return False, "Head not higher than right shoulder"
            
            # 2. Shoulder Asymmetry (Extreme) - More than 50% difference invalidates
            head_prominence = h_price - max(ls_price, rs_price)
            if head_prominence > 0:
                shoulder_difference = abs(ls_price - rs_price)
                asymmetry_ratio = shoulder_difference / head_prominence
                if asymmetry_ratio > 0.5:
                    return False, f"Shoulders too asymmetric (ratio: {asymmetry_ratio:.2f})"
            
            # 3. Neckline Violation During Formation
            neckline_price = (trough1_price + trough2_price) / 2
            
            # RS's corresponding trough (trough2) should be near neckline
            # Check if trough2 breaks significantly below neckline (>3% below)
            if trough2_price < neckline_price * 0.97:
                return False, "Premature neckline break during formation"
            
            # Check if trough2 doesn't come close enough to neckline (>3% above)
            if trough2_price > trough1_price * 1.03:
                return False, "RS trough didn't test neckline zone"
            
            # 4. Check for RS exceeding head - look for higher high after RS forms
            for sw in swing_highs:
                sw_idx = sw.get('index', 0)
                sw_price = sw.get('price', 0)
                # Look at swings after RS that aren't part of the pattern
                if sw_idx > rs_idx:
                    if sw_price > h_price:
                        return False, "Subsequent swing exceeded head - uptrend resuming"
                    # Also check if uptrend resuming (higher than RS by 5%)
                    if sw_price > rs_price * 1.05 and sw_price > ls_price:
                        return False, "Uptrend resuming after RS"
                    # Only check the first few swings after RS
                    if sw_idx > rs_idx + 30:
                        break
        
        else:
            # Inverse H&S - opposite logic
            
            # 1. Head Height Violations - Head must be lowest point
            if h_price >= ls_price:
                return False, "Head not lower than left shoulder"
            if h_price >= rs_price:
                return False, "Head not lower than right shoulder"
            
            # 2. Shoulder Asymmetry (Extreme)
            head_prominence = min(ls_price, rs_price) - h_price
            if head_prominence > 0:
                shoulder_difference = abs(ls_price - rs_price)
                asymmetry_ratio = shoulder_difference / head_prominence
                if asymmetry_ratio > 0.5:
                    return False, f"Shoulders too asymmetric (ratio: {asymmetry_ratio:.2f})"
            
            # 3. Neckline Violation During Formation
            neckline_price = (trough1_price + trough2_price) / 2  # These are peak prices for inverse
            
            # Check if peak2 breaks significantly above neckline (>3% above)
            if trough2_price > neckline_price * 1.03:
                return False, "Premature neckline break during formation"
            
            # 4. Check for RS exceeding head (going lower)
            for sw in swing_highs:  # This is actually swing_lows passed for inverse
                sw_idx = sw.get('index', 0)
                sw_price = sw.get('price', 0)
                if sw_idx > rs_idx:
                    if sw_price < h_price:
                        return False, "Subsequent swing exceeded head - downtrend resuming"
                    if sw_price < rs_price * 0.95 and sw_price < ls_price:
                        return False, "Downtrend resuming after RS"
                    if sw_idx > rs_idx + 30:
                        break
        
        return True, ""

    
    def _calculate_hs_validity_score(
        self,
        ls_price: float,
        h_price: float,
        rs_price: float,
        trough1_price: float,
        trough2_price: float,
        ls_idx: int,
        h_idx: int,
        rs_idx: int,
        is_bearish: bool = True,
    ) -> float:
        """
        Calculate validity score for H&S patterns.
        
        Scoring factors:
        - Shoulder symmetry (30%): How close LS and RS prices are
        - Head prominence (25%): How much higher/lower the head is vs shoulders
        - Neckline precision (20%): How well the troughs align
        - Time symmetry (15%): Duration balance between left and right sides
        - Minimum size (10%): Pattern meets minimum height/duration thresholds
        
        Returns score from 0.0 to 1.0
        """
        score = 0.0
        
        # 1. Shoulder symmetry (30 points max)
        if max(ls_price, rs_price) > 0:
            shoulder_diff = abs(ls_price - rs_price) / max(ls_price, rs_price)
            shoulder_score = max(0.0, 30.0 * (1.0 - shoulder_diff / 0.03))
        else:
            shoulder_score = 0.0
        score += shoulder_score
        
        # 2. Head prominence (25 points max)
        avg_shoulder = (ls_price + rs_price) / 2
        if avg_shoulder > 0:
            if is_bearish:
                head_prominence = (h_price - avg_shoulder) / avg_shoulder
            else:
                head_prominence = (avg_shoulder - h_price) / avg_shoulder
            prominence_score = min(25.0, 25.0 * (head_prominence / 0.02))
            prominence_score = max(0.0, prominence_score)
        else:
            prominence_score = 0.0
        score += prominence_score
        
        # 3. Neckline precision (20 points max)
        if max(trough1_price, trough2_price) > 0:
            neckline_diff = abs(trough1_price - trough2_price) / max(trough1_price, trough2_price)
            neckline_score = max(0.0, 20.0 * (1.0 - neckline_diff / 0.02))
        else:
            neckline_score = 0.0
        score += neckline_score
        
        # 4. Time symmetry (15 points max)
        left_duration = h_idx - ls_idx
        right_duration = rs_idx - h_idx
        if max(left_duration, right_duration) > 0:
            time_ratio = min(left_duration, right_duration) / max(left_duration, right_duration)
            time_score = 15.0 * time_ratio
        else:
            time_score = 0.0
        score += time_score
        
        # 5. Minimum size bonus (10 points max)
        avg_trough = (trough1_price + trough2_price) / 2
        pattern_height = abs(h_price - avg_trough)
        pattern_width = rs_idx - ls_idx
        
        if h_price > 0:
            height_pct = pattern_height / h_price
            if height_pct >= 0.01 and pattern_width >= 15:
                size_score = 10.0
            elif height_pct >= 0.005 and pattern_width >= 10:
                size_score = 5.0
            else:
                size_score = 0.0
        else:
            size_score = 0.0
        score += size_score
        
        return score / 100.0
    
    def detect(
        self,
        swing_highs: List[dict],
        swing_lows: List[dict],
        candles: List[dict],
        current_index: int,
        current_price: float,
        timeframe: str = '1h',
        htf_candles: List[dict] = None,
    ) -> List[ChartPattern]:
        """Detect all head and shoulders patterns and return list of patterns.
        
        Args:
            htf_candles: Optional higher timeframe candles for multi-TF validation
        """
        self.patterns = []
        self._detect_head_shoulders(swing_highs, swing_lows, candles, current_index, current_price, timeframe, htf_candles)
        self._detect_inverse_head_shoulders(swing_highs, swing_lows, candles, current_index, current_price, timeframe, htf_candles)
        return self.patterns
    
    def _detect_head_shoulders(
        self,
        swing_highs: List[dict],
        swing_lows: List[dict],
        candles: List[dict],
        current_index: int,
        current_price: float,
        timeframe: str = '1h',
        htf_candles: List[dict] = None,
    ):
        """Detect Head and Shoulders pattern (bearish reversal)."""
        if len(swing_highs) < 3:
            return
        
        used_swings = set()
        
        for i in range(len(swing_highs) - 2):
            left_shoulder = swing_highs[i]
            head = swing_highs[i + 1]
            right_shoulder = swing_highs[i + 2]
            
            ls_idx = left_shoulder.get('index', 0)
            h_idx = head.get('index', 0)
            rs_idx = right_shoulder.get('index', 0)
            
            if ls_idx in used_swings or h_idx in used_swings or rs_idx in used_swings:
                continue
            
            ls_price = left_shoulder.get('price', 0)
            h_price = head.get('price', 0)
            rs_price = right_shoulder.get('price', 0)
            
            pattern_bars = rs_idx - ls_idx
            if pattern_bars < self.min_pattern_bars or pattern_bars > self.max_pattern_bars * 1.5:
                continue
            
            if h_price <= ls_price or h_price <= rs_price:
                continue
            
            if not self._prices_similar(ls_price, rs_price):
                continue
            
            # Find start_low
            start_low = None
            for sw in reversed(swing_lows):
                sw_idx = sw.get('index', 0)
                if sw_idx < ls_idx:
                    start_low = sw
                    break
            
            # Find trough1 and trough2
            trough1 = None
            trough1_price = float('inf')
            for sw in swing_lows:
                sw_idx = sw.get('index', 0)
                if ls_idx < sw_idx < h_idx:
                    if sw.get('price', float('inf')) < trough1_price:
                        trough1_price = sw.get('price')
                        trough1 = sw
            
            trough2 = None
            trough2_price = float('inf')
            for sw in swing_lows:
                sw_idx = sw.get('index', 0)
                if h_idx < sw_idx < rs_idx:
                    if sw.get('price', float('inf')) < trough2_price:
                        trough2_price = sw.get('price')
                        trough2 = sw
            
            if trough1 is None or trough2 is None:
                continue
            
            # Find end_low
            end_low = None
            for sw in swing_lows:
                sw_idx = sw.get('index', 0)
                if sw_idx > rs_idx:
                    end_low = sw
                    break
            
            trough1_idx = trough1.get('index', 0)
            trough2_idx = trough2.get('index', 0)
            
            # Structural validation - check for invalidation conditions
            is_valid, invalidation_reason = self._is_hs_structurally_valid(
                ls_price=ls_price,
                h_price=h_price,
                rs_price=rs_price,
                trough1_price=trough1_price,
                trough2_price=trough2_price,
                ls_idx=ls_idx,
                h_idx=h_idx,
                rs_idx=rs_idx,
                swing_highs=swing_highs,
                is_bearish=True,
            )
            if not is_valid:
                continue  # Skip invalidated patterns
            
            neckline_price = (trough1_price + trough2_price) / 2
            neckline_slope = (trough2_price - trough1_price) / (trough2_idx - trough1_idx) if trough2_idx != trough1_idx else 0
            
            # Check if neckline is broken (for temporal validation)
            neckline_at_current = neckline_price + neckline_slope * (current_index - trough1_idx)
            neckline_broken = current_price < neckline_at_current
            
            # Temporal validation - check for time-based invalidation
            is_temporal_valid, temporal_reason = self._is_hs_temporally_valid(
                ls_idx=ls_idx,
                h_idx=h_idx,
                rs_idx=rs_idx,
                current_index=current_index,
                timeframe=timeframe,
                neckline_broken=neckline_broken,
            )
            if not is_temporal_valid:
                continue  # Skip patterns that are too old or stalled
            
            # Context validation - check trend and pattern size
            is_context_valid, context_reason = self._is_hs_context_valid(
                ls_price=ls_price,
                h_price=h_price,
                rs_price=rs_price,
                ls_idx=ls_idx,
                candles=candles,
                is_bearish=True,
            )
            if not is_context_valid:
                continue  # Skip patterns in wrong context
            
            pattern_height = h_price - neckline_price
            target_price = neckline_price - pattern_height
            
            validity_score = self._calculate_hs_validity_score(
                ls_price=ls_price,
                h_price=h_price,
                rs_price=rs_price,
                trough1_price=trough1_price,
                trough2_price=trough2_price,
                ls_idx=ls_idx,
                h_idx=h_idx,
                rs_idx=rs_idx,
                is_bearish=True,
            )
            
            if validity_score < self.min_validity_score:
                continue
            
            # Volume validation (optional - adjusts score)
            vol_status, vol_issues, vol_signal = self._validate_volume_pattern(
                ls_idx=ls_idx,
                h_idx=h_idx,
                rs_idx=rs_idx,
                candles=candles,
                current_index=current_index,
                neckline_broken=neckline_broken,
                breakdown_failed=False,
                is_bearish=True,
            )
            
            # Adjust validity score based on volume
            if vol_status == "QUESTIONABLE":
                validity_score *= 0.7  # Reduce score by 30%
            elif vol_status == "INVALIDATED":
                continue  # Skip pattern - high volume reversal
            
            # HTF context validation (if HTF data available)
            if htf_candles:
                htf_status, htf_reason = self._check_htf_context(
                    htf_candles=htf_candles,
                    is_bearish=True,
                )
                if htf_status == "QUESTIONABLE":
                    validity_score *= 0.8  # Reduce score by 20%
            
            is_recent = (current_index - rs_idx) < 20
            
            # Validate neckline break quality
            break_status, is_valid_break, break_reason = self._validate_neckline_break(
                neckline_price=neckline_price,
                neckline_at_current=neckline_at_current,
                pattern_height=pattern_height,
                rs_idx=rs_idx,
                current_index=current_index,
                current_price=current_price,
                candles=candles,
                is_bearish=True,
            )
            
            if not is_valid_break:
                continue  # Pattern failed (false breakdown)
            
            if break_status == "TRIGGERED":
                status = PatternStatus.TRIGGERED
                
                # Check post-breakdown validity for triggered patterns
                post_status, post_signal = self._check_post_breakdown_validity(
                    h_price=h_price,
                    neckline_at_current=neckline_at_current,
                    target_price=target_price,
                    pattern_height=pattern_height,
                    current_price=current_price,
                    candles=candles,
                    rs_idx=rs_idx,
                    current_index=current_index,
                    is_bearish=True,
                )
                if post_status == "FAILED":
                    status = PatternStatus.FAILED
                    continue  # Skip failed patterns
                    
            elif break_status == "FAILED":
                status = PatternStatus.FAILED
                continue  # Skip failed patterns
            elif is_recent:
                status = PatternStatus.FORMING if (current_index - rs_idx) < 5 else PatternStatus.COMPLETE
            else:
                status = PatternStatus.COMPLETE
            
            if status == PatternStatus.FORMING and not is_recent:
                continue
            
            points = []
            if start_low:
                points.append(PatternPoint(
                    start_low.get('index', 0),
                    start_low.get('timestamp', 0),
                    start_low.get('price', 0),
                    "trough"
                ))
            
            points.append(PatternPoint(ls_idx, left_shoulder.get('timestamp', 0), ls_price, "peak"))
            points.append(PatternPoint(trough1_idx, trough1.get('timestamp', 0), trough1_price, "trough"))
            points.append(PatternPoint(h_idx, head.get('timestamp', 0), h_price, "peak"))
            points.append(PatternPoint(trough2_idx, trough2.get('timestamp', 0), trough2_price, "trough"))
            points.append(PatternPoint(rs_idx, right_shoulder.get('timestamp', 0), rs_price, "peak"))
            
            if end_low:
                points.append(PatternPoint(
                    end_low.get('index', 0),
                    end_low.get('timestamp', 0),
                    end_low.get('price', 0),
                    "trough"
                ))
            
            pattern = ChartPattern(
                id=f"head_shoulders_{left_shoulder.get('timestamp', ls_idx)}",
                pattern_type=PatternType.HEAD_SHOULDERS,
                status=status,
                signal="bearish",
                points=points,
                start_index=start_low.get('index', ls_idx) if start_low else ls_idx,
                end_index=end_low.get('index', rs_idx) if end_low else rs_idx,
                start_timestamp=start_low.get('timestamp', 0) if start_low else left_shoulder.get('timestamp', 0),
                end_timestamp=end_low.get('timestamp', 0) if end_low else right_shoulder.get('timestamp', 0),
                neckline_price=neckline_price,
                neckline_slope=neckline_slope,
                breakout_level=neckline_at_current,
                breakout_direction="down",
                target_price=target_price,
                pattern_height=pattern_height,
                validity_score=validity_score,
            )
            
            self.patterns.append(pattern)
            used_swings.add(ls_idx)
            used_swings.add(h_idx)
            used_swings.add(rs_idx)
    
    def _detect_inverse_head_shoulders(
        self,
        swing_highs: List[dict],
        swing_lows: List[dict],
        candles: List[dict],
        current_index: int,
        current_price: float,
        timeframe: str = '1h',
        htf_candles: List[dict] = None,
    ):
        """Detect Inverse Head and Shoulders pattern (bullish reversal)."""
        if len(swing_lows) < 3:
            return
        
        used_swings = set()
        
        for i in range(len(swing_lows) - 2):
            left_shoulder = swing_lows[i]
            head = swing_lows[i + 1]
            right_shoulder = swing_lows[i + 2]
            
            ls_idx = left_shoulder.get('index', 0)
            h_idx = head.get('index', 0)
            rs_idx = right_shoulder.get('index', 0)
            
            if ls_idx in used_swings or h_idx in used_swings or rs_idx in used_swings:
                continue
            
            ls_price = left_shoulder.get('price', 0)
            h_price = head.get('price', 0)
            rs_price = right_shoulder.get('price', 0)
            
            pattern_bars = rs_idx - ls_idx
            if pattern_bars < self.min_pattern_bars or pattern_bars > self.max_pattern_bars * 1.5:
                continue
            
            if h_price >= ls_price or h_price >= rs_price:
                continue
            
            if not self._prices_similar(ls_price, rs_price):
                continue
            
            # Find start_high
            start_high = None
            for sw in reversed(swing_highs):
                sw_idx = sw.get('index', 0)
                if sw_idx < ls_idx:
                    start_high = sw
                    break
            
            # Find peak1 and peak2
            peak1 = None
            peak1_price = 0
            for sw in swing_highs:
                sw_idx = sw.get('index', 0)
                if ls_idx < sw_idx < h_idx:
                    if sw.get('price', 0) > peak1_price:
                        peak1_price = sw.get('price')
                        peak1 = sw
            
            peak2 = None
            peak2_price = 0
            for sw in swing_highs:
                sw_idx = sw.get('index', 0)
                if h_idx < sw_idx < rs_idx:
                    if sw.get('price', 0) > peak2_price:
                        peak2_price = sw.get('price')
                        peak2 = sw
            
            if peak1 is None or peak2 is None:
                continue
            
            # Find end_high
            end_high = None
            for sw in swing_highs:
                sw_idx = sw.get('index', 0)
                if sw_idx > rs_idx:
                    end_high = sw
                    break
            
            peak1_idx = peak1.get('index', 0)
            peak2_idx = peak2.get('index', 0)
            
            # Structural validation - check for invalidation conditions
            is_valid, invalidation_reason = self._is_hs_structurally_valid(
                ls_price=ls_price,
                h_price=h_price,
                rs_price=rs_price,
                trough1_price=peak1_price,  # For inverse, these are peak prices
                trough2_price=peak2_price,
                ls_idx=ls_idx,
                h_idx=h_idx,
                rs_idx=rs_idx,
                swing_highs=swing_lows,  # Pass swing_lows to check for downtrend resumption
                is_bearish=False,
            )
            if not is_valid:
                continue  # Skip invalidated patterns
            
            neckline_price = (peak1_price + peak2_price) / 2
            neckline_slope = (peak2_price - peak1_price) / (peak2_idx - peak1_idx) if peak2_idx != peak1_idx else 0
            
            # Check if neckline is broken (for temporal validation)
            neckline_at_current = neckline_price + neckline_slope * (current_index - peak1_idx)
            neckline_broken = current_price > neckline_at_current
            
            # Temporal validation - check for time-based invalidation
            is_temporal_valid, temporal_reason = self._is_hs_temporally_valid(
                ls_idx=ls_idx,
                h_idx=h_idx,
                rs_idx=rs_idx,
                current_index=current_index,
                timeframe=timeframe,
                neckline_broken=neckline_broken,
            )
            if not is_temporal_valid:
                continue  # Skip patterns that are too old or stalled
            
            # Context validation - check trend and pattern size
            is_context_valid, context_reason = self._is_hs_context_valid(
                ls_price=ls_price,
                h_price=h_price,
                rs_price=rs_price,
                ls_idx=ls_idx,
                candles=candles,
                is_bearish=False,
            )
            if not is_context_valid:
                continue  # Skip patterns in wrong context
            
            pattern_height = neckline_price - h_price
            target_price = neckline_price + pattern_height
            
            validity_score = self._calculate_hs_validity_score(
                ls_price=ls_price,
                h_price=h_price,
                rs_price=rs_price,
                trough1_price=peak1_price,
                trough2_price=peak2_price,
                ls_idx=ls_idx,
                h_idx=h_idx,
                rs_idx=rs_idx,
                is_bearish=False,
            )
            
            if validity_score < self.min_validity_score:
                continue
            
            # Volume validation (optional - adjusts score)
            vol_status, vol_issues, vol_signal = self._validate_volume_pattern(
                ls_idx=ls_idx,
                h_idx=h_idx,
                rs_idx=rs_idx,
                candles=candles,
                current_index=current_index,
                neckline_broken=neckline_broken,
                breakdown_failed=False,
                is_bearish=False,
            )
            
            # Adjust validity score based on volume
            if vol_status == "QUESTIONABLE":
                validity_score *= 0.7  # Reduce score by 30%
            elif vol_status == "INVALIDATED":
                continue  # Skip pattern - high volume reversal
            
            # HTF context validation (if HTF data available)
            if htf_candles:
                htf_status, htf_reason = self._check_htf_context(
                    htf_candles=htf_candles,
                    is_bearish=False,
                )
                if htf_status == "QUESTIONABLE":
                    validity_score *= 0.8  # Reduce score by 20%
            
            is_recent = (current_index - rs_idx) < 20
            
            # Validate neckline break quality
            break_status, is_valid_break, break_reason = self._validate_neckline_break(
                neckline_price=neckline_price,
                neckline_at_current=neckline_at_current,
                pattern_height=pattern_height,
                rs_idx=rs_idx,
                current_index=current_index,
                current_price=current_price,
                candles=candles,
                is_bearish=False,
            )
            
            if not is_valid_break:
                continue  # Pattern failed (false breakout)
            
            if break_status == "TRIGGERED":
                status = PatternStatus.TRIGGERED
                
                # Check post-breakdown validity for triggered patterns
                post_status, post_signal = self._check_post_breakdown_validity(
                    h_price=h_price,
                    neckline_at_current=neckline_at_current,
                    target_price=target_price,
                    pattern_height=pattern_height,
                    current_price=current_price,
                    candles=candles,
                    rs_idx=rs_idx,
                    current_index=current_index,
                    is_bearish=False,
                )
                if post_status == "FAILED":
                    status = PatternStatus.FAILED
                    continue  # Skip failed patterns
                    
            elif break_status == "FAILED":
                status = PatternStatus.FAILED
                continue  # Skip failed patterns
            elif is_recent:
                status = PatternStatus.FORMING if (current_index - rs_idx) < 5 else PatternStatus.COMPLETE
            else:
                status = PatternStatus.COMPLETE
            
            if status == PatternStatus.FORMING and not is_recent:
                continue
            
            points = []
            if start_high:
                points.append(PatternPoint(
                    start_high.get('index', 0),
                    start_high.get('timestamp', 0),
                    start_high.get('price', 0),
                    "peak"
                ))
            
            points.append(PatternPoint(ls_idx, left_shoulder.get('timestamp', 0), ls_price, "trough"))
            points.append(PatternPoint(peak1_idx, peak1.get('timestamp', 0), peak1_price, "peak"))
            points.append(PatternPoint(h_idx, head.get('timestamp', 0), h_price, "trough"))
            points.append(PatternPoint(peak2_idx, peak2.get('timestamp', 0), peak2_price, "peak"))
            points.append(PatternPoint(rs_idx, right_shoulder.get('timestamp', 0), rs_price, "trough"))
            
            if end_high:
                points.append(PatternPoint(
                    end_high.get('index', 0),
                    end_high.get('timestamp', 0),
                    end_high.get('price', 0),
                    "peak"
                ))
            
            pattern = ChartPattern(
                id=f"inverse_head_shoulders_{left_shoulder.get('timestamp', ls_idx)}",
                pattern_type=PatternType.INVERSE_HEAD_SHOULDERS,
                status=status,
                signal="bullish",
                points=points,
                start_index=start_high.get('index', ls_idx) if start_high else ls_idx,
                end_index=end_high.get('index', rs_idx) if end_high else rs_idx,
                start_timestamp=start_high.get('timestamp', 0) if start_high else left_shoulder.get('timestamp', 0),
                end_timestamp=end_high.get('timestamp', 0) if end_high else right_shoulder.get('timestamp', 0),
                neckline_price=neckline_price,
                neckline_slope=neckline_slope,
                breakout_level=neckline_at_current,
                breakout_direction="up",
                target_price=target_price,
                pattern_height=pattern_height,
                validity_score=validity_score,
            )
            
            self.patterns.append(pattern)
            used_swings.add(ls_idx)
            used_swings.add(h_idx)
            used_swings.add(rs_idx)
