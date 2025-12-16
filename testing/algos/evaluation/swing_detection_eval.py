"""
Swing Detection Evaluation Module
Evaluates swing quality by calculating quality scores for detected swings

This module takes swings from swing_detection and adds quality scores based on:
- Dominance: How much higher/lower the swing is compared to surrounding candles
- Volume: Higher volume at swing point = higher quality
- Price movement: Stronger price movement before/after swing = higher quality
- Confirmation: How well the swing is confirmed by subsequent price action
"""

from typing import Dict, List, Optional, Any
import math
from testing.algos.swing_detection import detect_swing_structure
from testing.algos.volatility_detection import average_true_range
from testing.algos.momentum_detection import calculate_momentum
from testing.algos.key_levels_detection import detect_key_levels, KeyLevelsConfig


def calculate_swing_structure_score(
    swing: Dict,
    all_swings: List[Dict],
    current_swing_index: int
) -> float:
    """
    Calculate structure score for a swing point based on BOS and CHOCH
    
    IMPORTANT: BOS/CHOCH labels are on the NEXT swing, but they are CAUSED by the CURRENT swing.
    So we check if the NEXT swing has BOS/CHOCH to determine if this swing caused it.
    
    Structure scores:
    - CHOCH (Change of Character): 100% (1.0) - Highest priority
    - BOS (Break of Structure): 75% (0.75)
    - Default: 50% (0.5) - No structure change
    
    Args:
        swing: Current swing dictionary
        all_swings: List of all swings (to check next swing)
        current_swing_index: Index of current swing in all_swings list
    
    Returns:
        Structure score from 0.0 to 1.0
        - 1.0: This swing caused CHOCH (next swing has choch=True)
        - 0.75: This swing caused BOS (next swing has bos=True)
        - 0.5: No structure change (default)
    """
    # Check if the NEXT swing has BOS/CHOCH (which means THIS swing caused it)
    if current_swing_index + 1 < len(all_swings):
        next_swing = all_swings[current_swing_index + 1]
        
        # Check for CHOCH first (has priority)
        if next_swing.get("choch") is True:
            return 1.0  # 100% for CHOCH
        
        # Check for BOS
        if next_swing.get("bos") is True:
            return 0.75  # 75% for BOS
    
    # Default: no structure change
    return 0.5  # 50% default


def calculate_swing_clarity(
    swing: Dict,
    swing_index: int,
    chart_data: Dict,
    clarity_candles: int = 5
) -> float:
    """
    Calculate clarity score for a swing point based on candle direction agreement
    
    Takes the next N candles after the swing point and checks if they agree with
    the swing direction:
    - Swing LOW (bullish) → count bullish candles (close > open)
    - Swing HIGH (bearish) → count bearish candles (close < open)
    
    Args:
        swing: Swing dictionary with type (high/low)
        swing_index: Index of the swing candle
        chart_data: Chart data with open and close arrays
        clarity_candles: Number of candles to analyze after swing (default: 5)
    
    Returns:
        Clarity score from 0.0 to 1.0
        - 1.0: All candles agree with swing direction
        - 0.8: 4 out of 5 candles agree
        - 0.6: 3 out of 5 candles agree
        - 0.4: 2 out of 5 candles agree
        - 0.2: 1 out of 5 candles agree
        - 0.0: No candles agree with swing direction
    """
    if swing_index < 0:
        return 0.5  # Default if invalid index
    
    opens = chart_data.get("open", [])
    closes = chart_data.get("close", [])
    
    if not opens or not closes or len(opens) != len(closes):
        return 0.5  # Default if data is invalid
    
    # Determine swing direction
    swing_type = swing.get("type", "")
    is_bullish_swing = (swing_type == "low")  # Swing low = bullish
    is_bearish_swing = (swing_type == "high")  # Swing high = bearish
    
    if not is_bullish_swing and not is_bearish_swing:
        return 0.5  # Unknown swing type
    
    # Get the next N candles after the swing
    start_idx = swing_index + 1  # Start from candle after swing
    end_idx = min(start_idx + clarity_candles, len(closes))
    
    if start_idx >= len(closes):
        return 0.5  # Not enough candles after swing
    
    # Count candles that agree with swing direction
    agreeing_count = 0
    total_count = 0
    
    for i in range(start_idx, end_idx):
        if i >= len(opens) or i >= len(closes):
            break
        
        candle_open = opens[i]
        candle_close = closes[i]
        
        if candle_open is None or candle_close is None:
            continue
        
        total_count += 1
        
        # Check if candle agrees with swing direction
        if is_bullish_swing:
            # For bullish swing (low), count bullish candles (close > open)
            if candle_close > candle_open:
                agreeing_count += 1
        elif is_bearish_swing:
            # For bearish swing (high), count bearish candles (close < open)
            if candle_close < candle_open:
                agreeing_count += 1
    
    if total_count == 0:
        return 0.5  # No valid candles to analyze
    
    # Calculate clarity score: percentage of candles that agree
    clarity_score = agreeing_count / total_count
    
    return clarity_score


def calculate_momentum_reaction_strength(
    swing_index: int,
    momentum_data: List[Dict],
    swing_type: str,
    pre_candles: int = 4,
    post_candles: int = 4
) -> float:
    """
    Calculate momentum reaction strength by comparing pre-swing and post-swing momentum
    
    Measures how strong the momentum reaction is after a swing point by comparing:
    - Average momentum score of 3-5 candles before the swing
    - Average momentum score of 3-5 candles after the swing
    
    Strong reaction = higher momentum after swing (indicates strong continuation/rejection)
    
    Args:
        swing_index: Index of the swing candle
        momentum_data: List of momentum objects from calculate_momentum
        pre_candles: Number of candles before swing to analyze (default: 4)
        post_candles: Number of candles after swing to analyze (default: 4)
    
    Returns:
        Reaction strength score from 0.0 to 1.0
        - 0.0-0.5: Weak reaction (momentum decreased or stayed same)
        - 0.5-0.7: Moderate reaction (momentum increased slightly)
        - 0.7-0.9: Strong reaction (momentum increased significantly)
        - 0.9-1.0: Very strong reaction (momentum increased dramatically)
    """
    if not momentum_data or len(momentum_data) == 0:
        return 0.5  # Default if no momentum data
    
    # Create index map for quick lookup
    momentum_by_index = {m.get("index"): m for m in momentum_data if m.get("index") is not None}
    
    if swing_index not in momentum_by_index:
        return 0.5  # Invalid index
    
    # Calculate pre-swing average momentum score (candles before the swing)
    pre_scores = []
    for i in range(max(0, swing_index - pre_candles), swing_index):
        if i in momentum_by_index:
            momentum = momentum_by_index[i]
            score = momentum.get("score", 0.0)
            # Use absolute value of score for comparison
            if isinstance(score, (int, float)):
                pre_scores.append(abs(score))
    
    # Calculate post-swing average momentum score (candles after the swing)
    # Only count momentum that aligns with swing direction
    post_scores = []
    max_index = max(momentum_by_index.keys()) if momentum_by_index else swing_index
    for i in range(swing_index + 1, min(max_index + 1, swing_index + 1 + post_candles)):
        if i in momentum_by_index:
            momentum = momentum_by_index[i]
            score = momentum.get("score", 0.0)
            
            # Get momentum direction - reconstruct signed score from available data
            momentum_direction = momentum.get("direction", "")
            signed_score = momentum.get("signedScore")  # Check for signed score field
            normalized_momentum = momentum.get("normalizedMomentum", 0.0)
            
            # Reconstruct signed score if not available
            if signed_score is None:
                if normalized_momentum != 0:
                    # Use normalized momentum as signed score
                    signed_score = normalized_momentum
                elif momentum_direction == "bullish":
                    signed_score = abs(score) if isinstance(score, (int, float)) else 0.0
                elif momentum_direction == "bearish":
                    signed_score = -abs(score) if isinstance(score, (int, float)) else 0.0
                else:
                    signed_score = 0.0
            
            # Check if momentum aligns with swing direction
            # Swing low (bullish) wants bullish momentum (positive signed_score)
            # Swing high (bearish) wants bearish momentum (negative signed_score)
            if swing_type == "low" and signed_score > 0:
                # Bullish swing with bullish momentum - reward
                post_scores.append(signed_score)
            elif swing_type == "high" and signed_score < 0:
                # Bearish swing with bearish momentum - reward
                post_scores.append(abs(signed_score))
            else:
                # Opposing momentum - no reward
                post_scores.append(0.0)
    
    if not pre_scores or not post_scores:
        return 0.5  # Not enough data
    
    pre_avg = sum(pre_scores) / len(pre_scores)
    post_avg = sum(post_scores) / len(post_scores)
    
    if pre_avg <= 0:
        # If pre-momentum is zero, any post-momentum is good
        return min(1.0, post_avg * 2.0) if post_avg > 0 else 0.5
    
    # Calculate momentum ratio (post / pre)
    momentum_ratio = post_avg / pre_avg
    
    # Universal reaction strength formula (same as volume)
    # Uses sigmoid-like function to normalize the ratio to 0-1 range
    k = 3.0  # Steepness parameter (higher = more sensitive)
    base_ratio = momentum_ratio - 1.0  # Center at 0 (no change)
    
    # Sigmoid function: 1 / (1 + e^(-k * x))
    reaction_strength = 1.0 / (1.0 + math.exp(-k * base_ratio))
    
    # Clamp to 0.0-1.0
    return max(0.0, min(1.0, reaction_strength))


def calculate_expanding_momentum_volume(
    swing_index: int,
    momentum_data: List[Dict],
    chart_data: Dict,
    swing_type: str,
    start_candle: int = 5,
    end_candle: int = 10
) -> Dict[str, float]:
    """
    Calculate expanding momentum and volume from candles 5-10 after the swing point
    
    This measures the "expansion" phase - momentum and volume that occurs further out
    from the swing point, indicating sustained reaction rather than immediate reaction.
    
    Direction-aware:
    - Swing LOW (bullish): Only counts bullish momentum and bullish candle volume
    - Swing HIGH (bearish): Only counts bearish momentum and bearish candle volume
    
    Args:
        swing_index: Index of the swing candle
        momentum_data: List of momentum objects from calculate_momentum
        chart_data: Chart data with volume, open, close arrays
        swing_type: Swing type ("high" or "low") for direction alignment
        start_candle: First candle after swing to analyze (default: 5)
        end_candle: Last candle after swing to analyze (default: 10)
    
    Returns:
        Dictionary with:
        - "momentum": float (0.0-1.0) - Expanding momentum score
        - "volume": float (0.0-1.0) - Expanding volume score
    """
    if not momentum_data or len(momentum_data) == 0:
        return {"momentum": 0.5, "volume": 0.5}  # Default if no data
    
    volumes = chart_data.get("volume", [])
    opens = chart_data.get("open", [])
    closes = chart_data.get("close", [])
    
    if swing_index < 0:
        return {"momentum": 0.5, "volume": 0.5}
    
    # Create index map for quick lookup
    momentum_by_index = {m.get("index"): m for m in momentum_data if m.get("index") is not None}
    
    # Calculate expanding momentum (candles 5-10 after swing)
    expanding_momentum_scores = []
    for i in range(swing_index + start_candle, min(swing_index + end_candle + 1, len(closes) if closes else swing_index + end_candle + 1)):
        if i in momentum_by_index:
            momentum = momentum_by_index[i]
            score = momentum.get("score", 0.0)
            
            # Get momentum direction
            momentum_direction = momentum.get("direction", "")
            signed_score = momentum.get("signedScore")
            normalized_momentum = momentum.get("normalizedMomentum", 0.0)
            
            # Reconstruct signed score if not available
            if signed_score is None:
                if normalized_momentum != 0:
                    signed_score = normalized_momentum
                elif momentum_direction == "bullish":
                    signed_score = abs(score) if isinstance(score, (int, float)) else 0.0
                elif momentum_direction == "bearish":
                    signed_score = -abs(score) if isinstance(score, (int, float)) else 0.0
                else:
                    signed_score = 0.0
            
            # Only count momentum that aligns with swing direction
            if swing_type == "low" and signed_score > 0:
                expanding_momentum_scores.append(signed_score)
            elif swing_type == "high" and signed_score < 0:
                expanding_momentum_scores.append(abs(signed_score))
            # Opposing momentum - don't count
    
    # Calculate expanding volume (candles 5-10 after swing, direction-aware)
    expanding_volumes = []
    for i in range(swing_index + start_candle, min(swing_index + end_candle + 1, len(volumes) if volumes else swing_index + end_candle + 1)):
        if i >= len(volumes) or volumes[i] <= 0:
            continue
        
        # Check candle direction
        if i < len(opens) and i < len(closes):
            candle_open = opens[i]
            candle_close = closes[i]
            
            if candle_open is None or candle_close is None:
                continue
            
            is_bullish_candle = candle_close > candle_open
            is_bearish_candle = candle_close < candle_open
            
            # Only count volume from candles that align with swing direction
            if swing_type == "low" and is_bullish_candle:
                expanding_volumes.append(volumes[i])
            elif swing_type == "high" and is_bearish_candle:
                expanding_volumes.append(volumes[i])
            # Opposing candles - don't count volume
    
    # Calculate scores
    momentum_score = 0.5  # Default
    if expanding_momentum_scores:
        avg_momentum = sum(expanding_momentum_scores) / len(expanding_momentum_scores)
        # Normalize to 0-1 range (assuming momentum scores are typically 0-1)
        momentum_score = min(1.0, max(0.0, avg_momentum))
    
    volume_score = 0.5  # Default
    if expanding_volumes:
        # Compare to average volume before swing (for context)
        pre_start = max(0, swing_index - 4)
        pre_end = swing_index
        pre_volumes = [v for v in volumes[pre_start:pre_end] if v > 0]
        
        if pre_volumes:
            pre_avg = sum(pre_volumes) / len(pre_volumes)
            expanding_avg = sum(expanding_volumes) / len(expanding_volumes)
            
            if pre_avg > 0:
                volume_ratio = expanding_avg / pre_avg
                # Use sigmoid to normalize
                k = 3.0
                base_ratio = volume_ratio - 1.0
                volume_score = 1.0 / (1.0 + math.exp(-k * base_ratio))
                volume_score = max(0.0, min(1.0, volume_score))
        else:
            # No pre-volume to compare, use absolute expanding volume
            expanding_avg = sum(expanding_volumes) / len(expanding_volumes)
            # Normalize based on typical volume range (rough estimate)
            volume_score = min(1.0, expanding_avg / 10000.0) if expanding_avg > 0 else 0.5
    
    return {
        "momentum": momentum_score,
        "volume": volume_score
    }


def calculate_volume_reaction_strength(
    swing_index: int,
    chart_data: Dict,
    swing_type: str,
    pre_candles: int = 4,
    post_candles: int = 4
) -> float:
    """
    Calculate volume reaction strength by comparing pre-swing and post-swing volume
    
    Measures how strong the reaction is after a swing point by comparing:
    - Average volume of 3-5 candles before the swing
    - Average volume of 3-5 candles after the swing (direction-aware)
    
    IMPORTANT: Volume is direction-aware. Only counts volume from candles that align
    with swing direction:
    - Swing LOW (bullish): Only counts volume from bullish candles (close > open)
    - Swing HIGH (bearish): Only counts volume from bearish candles (close < open)
    
    This filters out rejection/absorption scenarios where high volume occurs with
    opposing price direction.
    
    Args:
        swing_index: Index of the swing candle
        chart_data: Chart data with volume, open, close arrays
        swing_type: Swing type ("high" or "low") for direction alignment
        pre_candles: Number of candles before swing to analyze (default: 4)
        post_candles: Number of candles after swing to analyze (default: 4)
    
    Returns:
        Reaction strength score from 0.0 to 1.0
        - 0.0-0.5: Weak reaction (volume decreased or stayed same)
        - 0.5-0.7: Moderate reaction (volume increased slightly)
        - 0.7-0.9: Strong reaction (volume increased significantly)
        - 0.9-1.0: Very strong reaction (volume increased dramatically)
    """
    volumes = chart_data.get("volume", [])
    if not volumes or len(volumes) == 0:
        return 0.5  # Default if no volume data
    
    if swing_index < 0 or swing_index >= len(volumes):
        return 0.5  # Invalid index
    
    # Calculate pre-swing average volume (candles before the swing)
    pre_start = max(0, swing_index - pre_candles)
    pre_end = swing_index  # Up to but not including swing candle
    pre_volumes = [v for v in volumes[pre_start:pre_end] if v > 0]
    
    # Calculate post-swing average volume (candles after the swing)
    # Only count volume from candles that align with swing direction
    post_start = swing_index + 1  # After swing candle
    post_end = min(len(volumes), swing_index + 1 + post_candles)
    
    opens = chart_data.get("open", [])
    closes = chart_data.get("close", [])
    
    post_volumes = []
    for i in range(post_start, post_end):
        if i >= len(volumes) or volumes[i] <= 0:
            continue
        
        # Check candle direction
        if i < len(opens) and i < len(closes):
            candle_open = opens[i]
            candle_close = closes[i]
            
            if candle_open is None or candle_close is None:
                continue
            
            is_bullish_candle = candle_close > candle_open
            is_bearish_candle = candle_close < candle_open
            
            # Only count volume from candles that align with swing direction
            # Swing low (bullish) wants bullish candles (close > open)
            # Swing high (bearish) wants bearish candles (close < open)
            if swing_type == "low" and is_bullish_candle:
                # Bullish swing with bullish candle - count volume
                post_volumes.append(volumes[i])
            elif swing_type == "high" and is_bearish_candle:
                # Bearish swing with bearish candle - count volume
                post_volumes.append(volumes[i])
            # Opposing candles - don't count volume (could be rejection/absorption)
    
    if not pre_volumes or not post_volumes:
        return 0.5  # Not enough data
    
    pre_avg = sum(pre_volumes) / len(pre_volumes)
    post_avg = sum(post_volumes) / len(post_volumes)
    
    if pre_avg <= 0:
        return 0.5  # Invalid pre-volume
    
    # Calculate volume ratio (post / pre)
    volume_ratio = post_avg / pre_avg
    
    # Universal reaction strength formula
    # Uses sigmoid-like function to normalize the ratio to 0-1 range
    # Formula: strength = 1 / (1 + e^(-k * (ratio - 1)))
    # Where k controls steepness and we center at ratio=1 (no change)
    
    # Adjust parameters for better scaling:
    # - ratio < 1.0 (volume decreased) → score < 0.5
    # - ratio = 1.0 (volume same) → score = 0.5
    # - ratio > 1.0 (volume increased) → score > 0.5
    
    k = 3.0  # Steepness parameter (higher = more sensitive)
    base_ratio = volume_ratio - 1.0  # Center at 0 (no change)
    
    # Sigmoid function: 1 / (1 + e^(-k * x))
    # We want: ratio=1 → score=0.5, ratio=2 → score≈0.88, ratio=0.5 → score≈0.12
    reaction_strength = 1.0 / (1.0 + math.exp(-k * base_ratio))
    
    # Clamp to 0.0-1.0
    return max(0.0, min(1.0, reaction_strength))


def calculate_swing_quality(
    swing: Dict,
    candles: List[Dict],
    swing_index: int,
    lookback: int,
    dominance_ratio: float,
    chart_data: Dict,
    is_micro: bool = False
) -> float:
    """
    Calculate quality score (0.0-1.0) for a swing point
    
    Quality factors:
    1. Dominance (35%): How much higher/lower the swing is compared to surrounding candles
    2. Volume Reaction (25%): How strong the volume reaction is after the swing
    3. Volume at Swing (15%): Higher volume at swing point = higher quality
    4. Price movement (15%): Stronger price movement before/after swing = higher quality
    5. Confirmation (10%): How well the swing is confirmed by subsequent price action
    
    Args:
        swing: Swing dictionary with type, price, index
        candles: Array of candle objects
        swing_index: Index of the swing candle
        lookback: Lookback period used for detection
        dominance_ratio: Ratio of candles that are lower (for highs) or higher (for lows)
        chart_data: Chart data with volume array
        is_micro: Whether this is a micro swing
    
    Returns:
        Quality score from 0.0 to 1.0
    """
    if swing_index < 0 or swing_index >= len(candles):
        return 0.5  # Default quality
    
    quality_components = []
    
    # 1. Dominance Score (35% weight)
    # Higher dominance = higher quality
    # dominance_ratio is already calculated: (total_candles - count) / total_candles
    dominance_score = min(1.0, dominance_ratio * 1.2)  # Scale up slightly
    quality_components.append(("dominance", dominance_score, 0.35))
    
    # 2. Volume Reaction Strength (25% weight) - NEW
    # Measures how strong the volume reaction is after the swing
    volume_reaction_score = calculate_volume_reaction_strength(
        swing_index,
        chart_data,
        swing.get("type", ""),  # Pass swing type (high/low) for direction alignment
        pre_candles=4,
        post_candles=4
    )
    quality_components.append(("volume_reaction", volume_reaction_score, 0.25))
    
    # 3. Volume at Swing Point (15% weight)
    volume_at_swing_score = 0.5  # Default
    volumes = chart_data.get("volume", [])
    if volumes and swing_index < len(volumes) and len(volumes) > 0:
        swing_volume = volumes[swing_index] if volumes[swing_index] > 0 else 0
        
        # Calculate average volume in surrounding area
        volume_window = max(5, lookback * 2)
        start_idx = max(0, swing_index - volume_window)
        end_idx = min(len(volumes), swing_index + volume_window + 1)
        surrounding_volumes = [v for v in volumes[start_idx:end_idx] if v > 0]
        
        if surrounding_volumes and swing_volume > 0:
            avg_volume = sum(surrounding_volumes) / len(surrounding_volumes)
            volume_ratio = swing_volume / avg_volume if avg_volume > 0 else 1.0
            # Higher volume = higher quality (capped at 2x average = 1.0 score)
            volume_at_swing_score = min(1.0, volume_ratio / 2.0)
    quality_components.append(("volume_at_swing", volume_at_swing_score, 0.15))
    
    # 4. Price Movement Score (15% weight)
    # Measure the strength of price movement before and after the swing
    movement_score = 0.5  # Default
    if swing_index > 0 and swing_index < len(candles) - 1:
        candle = candles[swing_index]
        prev_candle = candles[swing_index - 1] if swing_index > 0 else None
        next_candle = candles[swing_index + 1] if swing_index < len(candles) - 1 else None
        
        if swing["type"] == "high" and prev_candle and next_candle:
            # For swing highs: measure how much price dropped after the high
            price_drop = candle["high"] - next_candle["close"]
            price_range = candle["high"] - candle["low"]
            if price_range > 0:
                drop_ratio = price_drop / price_range
                movement_score = min(1.0, drop_ratio * 2.0)  # Strong drop = high quality
        elif swing["type"] == "low" and prev_candle and next_candle:
            # For swing lows: measure how much price rose after the low
            price_rise = next_candle["close"] - candle["low"]
            price_range = candle["high"] - candle["low"]
            if price_range > 0:
                rise_ratio = price_rise / price_range
                movement_score = min(1.0, rise_ratio * 2.0)  # Strong rise = high quality
    quality_components.append(("movement", movement_score, 0.15))
    
    # 5. Confirmation Score (10% weight)
    # How well the swing is confirmed by subsequent price action
    confirmation_score = 0.5  # Default
    confirmation_window = max(3, lookback // 2)
    
    if swing_index + confirmation_window < len(candles):
        if swing["type"] == "high":
            # For swing highs: check if price stays below the high
            swing_high = swing["price"]
            subsequent_closes = [candles[j]["close"] for j in range(swing_index + 1, min(swing_index + confirmation_window + 1, len(candles)))]
            if subsequent_closes:
                # Count how many closes are below the swing high
                below_count = sum(1 for close in subsequent_closes if close < swing_high)
                confirmation_score = below_count / len(subsequent_closes)
        elif swing["type"] == "low":
            # For swing lows: check if price stays above the low
            swing_low = swing["price"]
            subsequent_closes = [candles[j]["close"] for j in range(swing_index + 1, min(swing_index + confirmation_window + 1, len(candles)))]
            if subsequent_closes:
                # Count how many closes are above the swing low
                above_count = sum(1 for close in subsequent_closes if close > swing_low)
                confirmation_score = above_count / len(subsequent_closes)
    quality_components.append(("confirmation", confirmation_score, 0.2))
    
    # Calculate weighted average
    total_score = sum(score * weight for _, score, weight in quality_components)
    total_weight = sum(weight for _, _, weight in quality_components)
    
    final_quality = total_score / total_weight if total_weight > 0 else 0.5
    
    # Adjust for micro swings (slightly lower baseline since they're more sensitive)
    if is_micro:
        final_quality = final_quality * 0.9  # Slight penalty for micro swings
    
    # Clamp to 0.0-1.0
    return max(0.0, min(1.0, final_quality))


def calculate_key_level_price_range(
    key_level_price: float,
    atr_value: float,
    range_multiplier: float = 0.25
) -> Dict[str, float]:
    """
    Calculate price range around a key level using ATR (same logic as swing ranges)
    
    Args:
        key_level_price: The key level price
        atr_value: Average True Range value
        range_multiplier: Multiplier for ATR (default: 0.25)
    
    Returns:
        Dictionary with "min" and "max" price range values
    """
    range_offset = atr_value * range_multiplier
    return {
        "min": key_level_price - range_offset,
        "max": key_level_price + range_offset
    }


def calculate_key_level_proximity_score(
    swing_price: float,
    swing_index: int,
    key_levels_data: Dict,
    atr_value: float,
    range_multiplier: float = 0.25
) -> float:
    """
    Calculate proximity score for a swing point based on distance to nearest key level
    
    Uses the same ATR-based range logic as swing price ranges.
    Closer to a key level = higher score (0.0 to 1.0)
    
    IMPORTANT: Excludes the swing point's own key level from consideration.
    If the swing point itself is a key level, it won't be counted.
    
    Args:
        swing_price: The swing price point
        swing_index: Index of the swing candle
        key_levels_data: Dictionary from detect_key_levels with keyLevels structure
        atr_value: Average True Range value for range calculation
        range_multiplier: Multiplier for ATR (default: 0.25)
    
    Returns:
        Proximity score from 0.0 to 1.0
        - 1.0: Swing is exactly at a key level (other than itself)
        - 0.8-0.99: Swing is within the key level range
        - 0.5-0.79: Swing is close to a key level (within 2x range)
        - 0.0-0.49: Swing is far from any key level
    """
    if not key_levels_data or "keyLevels" not in key_levels_data:
        return 0.0  # No key levels available
    
    key_levels = key_levels_data["keyLevels"]
    
    # Collect all key levels from all categories
    all_levels = []
    for category in ["immediateResistance", "immediateSupport", "structuralHigh", "structuralLow"]:
        if category in key_levels:
            all_levels.extend(key_levels[category])
    
    if not all_levels:
        return 0.0  # No key levels found
    
    # Filter to only include key levels that occurred BEFORE the swing point (left side only)
    # We want to check if the swing point is reacting to previously established key levels
    filtered_levels = []
    
    for level in all_levels:
        level_index = level.get("index")
        level_price = level.get("price")
        
        if level_price is None:
            continue
        
        # Only consider key levels that occurred BEFORE the swing point
        # This means the key level's index must be less than the swing's index
        if level_index is not None and level_index < swing_index:
            filtered_levels.append(level)
    
    if not filtered_levels:
        return 0.0  # No key levels found before the swing point
    
    # Calculate range around key level (same as swing range)
    range_offset = atr_value * range_multiplier
    
    # Find the closest key level (excluding the swing's own level)
    # Also calculate weighted distance that gives 25% bonus to macro swings and role-reversed levels
    min_distance = float('inf')
    min_weighted_distance = float('inf')
    closest_level = None
    
    for level in filtered_levels:
        level_price = level.get("price")
        if level_price is None:
            continue
        
        distance = abs(swing_price - level_price)
        
        # Check if this is a macro swing (structural level) or role-reversed level
        level_type = level.get("levelType", "")
        source = level.get("source", "")
        
        # Macro swings are structural levels
        is_macro_swing = level_type in ["structural_high", "structural_low"]
        
        # Role reversal: check if level type doesn't match expected based on source
        # If source is "swing" and levelType is resistance but it was originally a low, that's a role reversal
        # Or if source is "swing" and levelType is support but it was originally a high, that's a role reversal
        is_role_reversed = False
        if source == "swing":
            # A swing low that's now resistance, or a swing high that's now support = role reversal
            if level_type == "resistance" or level_type == "structural_high":
                # Could be a former low that became resistance
                is_role_reversed = True
            elif level_type == "support" or level_type == "structural_low":
                # Could be a former high that became support
                is_role_reversed = True
        
        # Apply 25% bonus: reduce distance by 25% for macro swings or role-reversed levels
        # This makes them "closer" in the weighted calculation
        if is_macro_swing or is_role_reversed:
            weighted_distance = distance * 0.75  # 25% reduction = 25% bonus
        else:
            weighted_distance = distance
        
        # Use weighted distance to find closest, but store actual distance for calculations
        if weighted_distance < min_weighted_distance:
            min_weighted_distance = weighted_distance
            min_distance = distance
            closest_level = level
    
    if closest_level is None:
        return 0.0
    
    closest_price = closest_level.get("price")
    if closest_price is None:
        return 0.0
    
    # Calculate distance from swing to key level
    distance = abs(swing_price - closest_price)
    
    # Calculate range around key level
    level_range = calculate_key_level_price_range(closest_price, atr_value, range_multiplier)
    range_size = level_range["max"] - level_range["min"]
    
    if range_size <= 0:
        return 0.0
    
    # Check if this is a macro swing or role-reversed level (for 25% bonus)
    level_type = closest_level.get("levelType", "")
    source = closest_level.get("source", "")
    
    # Macro swings are structural levels (structural_high or structural_low)
    # These are already included in key levels from get_structural_levels()
    is_macro_swing = level_type in ["structural_high", "structural_low"]
    
    # Role reversal detection:
    # The key_levels_detection module marks role-reversed levels in the source field
    # as "source (reversed)" - check if source contains "(reversed)"
    is_role_reversed = False
    if source and "(reversed)" in str(source):
        is_role_reversed = True
    
    # Calculate base score
    base_score = 0.0
    
    # Check if swing is within the key level range
    if level_range["min"] <= swing_price <= level_range["max"]:
        # Within range - score based on how close to center
        center = closest_price
        distance_from_center = abs(swing_price - center)
        max_distance_from_center = range_size / 2.0
        
        if max_distance_from_center > 0:
            # Closer to center = higher score
            # At center: score = 1.0, at edge: score = 0.8
            score = 1.0 - (distance_from_center / max_distance_from_center) * 0.2
            base_score = max(0.8, min(1.0, score))
        else:
            base_score = 1.0  # Exactly at key level
    else:
        # Outside range - score based on distance
        # Within 2x range: score 0.5-0.79
        # Beyond 2x range: score 0.0-0.49
        distance_beyond_range = distance - (range_size / 2.0)
        max_relevant_distance = range_size * 2.0  # 2x the range
        
        if distance_beyond_range <= max_relevant_distance:
            # Within 2x range - score decreases linearly
            score = 0.79 - (distance_beyond_range / max_relevant_distance) * 0.29
            base_score = max(0.5, min(0.79, score))
        else:
            # Beyond 2x range - score decreases more rapidly
            excess_distance = distance_beyond_range - max_relevant_distance
            # Use exponential decay for very far distances
            score = 0.49 * math.exp(-excess_distance / (range_size * 2.0))
            base_score = max(0.0, min(0.49, score))
    
    # Apply 25% bonus to macro swings and role-reversed levels
    if is_macro_swing or is_role_reversed:
        # Increase score by 25% (but cap at 1.0)
        final_score = min(1.0, base_score * 1.25)
        return final_score
    else:
        return base_score


def calculate_swing_price_range(
    swing_price: float,
    atr_value: float,
    range_multiplier: float = 0.25
) -> Dict[str, float]:
    """
    Calculate price range around a swing point using ATR
    
    Args:
        swing_price: The swing price point
        atr_value: Average True Range value
        range_multiplier: Multiplier for ATR (default: 0.25)
    
    Returns:
        Dictionary with "min" and "max" price range values
    """
    range_offset = atr_value * range_multiplier
    return {
        "min": swing_price - range_offset,
        "max": swing_price + range_offset
    }


def evaluate_swings_with_quality(
    chart_data: Dict,
    timeframe: str,
    is_higher_tf: bool = False,
    sensitivity_factor: float = 1.0,
    detect_micro: bool = True,
    atr_window: int = 14,
    range_multiplier: float = 0.25
) -> List[Dict]:
    """
    Detect swings and add quality scores and price ranges to each swing
    
    This function:
    1. Calls detect_swing_structure() from swing_detection to get swings
    2. Calculates quality scores for each swing based on dominance, volume, movement, and confirmation
    3. Calculates ATR and creates price ranges around each swing point
    4. Adds the quality score and price range to each swing dictionary
    
    Args:
        chart_data: Chart data with x, open, high, low, close, volume arrays
        timeframe: Current timeframe (e.g., '1h', '4h', '1d')
        is_higher_tf: Whether this is a higher timeframe (deprecated, auto-detected now)
        sensitivity_factor: Optional sensitivity multiplier (default: 1.0)
        detect_micro: If True, detect micro swings from current TF (default: True)
        atr_window: Window size for ATR calculation (default: 14)
        range_multiplier: Multiplier for ATR to create price range (default: 0.25)
    
    Returns:
        Array of swing objects with quality scores and price ranges added
        Each swing includes all original fields plus:
        - "quality": float (0.0-1.0) - Quality score
        - "priceRange": dict with "min" and "max" - Price range around swing point
    """
    # Get swings from swing_detection
    swings = detect_swing_structure(
        chart_data=chart_data,
        timeframe=timeframe,
        is_higher_tf=is_higher_tf,
        sensitivity_factor=sensitivity_factor,
        detect_micro=detect_micro
    )
    
    if not swings:
        return swings
    
    # Calculate ATR for the chart data
    atr_values = average_true_range(chart_data, atr_window)
    
    # Calculate key levels (for proximity scoring)
    key_levels_data = detect_key_levels(
        chart_data=chart_data,
        config=KeyLevelsConfig(
            timeframe=timeframe,
            lookback_period=50,
            min_touches=1  # Include all levels for proximity scoring
        )
    )
    
    # Calculate momentum for all candles (for momentum reaction strength)
    momentum_data = calculate_momentum(
        data=chart_data,
        lookback=5,
        use_swings=False,  # Use candlestick data, not swings
        use_adaptive_thresholds=True,
        use_signed_score=False,  # Use 0-1 score range
        use_sigmoid_scaling=True,
        chart_data=chart_data
    )
    
    # Build candle objects for quality calculation
    candles = []
    for i in range(len(chart_data.get("x", []))):
        candles.append({
            "index": i,
            "timestamp": chart_data["x"][i],
            "open": chart_data["open"][i],
            "high": chart_data["high"][i],
            "low": chart_data["low"][i],
            "close": chart_data["close"][i]
        })
    
    # Calculate quality for each swing
    # We need to reconstruct the lookback used for detection
    from testing.algos.swing_detection import get_adjusted_swing_lookback
    
    swings_with_quality = []
    for swing_idx, swing in enumerate(swings):
        swing_copy = swing.copy()
        swing_index = swing.get("index")
        
        if swing_index is None or swing_index < 0 or swing_index >= len(candles):
            # Invalid index, assign default quality, volume reaction, momentum reaction, key level proximity, and price range
            swing_copy["quality"] = 0.5
            swing_copy["volumeReaction"] = 0.5  # Default volume reaction
            swing_copy["momentumReaction"] = 0.5  # Default momentum reaction
            swing_copy["keyLevelProximity"] = 0.0  # Default key level proximity (no proximity)
            swing_copy["clarity"] = 0.5  # Default clarity score
            swing_copy["structure"] = 0.5  # Default structure score (no BOS/CHOCH)
            swing_copy["expandingMomentum"] = 0.5  # Default expanding momentum
            swing_copy["expandingVolume"] = 0.5  # Default expanding volume
            swing_price = swing.get("price")
            if swing_price is not None:
                # Use default small range (0.1% of price) if index is invalid
                default_range = swing_price * 0.001
                swing_copy["priceRange"] = {
                    "min": swing_price - default_range,
                    "max": swing_price + default_range
                }
            else:
                swing_copy["priceRange"] = {
                    "min": 0.0,
                    "max": 0.0
                }
            swings_with_quality.append(swing_copy)
            continue
        
        # Determine if this is a micro swing
        is_micro = swing.get("swingType") == "micro"
        
        # Get the lookback period that was used for detection
        if is_micro:
            base_lookback = get_adjusted_swing_lookback(timeframe, sensitivity_factor)
            lookback = max(1, int(base_lookback * 0.4))
        else:
            lookback = get_adjusted_swing_lookback(timeframe, sensitivity_factor)
        
        # Calculate dominance ratio
        # Count how many surrounding candles have lower highs (for swing highs) or higher lows (for swing lows)
        total_candles = (lookback * 2) + 1
        count = 0
        
        if swing["type"] == "high":
            swing_high = swing["price"]
            for j in range(swing_index - lookback, swing_index + lookback + 1):
                if j != swing_index and 0 <= j < len(candles):
                    if candles[j]["high"] >= swing_high:
                        count += 1
        elif swing["type"] == "low":
            swing_low = swing["price"]
            for j in range(swing_index - lookback, swing_index + lookback + 1):
                if j != swing_index and 0 <= j < len(candles):
                    if candles[j]["low"] <= swing_low:
                        count += 1
        
        dominance_ratio = (total_candles - 1 - count) / (total_candles - 1) if (total_candles - 1) > 0 else 0.7
        
        # Calculate volume reaction strength separately to store it
        volume_reaction_strength = calculate_volume_reaction_strength(
            swing_index,
            chart_data,
            swing.get("type", ""),  # Pass swing type (high/low) for direction alignment
            pre_candles=4,
            post_candles=4
        )
        swing_copy["volumeReaction"] = volume_reaction_strength
        
        # Calculate momentum reaction strength separately to store it
        momentum_reaction_strength = calculate_momentum_reaction_strength(
            swing_index,
            momentum_data,
            swing.get("type", ""),  # Pass swing type (high/low) for direction alignment
            pre_candles=4,
            post_candles=4
        )
        swing_copy["momentumReaction"] = momentum_reaction_strength
        
        # Calculate key level proximity score
        atr_value = atr_values[swing_index] if swing_index < len(atr_values) else (atr_values[-1] if atr_values else 0.0)
        if atr_value is None or atr_value <= 0:
            atr_value = swing.get("price", 1000) * 0.01  # Fallback: 1% of price
        
        key_level_proximity = calculate_key_level_proximity_score(
            swing.get("price"),
            swing_index,
            key_levels_data,
            atr_value,
            range_multiplier=range_multiplier
        )
        swing_copy["keyLevelProximity"] = key_level_proximity
        
        # Calculate clarity score
        clarity_score = calculate_swing_clarity(
            swing_copy,
            swing_index,
            chart_data,
            clarity_candles=5
        )
        swing_copy["clarity"] = clarity_score
        
        # Calculate structure score (BOS/CHOCH)
        # Note: BOS/CHOCH labels are on the NEXT swing, but CAUSED by the CURRENT swing
        # So we check if the next swing has BOS/CHOCH to determine if this swing caused it
        structure_score = calculate_swing_structure_score(swing_copy, swings, swing_idx)
        swing_copy["structure"] = structure_score
        
        # Calculate expanding momentum and volume (candles 5-10 after swing)
        expanding_scores = calculate_expanding_momentum_volume(
            swing_index,
            momentum_data,
            chart_data,
            swing.get("type", ""),
            start_candle=5,
            end_candle=10
        )
        swing_copy["expandingMomentum"] = expanding_scores["momentum"]
        swing_copy["expandingVolume"] = expanding_scores["volume"]
        
        # Calculate quality score
        quality = calculate_swing_quality(
            swing_copy,
            candles,
            swing_index,
            lookback,
            dominance_ratio,
            chart_data,
            is_micro
        )
        
        swing_copy["quality"] = quality
        
        # Calculate price range using ATR
        swing_price = swing.get("price")
        if swing_price is not None and swing_index < len(atr_values):
            atr_value = atr_values[swing_index]
            if atr_value is not None and atr_value > 0:
                price_range = calculate_swing_price_range(
                    swing_price,
                    atr_value,
                    range_multiplier
                )
                swing_copy["priceRange"] = price_range
            else:
                # If ATR is not available, use a default small range (0.1% of price)
                default_range = swing_price * 0.001
                swing_copy["priceRange"] = {
                    "min": swing_price - default_range,
                    "max": swing_price + default_range
                }
        else:
            # Fallback if price is missing
            swing_copy["priceRange"] = {
                "min": swing.get("price", 0.0),
                "max": swing.get("price", 0.0)
            }
        
        swings_with_quality.append(swing_copy)
    
    return swings_with_quality

