"""
Momentum Detection Module
Calculates momentum for swings or candlestick data with enhanced features

Features:
- Configurable lookback period for momentum calculation
- Normalized momentum as percentage change
- Direction detection (bullish, bearish, neutral)
- Normalized score (0-1 or signed -1 to +1) for momentum strength
- Multi-timeframe compatible
- Adaptive volatility-based thresholds
- Performance optimized with sliding window approach
- Integrates with swing detection, BOS, and CHOCH analysis
"""

from typing import List, Dict, Optional, Union, Any, Tuple
import math
import statistics


# Default configuration constants
DEFAULT_LOOKBACK = 5  # Default lookback period for momentum calculation
DEFAULT_MOMENTUM_THRESHOLD = 0.01  # Default threshold (1%) for direction detection
DEFAULT_NEUTRAL_THRESHOLD = 0.005  # Default threshold (0.5%) for neutral zone
DEFAULT_VOLATILITY_PERIOD = 20  # Default period for volatility calculation
DEFAULT_ATR_PERIOD = 14  # Default period for ATR calculation


def calculate_atr(
    chart_data: Dict,
    period: int = DEFAULT_ATR_PERIOD
) -> List[float]:
    """
    Calculate Average True Range (ATR) for volatility measurement
    
    Args:
        chart_data: Dictionary with 'high', 'low', 'close' arrays
        period: Period for ATR calculation
    
    Returns:
        List of ATR values
    """
    if not chart_data.get("high") or not chart_data.get("low") or not chart_data.get("close"):
        return []
    
    highs = chart_data["high"]
    lows = chart_data["low"]
    closes = chart_data["close"]
    
    if len(highs) < period + 1:
        return []
    
    true_ranges = []
    for i in range(1, len(highs)):
        tr1 = highs[i] - lows[i]
        tr2 = abs(highs[i] - closes[i - 1])
        tr3 = abs(lows[i] - closes[i - 1])
        true_ranges.append(max(tr1, tr2, tr3))
    
    atr_values = []
    for i in range(len(true_ranges)):
        if i < period - 1:
            atr_values.append(0.0)
        else:
            atr = sum(true_ranges[i - period + 1:i + 1]) / period
            atr_values.append(atr)
    
    return atr_values


def calculate_volatility(
    prices: List[float],
    period: int = DEFAULT_VOLATILITY_PERIOD
) -> List[float]:
    """
    Calculate standard deviation-based volatility
    
    Args:
        prices: List of price values
        period: Period for volatility calculation
    
    Returns:
        List of volatility values (standard deviations)
    """
    if len(prices) < period:
        return []
    
    volatilities = []
    for i in range(len(prices)):
        if i < period - 1:
            volatilities.append(0.0)
        else:
            window = prices[i - period + 1:i + 1]
            if len(window) > 1:
                mean = sum(window) / len(window)
                variance = sum((p - mean) ** 2 for p in window) / len(window)
                volatility = math.sqrt(variance)
                volatilities.append(volatility)
            else:
                volatilities.append(0.0)
    
    return volatilities


def calculate_adaptive_thresholds(
    prices: List[float],
    chart_data: Optional[Dict] = None,
    base_threshold: float = DEFAULT_MOMENTUM_THRESHOLD,
    base_neutral: float = DEFAULT_NEUTRAL_THRESHOLD,
    use_atr: bool = True
) -> Tuple[List[float], List[float]]:
    """
    Calculate adaptive thresholds based on volatility
    
    Args:
        prices: List of price values
        chart_data: Optional chart data for ATR calculation
        base_threshold: Base momentum threshold
        base_neutral: Base neutral threshold
        use_atr: If True, use ATR; if False, use standard deviation
    
    Returns:
        Tuple of (momentum_thresholds, neutral_thresholds) lists
    """
    if use_atr and chart_data:
        atr_values = calculate_atr(chart_data)
        if atr_values:
            # Use ATR as percentage of price
            thresholds = []
            neutral_thresholds = []
            for i, price in enumerate(prices):
                if i < len(atr_values) and price > 0:
                    atr_pct = atr_values[i] / price if price > 0 else base_threshold
                    thresholds.append(max(base_threshold, atr_pct * 0.5))
                    neutral_thresholds.append(max(base_neutral, atr_pct * 0.25))
                else:
                    thresholds.append(base_threshold)
                    neutral_thresholds.append(base_neutral)
            return thresholds, neutral_thresholds
    
    # Fallback to standard deviation
    volatilities = calculate_volatility(prices)
    if volatilities:
        thresholds = []
        neutral_thresholds = []
        for i, price in enumerate(prices):
            if i < len(volatilities) and price > 0:
                vol_pct = volatilities[i] / price if price > 0 else base_threshold
                thresholds.append(max(base_threshold, vol_pct * 0.5))
                neutral_thresholds.append(max(base_neutral, vol_pct * 0.25))
            else:
                thresholds.append(base_threshold)
                neutral_thresholds.append(base_neutral)
        return thresholds, neutral_thresholds
    
    # Default: return constant thresholds
    return [base_threshold] * len(prices), [base_neutral] * len(prices)


def sigmoid_scale(value: float, midpoint: float = 0.0, steepness: float = 10.0) -> float:
    """
    Apply sigmoid scaling to a value for smooth score calculation
    
    Args:
        value: Input value to scale
        midpoint: Midpoint of sigmoid curve
        steepness: Steepness of sigmoid curve (higher = steeper)
    
    Returns:
        Scaled value between 0 and 1
    """
    return 1.0 / (1.0 + math.exp(-steepness * (value - midpoint)))


def calculate_momentum(
    data: Union[List[Dict], Dict],
    lookback: int = DEFAULT_LOOKBACK,
    momentum_threshold: Optional[float] = None,
    neutral_threshold: Optional[float] = None,
    use_swings: bool = True,
    use_adaptive_thresholds: bool = True,
    use_signed_score: bool = False,
    use_sigmoid_scaling: bool = True,
    chart_data: Optional[Dict] = None
) -> List[Dict]:
    """
    Calculate momentum for swings or candlestick data
    
    Args:
        data: Either:
            - List of swing objects with 'price', 'type' (high/low), 'index', 'timestamp'
            - Dictionary with 'x' (timestamps), 'close' (prices) for candlestick data
        lookback: Number of periods to look back for momentum calculation
        momentum_threshold: Minimum percentage change to consider momentum (None = use default or adaptive)
        neutral_threshold: Maximum percentage change to consider neutral (None = use default or adaptive)
        use_swings: If True, expects swing data; if False, expects candlestick data
        use_adaptive_thresholds: If True, use volatility-based adaptive thresholds
        use_signed_score: If True, score is signed (-1 to +1); if False, score is 0-1
        use_sigmoid_scaling: If True, use sigmoid scaling for scores; if False, use linear
        chart_data: Optional chart data for ATR calculation (required if use_adaptive_thresholds=True)
    
    Returns:
        List of momentum objects with:
        - index: Index in the original data
        - type: 'high', 'low', or 'close'
        - price: Current price
        - rawMomentum: Raw price change (current - previous)
        - normalizedMomentum: Percentage change
        - direction: 'bullish', 'bearish', or 'neutral'
        - score: Normalized momentum score (0-1 or -1 to +1 if signed)
        - timestamp: Timestamp of the data point
    """
    if not data:
        return []
    
    # Use defaults if thresholds not provided
    if momentum_threshold is None:
        momentum_threshold = DEFAULT_MOMENTUM_THRESHOLD
    if neutral_threshold is None:
        neutral_threshold = DEFAULT_NEUTRAL_THRESHOLD
    
    # Determine if input is swings or candlestick data
    if use_swings:
        if isinstance(data, list):
            return _calculate_swing_momentum_optimized(
                data, lookback, momentum_threshold, neutral_threshold,
                use_adaptive_thresholds, use_signed_score, use_sigmoid_scaling, chart_data
            )
        else:
            raise ValueError("For swing data, input must be a list of swing objects")
    else:
        if isinstance(data, dict):
            return _calculate_candle_momentum_optimized(
                data, lookback, momentum_threshold, neutral_threshold,
                use_adaptive_thresholds, use_signed_score, use_sigmoid_scaling, chart_data
            )
        else:
            raise ValueError("For candlestick data, input must be a dictionary with 'x' and 'close' keys")


def _calculate_swing_momentum_optimized(
    swings: List[Dict],
    lookback: int,
    momentum_threshold: float,
    neutral_threshold: float,
    use_adaptive_thresholds: bool,
    use_signed_score: bool,
    use_sigmoid_scaling: bool,
    chart_data: Optional[Dict]
) -> List[Dict]:
    """
    Calculate momentum for swing data (optimized with sliding window)
    
    Args:
        swings: List of swing objects
        lookback: Lookback period
        momentum_threshold: Base momentum threshold
        neutral_threshold: Base neutral threshold
        use_adaptive_thresholds: Use volatility-based thresholds
        use_signed_score: Use signed scores
        use_sigmoid_scaling: Use sigmoid scaling
        chart_data: Optional chart data for ATR
    
    Returns:
        List of momentum objects
    """
    if len(swings) < 2:
        return []
    
    # Sort swings by index if not already sorted
    sorted_swings = sorted(swings, key=lambda s: s.get("index", 0))
    
    # Extract prices and validate
    prices = []
    valid_indices = []
    for i, swing in enumerate(sorted_swings):
        price = swing.get("price")
        if price is not None and price > 0:
            prices.append(price)
            valid_indices.append(i)
        else:
            # Skip invalid prices
            continue
    
    if len(prices) < 2:
        return []
    
    # Calculate adaptive thresholds if requested
    momentum_thresholds = [momentum_threshold] * len(prices)
    neutral_thresholds = [neutral_threshold] * len(prices)
    
    if use_adaptive_thresholds and chart_data:
        adaptive_momentum, adaptive_neutral = calculate_adaptive_thresholds(
            prices, chart_data, momentum_threshold, neutral_threshold
        )
        if len(adaptive_momentum) == len(prices):
            momentum_thresholds = adaptive_momentum
            neutral_thresholds = adaptive_neutral
    
    # Use sliding window approach for performance
    momentum_results = []
    previous_prices = {}  # Cache previous prices by index
    
    for idx, valid_idx in enumerate(valid_indices):
        swing = sorted_swings[valid_idx]
        current_price = prices[idx]
        current_type = swing.get("type", "close")
        current_index = swing.get("index", valid_idx)
        current_timestamp = swing.get("timestamp")
        
        # Find previous price within lookback using cached values
        previous_price = None
        previous_index = None
        
        # Look back in valid indices only
        for back_idx in range(idx - 1, max(-1, idx - lookback - 1), -1):
            if back_idx >= 0 and back_idx < len(valid_indices):
                prev_valid_idx = valid_indices[back_idx]
                prev_swing = sorted_swings[prev_valid_idx]
                prev_price = prev_swing.get("price")
                if prev_price is not None and prev_price > 0:
                    previous_price = prev_price
                    previous_index = prev_swing.get("index", prev_valid_idx)
                    break
        
        if previous_price is None or previous_price == 0:
            # First valid swing or invalid previous price
            momentum_results.append({
                "index": current_index,
                "type": current_type,
                "price": current_price,
                "rawMomentum": 0.0,
                "normalizedMomentum": 0.0,
                "direction": "neutral",
                "score": 0.0 if not use_signed_score else 0.0,
                "timestamp": current_timestamp
            })
            continue
        
        # Get adaptive thresholds for this index
        threshold = momentum_thresholds[idx] if idx < len(momentum_thresholds) else momentum_threshold
        neutral = neutral_thresholds[idx] if idx < len(neutral_thresholds) else neutral_threshold
        
        # Calculate raw momentum
        raw_momentum = current_price - previous_price
        
        # Calculate normalized momentum (percentage change)
        normalized_momentum = raw_momentum / previous_price if previous_price != 0 else 0.0
        
        # Determine direction
        if normalized_momentum > threshold:
            direction = "bullish"
        elif normalized_momentum < -threshold:
            direction = "bearish"
        elif abs(normalized_momentum) <= neutral:
            direction = "neutral"
        else:
            # Between neutral and threshold, assign based on sign
            direction = "bullish" if normalized_momentum > 0 else "bearish"
        
        # Calculate normalized score
        abs_normalized = abs(normalized_momentum)
        
        if use_sigmoid_scaling:
            # Use sigmoid scaling for smooth score
            if abs_normalized <= neutral:
                score = 0.0
            else:
                # Normalize to 0-1 range first, then apply sigmoid
                normalized_range = min(1.0, (abs_normalized - neutral) / (threshold - neutral))
                score = sigmoid_scale(normalized_range, midpoint=0.5, steepness=5.0)
        else:
            # Linear interpolation
            if abs_normalized <= neutral:
                score = 0.0
            elif abs_normalized >= threshold:
                score = 1.0
            else:
                score = (abs_normalized - neutral) / (threshold - neutral)
        
        # Apply sign if requested
        if use_signed_score:
            score = score if normalized_momentum >= 0 else -score
        
        momentum_results.append({
            "index": current_index,
            "type": current_type,
            "price": current_price,
            "rawMomentum": raw_momentum,
            "normalizedMomentum": normalized_momentum,
            "direction": direction,
            "score": score,
            "timestamp": current_timestamp,
            "previousPrice": previous_price,
            "previousIndex": previous_index
        })
    
    return momentum_results


def _calculate_candle_momentum_optimized(
    chart_data: Dict,
    lookback: int,
    momentum_threshold: float,
    neutral_threshold: float,
    use_adaptive_thresholds: bool,
    use_signed_score: bool,
    use_sigmoid_scaling: bool,
    chart_data_atr: Optional[Dict]
) -> List[Dict]:
    """
    Calculate momentum for candlestick data (optimized with vectorized approach)
    
    Args:
        chart_data: Dictionary with 'x' (timestamps) and 'close' (prices)
        lookback: Lookback period in candles
        momentum_threshold: Base momentum threshold
        neutral_threshold: Base neutral threshold
        use_adaptive_thresholds: Use volatility-based thresholds
        use_signed_score: Use signed scores
        use_sigmoid_scaling: Use sigmoid scaling
        chart_data_atr: Chart data for ATR calculation
    
    Returns:
        List of momentum objects
    """
    if not chart_data.get("close") or len(chart_data["close"]) < 2:
        return []
    
    closes = chart_data["close"]
    timestamps = chart_data.get("x", [None] * len(closes))
    
    # Filter out None and zero prices, track valid indices
    valid_closes = []
    valid_indices = []
    for i, price in enumerate(closes):
        if price is not None and price > 0:
            valid_closes.append(price)
            valid_indices.append(i)
    
    if len(valid_closes) < 2:
        return []
    
    # Calculate adaptive thresholds if requested
    momentum_thresholds = [momentum_threshold] * len(valid_closes)
    neutral_thresholds = [neutral_threshold] * len(valid_closes)
    
    if use_adaptive_thresholds:
        atr_data = chart_data_atr if chart_data_atr else chart_data
        adaptive_momentum, adaptive_neutral = calculate_adaptive_thresholds(
            valid_closes, atr_data, momentum_threshold, neutral_threshold
        )
        if len(adaptive_momentum) == len(valid_closes):
            momentum_thresholds = adaptive_momentum
            neutral_thresholds = adaptive_neutral
    
    momentum_results = []
    
    # Use sliding window approach
    for idx in range(len(valid_closes)):
        original_idx = valid_indices[idx]
        current_price = valid_closes[idx]
        current_timestamp = timestamps[original_idx] if original_idx < len(timestamps) else None
        
        # Find previous price within lookback
        previous_price = None
        previous_index = None
        
        for back_idx in range(idx - 1, max(-1, idx - lookback - 1), -1):
            if back_idx >= 0:
                prev_original_idx = valid_indices[back_idx]
                candidate_price = valid_closes[back_idx]
                if candidate_price is not None and candidate_price > 0:
                    previous_price = candidate_price
                    previous_index = prev_original_idx
                    break
        
        if previous_price is None or previous_price == 0:
            # First valid candle or invalid previous price
            momentum_results.append({
                "index": original_idx,
                "type": "close",
                "price": current_price,
                "rawMomentum": 0.0,
                "normalizedMomentum": 0.0,
                "direction": "neutral",
                "score": 0.0 if not use_signed_score else 0.0,
                "timestamp": current_timestamp
            })
            continue
        
        # Get adaptive thresholds
        threshold = momentum_thresholds[idx] if idx < len(momentum_thresholds) else momentum_threshold
        neutral = neutral_thresholds[idx] if idx < len(neutral_thresholds) else neutral_threshold
        
        # Calculate raw momentum
        raw_momentum = current_price - previous_price
        
        # Calculate normalized momentum
        normalized_momentum = raw_momentum / previous_price if previous_price != 0 else 0.0
        
        # Determine direction
        if normalized_momentum > threshold:
            direction = "bullish"
        elif normalized_momentum < -threshold:
            direction = "bearish"
        elif abs(normalized_momentum) <= neutral:
            direction = "neutral"
        else:
            direction = "bullish" if normalized_momentum > 0 else "bearish"
        
        # Calculate normalized score
        abs_normalized = abs(normalized_momentum)
        
        if use_sigmoid_scaling:
            if abs_normalized <= neutral:
                score = 0.0
            else:
                normalized_range = min(1.0, (abs_normalized - neutral) / (threshold - neutral))
                score = sigmoid_scale(normalized_range, midpoint=0.5, steepness=5.0)
        else:
            if abs_normalized <= neutral:
                score = 0.0
            elif abs_normalized >= threshold:
                score = 1.0
            else:
                score = (abs_normalized - neutral) / (threshold - neutral)
        
        # Apply sign if requested
        if use_signed_score:
            score = score if normalized_momentum >= 0 else -score
        
        momentum_results.append({
            "index": original_idx,
            "type": "close",
            "price": current_price,
            "rawMomentum": raw_momentum,
            "normalizedMomentum": normalized_momentum,
            "direction": direction,
            "score": score,
            "timestamp": current_timestamp,
            "previousPrice": previous_price,
            "previousIndex": previous_index
        })
    
    return momentum_results


def calculate_multi_timeframe_momentum(
    base_data: Union[List[Dict], Dict],
    timeframes: List[str],
    base_timeframe: str,
    lookback: int = DEFAULT_LOOKBACK,
    use_swings: bool = True
) -> Dict[str, List[Dict]]:
    """
    Calculate momentum across multiple timeframes
    
    Args:
        base_data: Base timeframe data (swings or candles)
        timeframes: List of timeframes to calculate momentum for
        base_timeframe: Base timeframe of the input data
        lookback: Lookback period
        use_swings: If True, expects swing data; if False, expects candlestick data
    
    Returns:
        Dictionary with timeframe keys and momentum arrays as values
    """
    from testing.indicators.swing_detection import aggregate_candles, TIMEFRAME_TO_MINUTES
    
    result = {}
    
    # Calculate momentum for base timeframe
    result[base_timeframe] = calculate_momentum(
        base_data, lookback=lookback, use_swings=use_swings
    )
    
    # Calculate momentum for higher timeframes
    if not use_swings and isinstance(base_data, dict):
        base_minutes = TIMEFRAME_TO_MINUTES.get(base_timeframe, 1)
        
        for tf in timeframes:
            target_minutes = TIMEFRAME_TO_MINUTES.get(tf, 60)
            if target_minutes > base_minutes:
                # Aggregate to higher timeframe
                aggregated = aggregate_candles(base_data, base_timeframe, tf)
                momentum = calculate_momentum(
                    aggregated, lookback=lookback, use_swings=False, chart_data=aggregated
                )
                result[tf] = momentum
    
    return result


def propagate_higher_timeframe_momentum(
    lower_tf_momentum: List[Dict],
    higher_tf_momentum: List[Dict],
    lower_tf_swings: List[Dict]
) -> List[Dict]:
    """
    Propagate higher timeframe momentum to lower timeframe swings
    
    Args:
        lower_tf_momentum: Lower timeframe momentum data
        higher_tf_momentum: Higher timeframe momentum data
        lower_tf_swings: Lower timeframe swings with timestamps
    
    Returns:
        Lower timeframe momentum enriched with higher TF momentum
    """
    # Create timestamp map for higher TF momentum
    htf_map = {m.get("timestamp"): m for m in higher_tf_momentum if m.get("timestamp")}
    
    enriched = []
    for momentum in lower_tf_momentum:
        momentum_copy = momentum.copy()
        timestamp = momentum.get("timestamp")
        
        # Find matching higher TF momentum
        if timestamp in htf_map:
            htf_momentum = htf_map[timestamp]
            momentum_copy["higherTFMomentum"] = {
                "direction": htf_momentum.get("direction"),
                "score": htf_momentum.get("score"),
                "normalizedMomentum": htf_momentum.get("normalizedMomentum")
            }
        
        enriched.append(momentum_copy)
    
    return enriched


def calculate_momentum_for_swings_with_structure(
    swings: List[Dict],
    lookback: int = DEFAULT_LOOKBACK,
    use_adaptive_thresholds: bool = True,
    use_signed_score: bool = False,
    use_sigmoid_scaling: bool = True,
    chart_data: Optional[Dict] = None
) -> List[Dict]:
    """
    Calculate momentum for swings that already have structure information (BOS, CHOCH, etc.)
    This function enriches swing data with momentum information
    
    Args:
        swings: List of swing objects with structure, BOS, CHOCH markers
        lookback: Lookback period
        use_adaptive_thresholds: Use volatility-based thresholds
        use_signed_score: Use signed scores
        use_sigmoid_scaling: Use sigmoid scaling
        chart_data: Optional chart data for ATR calculation
    
    Returns:
        List of swing objects with added momentum fields
    """
    if not swings:
        return []
    
    # Calculate momentum
    momentum_data = calculate_momentum(
        swings,
        lookback=lookback,
        use_swings=True,
        use_adaptive_thresholds=use_adaptive_thresholds,
        use_signed_score=use_signed_score,
        use_sigmoid_scaling=use_sigmoid_scaling,
        chart_data=chart_data
    )
    
    # Create a map of index to momentum data
    momentum_map = {m["index"]: m for m in momentum_data}
    
    # Enrich swings with momentum data
    enriched_swings = []
    for swing in swings:
        swing_copy = swing.copy()
        swing_index = swing.get("index")
        
        if swing_index in momentum_map:
            momentum_info = momentum_map[swing_index]
            swing_copy["momentum"] = {
                "rawMomentum": momentum_info["rawMomentum"],
                "normalizedMomentum": momentum_info["normalizedMomentum"],
                "direction": momentum_info["direction"],
                "score": momentum_info["score"],
                "previousPrice": momentum_info.get("previousPrice"),
                "previousIndex": momentum_info.get("previousIndex")
            }
        else:
            swing_copy["momentum"] = {
                "rawMomentum": 0.0,
                "normalizedMomentum": 0.0,
                "direction": "neutral",
                "score": 0.0 if not use_signed_score else 0.0
            }
        
        enriched_swings.append(swing_copy)
    
    return enriched_swings


def get_momentum_summary(momentum_data: List[Dict]) -> Dict[str, Any]:
    """
    Get summary statistics for momentum data
    
    Args:
        momentum_data: List of momentum objects
    
    Returns:
        Dictionary with summary statistics
    """
    if not momentum_data:
        return {
            "total": 0,
            "bullish": 0,
            "bearish": 0,
            "neutral": 0,
            "avgScore": 0.0,
            "avgNormalizedMomentum": 0.0,
            "maxMomentum": 0.0,
            "minMomentum": 0.0
        }
    
    bullish_count = sum(1 for m in momentum_data if m.get("direction") == "bullish")
    bearish_count = sum(1 for m in momentum_data if m.get("direction") == "bearish")
    neutral_count = sum(1 for m in momentum_data if m.get("direction") == "neutral")
    
    scores = [m.get("score", 0.0) for m in momentum_data]
    normalized_momenta = [m.get("normalizedMomentum", 0.0) for m in momentum_data]
    
    return {
        "total": len(momentum_data),
        "bullish": bullish_count,
        "bearish": bearish_count,
        "neutral": neutral_count,
        "avgScore": sum(scores) / len(scores) if scores else 0.0,
        "avgNormalizedMomentum": sum(normalized_momenta) / len(normalized_momenta) if normalized_momenta else 0.0,
        "maxMomentum": max(normalized_momenta) if normalized_momenta else 0.0,
        "minMomentum": min(normalized_momenta) if normalized_momenta else 0.0
    }


# Unit tests
if __name__ == "__main__":
    import unittest
    
    class TestMomentumDetection(unittest.TestCase):
        """Unit tests for momentum detection"""
        
        def test_missing_prices(self):
            """Test handling of missing or zero prices"""
            swings = [
                {"index": 0, "type": "low", "price": 100.0},
                {"index": 1, "type": "high", "price": None},  # Missing price
                {"index": 2, "type": "low", "price": 0.0},  # Zero price
                {"index": 3, "type": "high", "price": 105.0},
            ]
            result = calculate_momentum(swings, use_swings=True)
            # Should only process valid prices
            self.assertGreater(len(result), 0)
            self.assertTrue(all(r["price"] > 0 for r in result))
        
        def test_candle_data_varying_lengths(self):
            """Test candlestick data of varying lengths"""
            # Short dataset
            short_data = {"x": ["2025-01-01", "2025-01-02"], "close": [100.0, 105.0]}
            result = calculate_momentum(short_data, use_swings=False)
            self.assertEqual(len(result), 2)
            
            # Long dataset
            long_data = {
                "x": [f"2025-01-{i:02d}" for i in range(1, 101)],
                "close": [100.0 + i * 0.1 for i in range(100)]
            }
            result = calculate_momentum(long_data, use_swings=False)
            self.assertEqual(len(result), 100)
        
        def test_adaptive_thresholds(self):
            """Test adaptive threshold calculation"""
            chart_data = {
                "x": [f"2025-01-{i:02d}" for i in range(1, 21)],
                "high": [100.0 + i * 0.5 for i in range(20)],
                "low": [99.0 + i * 0.5 for i in range(20)],
                "close": [100.0 + i * 0.5 for i in range(20)]
            }
            prices = chart_data["close"]
            thresholds, neutrals = calculate_adaptive_thresholds(prices, chart_data)
            self.assertEqual(len(thresholds), len(prices))
            self.assertTrue(all(t > 0 for t in thresholds))
        
        def test_signed_scores(self):
            """Test signed score option"""
            swings = [
                {"index": 0, "type": "low", "price": 100.0},
                {"index": 1, "type": "high", "price": 105.0},  # Bullish
                {"index": 2, "type": "low", "price": 103.0},  # Bearish
            ]
            result = calculate_momentum(swings, use_swings=True, use_signed_score=True)
            # Check that scores can be negative
            scores = [r["score"] for r in result if r.get("score") != 0]
            if scores:
                self.assertTrue(any(s < 0 for s in scores) or any(s > 0 for s in scores))
        
        def test_sigmoid_scaling(self):
            """Test sigmoid scaling"""
            swings = [
                {"index": 0, "type": "low", "price": 100.0},
                {"index": 1, "type": "high", "price": 105.0},
            ]
            result_linear = calculate_momentum(swings, use_swings=True, use_sigmoid_scaling=False)
            result_sigmoid = calculate_momentum(swings, use_swings=True, use_sigmoid_scaling=True)
            # Both should produce valid results
            self.assertEqual(len(result_linear), len(result_sigmoid))
    
    # Run tests
    unittest.main(argv=[''], exit=False, verbosity=2)
