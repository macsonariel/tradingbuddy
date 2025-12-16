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
from testing.algos.swing_detection import detect_swing_structure
from testing.algos.volatility_detection import average_true_range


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
    1. Dominance (40%): How much higher/lower the swing is compared to surrounding candles
    2. Volume (20%): Higher volume at swing point = higher quality
    3. Price movement (20%): Stronger price movement before/after swing = higher quality
    4. Confirmation (20%): How well the swing is confirmed by subsequent price action
    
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
    
    # 1. Dominance Score (40% weight)
    # Higher dominance = higher quality
    # dominance_ratio is already calculated: (total_candles - count) / total_candles
    dominance_score = min(1.0, dominance_ratio * 1.2)  # Scale up slightly
    quality_components.append(("dominance", dominance_score, 0.4))
    
    # 2. Volume Score (20% weight)
    volume_score = 0.5  # Default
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
            volume_score = min(1.0, volume_ratio / 2.0)
    quality_components.append(("volume", volume_score, 0.2))
    
    # 3. Price Movement Score (20% weight)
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
    quality_components.append(("movement", movement_score, 0.2))
    
    # 4. Confirmation Score (20% weight)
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
    for swing in swings:
        swing_copy = swing.copy()
        swing_index = swing.get("index")
        
        if swing_index is None or swing_index < 0 or swing_index >= len(candles):
            # Invalid index, assign default quality and price range
            swing_copy["quality"] = 0.5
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

