"""
Swing Detection and Market Structure Analysis
Complete rewrite with robust error handling and fixed logic

Features:
- Robust None/type checking throughout
- Fixed swing invalidation logic (ATR-based, not overly aggressive)
- Proper BOS/CHOCH attribution
- Adaptive lookback periods by timeframe
- Multi-timeframe support with candle aggregation
- Alternating swing validation
- Market structure classification (HH, HL, LH, LL)

Version: 2.0 (Complete Rewrite)
Author: Rewritten with comprehensive fixes
"""

from typing import Dict, List, Optional, Any, Tuple, Union
import math
import logging

logger = logging.getLogger(__name__)

# ============================================================================
# CONSTANTS
# ============================================================================

TIMEFRAME_TO_MINUTES = {
    "1m": 1,
    "5m": 5,
    "15m": 15,
    "30m": 30,
    "1h": 60,
    "2h": 120,
    "4h": 240,
    "6h": 360,
    "12h": 720,
    "1d": 1440,
    "1w": 10080,
    "1M": 43200
}

TIMEFRAME_HIERARCHY = ["1m", "5m", "15m", "30m", "1h", "2h", "4h", "6h", "12h", "1d", "1w", "1M"]

# Improved lookback periods (from analysis)
BASE_LOOKBACK_MAP = {
    "1m": 5,    # 5 minutes minimum (was 2 - too sensitive)
    "5m": 6,    # 30 minutes (was 3)
    "15m": 8,   # 2 hours (was 4)
    "30m": 9,   # 4.5 hours
    "1h": 10,   # 10 hours (was 5)
    "2h": 11,   # 22 hours
    "4h": 12,   # 2 days (was 7)
    "6h": 13,   # 3+ days
    "12h": 14,  # 7 days
    "1d": 15,   # 2+ weeks (was 10)
    "1w": 18,   # 4+ months (was 14)
    "1M": 20    # 20 months (was 20)
}

# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================

def validate_chart_data(chart_data: Dict[str, Any], min_candles: int = 5) -> bool:
    """
    Validate chart data has required fields and sufficient data
    
    Args:
        chart_data: Chart data dictionary
        min_candles: Minimum number of candles required
    
    Returns:
        True if valid, False otherwise
    """
    if not chart_data or not isinstance(chart_data, dict):
        return False
    
    required_fields = ["x", "open", "high", "low", "close"]
    
    for field in required_fields:
        if field not in chart_data:
            return False
        
        if not isinstance(chart_data[field], list):
            return False
        
        if len(chart_data[field]) < min_candles:
            return False
    
    # Verify all arrays same length
    lengths = [len(chart_data[field]) for field in required_fields]
    if len(set(lengths)) > 1:
        logger.warning(f"Chart data arrays have mismatched lengths: {lengths}")
        return False
    
    return True


def validate_swing(swing: Dict[str, Any]) -> bool:
    """
    Validate that a swing has all required fields with correct types
    
    Args:
        swing: Swing dictionary to validate
    
    Returns:
        True if swing is valid, False otherwise
    """
    if not swing or not isinstance(swing, dict):
        return False
    
    # Check required fields exist and are not None
    if "type" not in swing or swing["type"] not in ["high", "low"]:
        return False
    
    if "index" not in swing or swing["index"] is None:
        return False
    
    if not isinstance(swing["index"], int) or swing["index"] < 0:
        return False
    
    if "price" not in swing or swing["price"] is None:
        return False
    
    if not isinstance(swing["price"], (int, float)) or swing["price"] <= 0:
        return False
    
    # Timestamp is optional but should be valid if present
    if "timestamp" in swing and swing["timestamp"] is None:
        # Timestamp field exists but is None - might be okay
        pass
    
    return True


def safe_get_atr(chart_data: Dict[str, Any], index: int, window: int = 14) -> float:
    """
    Safely calculate ATR with fallback
    
    Args:
        chart_data: Chart data
        index: Current index
        window: ATR window
    
    Returns:
        ATR value or fallback based on price
    """
    try:
        from backend.chart.scanners.volatility_scanner import average_true_range

        atr_values = average_true_range(chart_data, window)

        if atr_values and len(atr_values) > 0:
            if 0 <= index < len(atr_values):
                atr = atr_values[index]
                if atr and atr > 0:
                    return atr

            # Use last valid ATR
            for i in range(len(atr_values) - 1, -1, -1):
                if atr_values[i] and atr_values[i] > 0:
                    return atr_values[i]
    except Exception as e:
        logger.warning(f"ATR calculation failed: {e}")
    
    # Fallback: 1% of current price
    if "close" in chart_data and index < len(chart_data["close"]):
        return chart_data["close"][index] * 0.01
    
    return 1.0  # Last resort


def get_next_higher_timeframe(current_tf: str) -> Optional[str]:
    """
    Get the next higher timeframe for macro swing detection
    
    Args:
        current_tf: Current timeframe (e.g., '1h', '4h', '1d')
    
    Returns:
        Next higher timeframe or None if already at highest
    """
    try:
        current_index = TIMEFRAME_HIERARCHY.index(current_tf)
        if current_index < len(TIMEFRAME_HIERARCHY) - 1:
            return TIMEFRAME_HIERARCHY[current_index + 1]
    except ValueError:
        # Timeframe not in hierarchy, try to infer from minutes
        current_minutes = TIMEFRAME_TO_MINUTES.get(current_tf, 0)
        for tf in TIMEFRAME_HIERARCHY:
            if TIMEFRAME_TO_MINUTES.get(tf, 0) > current_minutes:
                return tf
    
    return None


# ============================================================================
# LOOKBACK CALCULATION
# ============================================================================

def get_swing_lookback(timeframe: str) -> int:
    """
    Get base lookback period based on timeframe
    
    Args:
        timeframe: Timeframe string (1m, 5m, 1h, etc.)
    
    Returns:
        Base lookback period
    """
    return BASE_LOOKBACK_MAP.get(timeframe, 10)


def get_adjusted_swing_lookback(
    timeframe: str,
    sensitivity_factor: float = 1.0,
    volatility_regime: str = "normal"
) -> int:
    """
    Get dynamic lookback with sensitivity and volatility adjustment
    
    Args:
        timeframe: Timeframe string
        sensitivity_factor: Multiplier (0.5 = more sensitive, 1.5 = less sensitive)
        volatility_regime: 'compression', 'normal', 'expansion'
    
    Returns:
        Adjusted lookback period
    """
    base_lookback = get_swing_lookback(timeframe)
    
    # Apply sensitivity factor (inverse relationship)
    # Lower factor = more sensitive = smaller lookback
    adjusted = base_lookback / sensitivity_factor
    
    # Apply volatility adjustment
    volatility_multipliers = {
        "compression": 0.8,  # Use smaller lookback in low volatility
        "normal": 1.0,
        "expansion": 1.2     # Use larger lookback in high volatility
    }
    
    vol_mult = volatility_multipliers.get(volatility_regime, 1.0)
    adjusted *= vol_mult
    
    # Ensure minimum lookback of 2
    return max(2, int(adjusted))


# ============================================================================
# CANDLE AGGREGATION
# ============================================================================

def aggregate_candles(
    chart_data: Dict[str, Any],
    source_timeframe: str,
    target_timeframe: str,
    return_index_map: bool = False
) -> Union[Dict[str, Any], Tuple[Dict[str, Any], Dict[int, List[int]]]]:
    """
    Aggregate candles from lower timeframe to higher timeframe
    
    Args:
        chart_data: Source chart data
        source_timeframe: Source timeframe (e.g., '1h')
        target_timeframe: Target timeframe (e.g., '4h')
        return_index_map: If True, return mapping of aggregated index to original indices
    
    Returns:
        Aggregated chart data, optionally with index mapping
    """
    if not validate_chart_data(chart_data):
        if return_index_map:
            return {}, {}
        return {}
    
    source_minutes = TIMEFRAME_TO_MINUTES.get(source_timeframe, 60)
    target_minutes = TIMEFRAME_TO_MINUTES.get(target_timeframe, 240)
    
    # If target timeframe is not higher, return original data
    if source_minutes >= target_minutes:
        if return_index_map:
            index_map = {i: [i] for i in range(len(chart_data["x"]))}
            return chart_data, index_map
        return chart_data
    
    aggregation_factor = target_minutes / source_minutes
    
    aggregated = {
        "x": [],
        "open": [],
        "high": [],
        "low": [],
        "close": [],
        "volume": []
    }
    
    index_map = {}  # Maps aggregated index to original indices
    
    i = 0
    agg_idx = 0
    
    while i < len(chart_data["x"]):
        group_end = min(int(i + aggregation_factor), len(chart_data["x"]))
        
        # Collect data for this aggregated candle
        original_indices = list(range(i, group_end))
        
        if not original_indices:
            i += 1
            continue
        
        # Aggregate OHLCV
        aggregated["x"].append(chart_data["x"][i])  # First timestamp
        aggregated["open"].append(chart_data["open"][i])  # First open
        aggregated["high"].append(max(chart_data["high"][j] for j in original_indices))
        aggregated["low"].append(min(chart_data["low"][j] for j in original_indices))
        aggregated["close"].append(chart_data["close"][group_end - 1])  # Last close
        
        # Sum volumes
        volumes = chart_data.get("volume", [0] * len(chart_data["x"]))
        aggregated["volume"].append(sum(volumes[j] for j in original_indices))
        
        # Store mapping
        index_map[agg_idx] = original_indices
        agg_idx += 1
        
        i = group_end
    
    if return_index_map:
        return aggregated, index_map
    return aggregated


def refine_swing_indices(
    swings: List[Dict[str, Any]],
    chart_data: Dict[str, Any],
    index_map: Dict[int, List[int]]
) -> List[Dict[str, Any]]:
    """
    Refine swing indices by snapping them to the actual high/low within the aggregated range
    
    Args:
        swings: List of swings detected on aggregated data
        chart_data: Original (lower timeframe) chart data
        index_map: Mapping from aggregated index to original indices
        
    Returns:
        List of swings with refined indices and prices
    """
    for swing in swings:
        agg_index = swing.get("index")
        if agg_index is not None and agg_index in index_map:
            original_indices = index_map[agg_index]
            if not original_indices:
                continue
                
            swing_type = swing.get("type")
            start_idx = original_indices[0]
            end_idx = original_indices[-1]
            
            if swing_type == "high":
                best_idx, max_high = find_highest_in_range(chart_data, start_idx, end_idx)
                swing["index"] = best_idx
                swing["price"] = max_high
                swing["timestamp"] = chart_data["x"][best_idx]
                
            elif swing_type == "low":
                best_idx, min_low = find_lowest_in_range(chart_data, start_idx, end_idx)
                swing["index"] = best_idx
                swing["price"] = min_low
                swing["timestamp"] = chart_data["x"][best_idx]
                
    return swings


# ============================================================================
# CORE SWING DETECTION
# ============================================================================

def is_inside_bar(chart_data: Dict[str, Any], index: int) -> bool:
    """
    Check if a bar is an inside bar (high < prev high AND low > prev low)

    Args:
        chart_data: Chart data
        index: Index to check

    Returns:
        True if inside bar
    """
    if index < 1 or index >= len(chart_data["high"]):
        return False

    try:
        return (chart_data["high"][index] < chart_data["high"][index - 1] and
                chart_data["low"][index] > chart_data["low"][index - 1])
    except (IndexError, TypeError):
        return False


def is_swing_high_formed(chart_data: Dict[str, Any], offset0: int, offset1: int, offset2: int) -> bool:
    """
    Check if a swing high is formed: high[offset0] < high[offset1] > high[offset2]

    Args:
        chart_data: Chart data
        offset0: Left bar index
        offset1: Center bar index (potential swing high)
        offset2: Right bar index

    Returns:
        True if swing high pattern exists
    """
    try:
        if offset0 < 0 or offset1 < 0 or offset2 < 0:
            return False
        if offset2 >= len(chart_data["high"]):
            return False

        return (chart_data["high"][offset0] < chart_data["high"][offset1] and
                chart_data["high"][offset1] > chart_data["high"][offset2])
    except (IndexError, TypeError):
        return False


def is_swing_low_formed(chart_data: Dict[str, Any], offset0: int, offset1: int, offset2: int) -> bool:
    """
    Check if a swing low is formed: low[offset0] > low[offset1] < low[offset2]

    Args:
        chart_data: Chart data
        offset0: Left bar index
        offset1: Center bar index (potential swing low)
        offset2: Right bar index

    Returns:
        True if swing low pattern exists
    """
    try:
        if offset0 < 0 or offset1 < 0 or offset2 < 0:
            return False
        if offset2 >= len(chart_data["low"]):
            return False

        return (chart_data["low"][offset0] > chart_data["low"][offset1] and
                chart_data["low"][offset1] < chart_data["low"][offset2])
    except (IndexError, TypeError):
        return False


def find_highest_in_range(chart_data: Dict[str, Any], start: int, end: int) -> Tuple[int, float]:
    """
    Find the highest point in a range of bars

    Args:
        chart_data: Chart data
        start: Start index (inclusive)
        end: End index (inclusive)

    Returns:
        Tuple of (index, price) of highest point
    """
    highest_price = float('-inf')
    highest_index = start

    for i in range(start, min(end + 1, len(chart_data["high"]))):
        try:
            if chart_data["high"][i] > highest_price:
                highest_price = chart_data["high"][i]
                highest_index = i
        except (IndexError, TypeError):
            continue

    return highest_index, highest_price


def find_lowest_in_range(chart_data: Dict[str, Any], start: int, end: int) -> Tuple[int, float]:
    """
    Find the lowest point in a range of bars

    Args:
        chart_data: Chart data
        start: Start index (inclusive)
        end: End index (inclusive)

    Returns:
        Tuple of (index, price) of lowest point
    """
    lowest_price = float('inf')
    lowest_index = start

    for i in range(start, min(end + 1, len(chart_data["low"]))):
        try:
            if chart_data["low"][i] < lowest_price:
                lowest_price = chart_data["low"][i]
                lowest_index = i
        except (IndexError, TypeError):
            continue

    return lowest_index, lowest_price


def detect_swings(
    chart_data: Dict[str, Any],
    timeframe: str,
    sensitivity_factor: float = 1.0,
    is_micro: bool = False,
    volatility_regime: str = "normal"
) -> List[Dict[str, Any]]:
    """
    Detect swing highs and lows from candlestick data using Pine Script logic

    Improved to detect the actual highest/lowest point of a swing, not just
    the pivot point. Based on bharatTrader's Swing Points indicator logic.

    Args:
        chart_data: Chart data with x, open, high, low, close arrays
        timeframe: Current timeframe (1m, 5m, 1h, etc.)
        sensitivity_factor: Sensitivity multiplier (default: 1.0)
        is_micro: If True, use smaller lookback for micro swings
        volatility_regime: Volatility state for adaptive lookback

    Returns:
        List of swing dictionaries
    """
    if not validate_chart_data(chart_data, min_candles=10):
        logger.warning("Invalid chart data for swing detection")
        return []

    # Calculate lookback
    if is_micro:
        base_lookback = get_adjusted_swing_lookback(timeframe, sensitivity_factor, volatility_regime)
        lookback = max(2, int(base_lookback * 0.5))  # Micro uses 50% of base
    else:
        lookback = get_adjusted_swing_lookback(timeframe, sensitivity_factor, volatility_regime)

    swings = []
    n = len(chart_data["x"])

    # Track offsets for non-inside bars (similar to Pine Script)
    # These store the bar_index of non-inside bars
    # We need to track previous values too (like Pine Script's [1] history operator)
    offset1 = -1  # Most recent non-inside bar
    offset2 = -1  # Second most recent non-inside bar
    prev_offset1 = -1  # Previous value of offset1 (like offset1[1] in Pine)
    prev_offset2 = -1  # Previous value of offset2 (like offset2[1] in Pine)

    for i in range(n):
        # Check if current bar is inside bar - if not inside bar, check for swings
        # using PREVIOUS offset values
        is_inside = is_inside_bar(chart_data, i)

        if not is_inside:
            # Current bar is not inside bar
            # Check if prev_offset1 forms a swing using current bar, prev_offset1, and prev_offset2
            if prev_offset1 >= 0 and prev_offset2 >= 0:
                # Check for swing high: i < prev_offset1 > prev_offset2
                # This means: high[i] < high[prev_offset1] > high[prev_offset2]
                # Based on Pine Script: isTermHigh(offset0, offset1, offset2) where offset1 is the pivot
                if is_swing_high_formed(chart_data, i, prev_offset1, prev_offset2):
                    # prev_offset1 is the pivot point where swing high pattern is detected
                    # The swing formation spans from prev_offset2 to i, with pivot at prev_offset1
                    # We need to find the ACTUAL highest point within this swing formation
                    # Search the entire swing range to find the absolute highest high
                    range_start = max(0, prev_offset2)
                    range_end = min(n - 1, i)

                    # Find the actual highest point in the swing formation range
                    highest_idx, highest_price = find_highest_in_range(chart_data, range_start, range_end)

                    # Double-check: ensure we're using the actual high value from that candle
                    if highest_idx >= 0 and highest_idx < len(chart_data["high"]):
                        highest_price = chart_data["high"][highest_idx]
                    else:
                        # Fallback to pivot point if search failed
                        highest_idx = prev_offset1
                        highest_price = chart_data["high"][prev_offset1] if prev_offset1 < len(chart_data["high"]) else 0

                    swing = {
                        "type": "high",
                        "index": highest_idx,
                        "price": highest_price,
                        "timestamp": chart_data["x"][highest_idx] if highest_idx < len(chart_data["x"]) else None,
                        "swingType": "micro" if is_micro else "macro",
                        "lookback": lookback,
                        "pivot_index": prev_offset1  # Original pivot point for reference
                    }
                    swings.append(swing)

                # Check for swing low: i > prev_offset1 < prev_offset2
                # This means: low[i] > low[prev_offset1] < low[prev_offset2]
                # Based on Pine Script: isTermLow(offset0, offset1, offset2) where offset1 is the pivot
                if is_swing_low_formed(chart_data, i, prev_offset1, prev_offset2):
                    # prev_offset1 is the pivot point where swing low pattern is detected
                    # The swing formation spans from prev_offset2 to i, with pivot at prev_offset1
                    # We need to find the ACTUAL lowest point within this swing formation
                    # Search the entire swing range to find the absolute lowest low
                    range_start = max(0, prev_offset2)
                    range_end = min(n - 1, i)

                    # Find the actual lowest point in the swing formation range
                    lowest_idx, lowest_price = find_lowest_in_range(chart_data, range_start, range_end)

                    # Double-check: ensure we're using the actual low value from that candle
                    if lowest_idx >= 0 and lowest_idx < len(chart_data["low"]):
                        lowest_price = chart_data["low"][lowest_idx]
                    else:
                        # Fallback to pivot point if search failed
                        lowest_idx = prev_offset1
                        lowest_price = chart_data["low"][prev_offset1] if prev_offset1 < len(chart_data["low"]) else 0

                    swing = {
                        "type": "low",
                        "index": lowest_idx,
                        "price": lowest_price,
                        "timestamp": chart_data["x"][lowest_idx] if lowest_idx < len(chart_data["x"]) else None,
                        "swingType": "micro" if is_micro else "macro",
                        "lookback": lookback,
                        "pivot_index": prev_offset1  # Original pivot point for reference
                    }
                    swings.append(swing)

            # Update offsets (only for non-inside bars)
            # Store previous values before updating
            prev_offset2 = offset2
            prev_offset1 = offset1

            # Update current values
            offset2 = offset1
            offset1 = i

    logger.info(f"Detected {len(swings)} raw swings (lookback={lookback}, is_micro={is_micro})")
    return swings


# ============================================================================
# INTERNAL/EXTERNAL SWING FILTERING
# ============================================================================

def filter_internal_swings(
    micro_swings: List[Dict[str, Any]],
    macro_swings: List[Dict[str, Any]],
    chart_data: Dict[str, Any]
) -> List[Dict[str, Any]]:
    """
    Filter micro swings to only include those that are internal to macro swings.
    
    A micro swing is considered "internal" if it occurs between two consecutive
    macro swings of opposite types (high between two lows, or low between two highs).
    This ensures micro swings represent internal structure within the macro trend.
    
    Args:
        micro_swings: List of detected micro swings
        macro_swings: List of detected macro swings (external structure)
        chart_data: Chart data for price validation
    
    Returns:
        Filtered list of micro swings that are internal to macro structure
    """
    if not micro_swings or not macro_swings or len(macro_swings) < 2:
        return micro_swings
    
    # Sort macro swings by index to ensure proper ordering
    sorted_macro = sorted(macro_swings, key=lambda s: s.get("index", 0))
    
    internal_swings = []
    
    for micro_swing in micro_swings:
        micro_idx = micro_swing.get("index", -1)
        micro_type = micro_swing.get("type", "")
        
        if micro_idx < 0:
            continue
        
        # Find the macro swings that bracket this micro swing
        prev_macro = None
        next_macro = None
        
        for i, macro_swing in enumerate(sorted_macro):
            macro_idx = macro_swing.get("index", -1)
            
            if macro_idx < 0:
                continue
            
            if macro_idx < micro_idx:
                prev_macro = macro_swing
            elif macro_idx > micro_idx and next_macro is None:
                next_macro = macro_swing
                break
        
        # A micro swing is internal if:
        # 1. It's between two macro swings (has both prev and next)
        # 2. The micro swing type is opposite to at least one of the macro swings
        #    (e.g., micro high between two macro lows, or micro low between two macro highs)
        is_internal = False
        
        if prev_macro and next_macro:
            prev_type = prev_macro.get("type", "")
            next_type = next_macro.get("type", "")
            
            # Micro swing is internal if it's opposite to the surrounding macro swings
            # This means it's a correction/pullback within the macro trend
            if micro_type == "high" and (prev_type == "low" or next_type == "low"):
                is_internal = True
            elif micro_type == "low" and (prev_type == "high" or next_type == "high"):
                is_internal = True
        elif prev_macro:
            # If only previous macro exists, check if micro is opposite type
            prev_type = prev_macro.get("type", "")
            if micro_type != prev_type:
                is_internal = True
        elif next_macro:
            # If only next macro exists, check if micro is opposite type
            next_type = next_macro.get("type", "")
            if micro_type != next_type:
                is_internal = True
        
        if is_internal:
            internal_swings.append(micro_swing)
    
    logger.info(f"Filtered {len(micro_swings)} micro swings to {len(internal_swings)} internal swings")
    return internal_swings


# ============================================================================
# SWING INVALIDATION (FIXED LOGIC)
# ============================================================================

def should_invalidate_swing(
    new_swing: Dict[str, Any],
    old_swing: Dict[str, Any],
    chart_data: Dict[str, Any],
    atr_multiplier: float = 1.0
) -> bool:
    """
    Determine if new swing should invalidate old swing
    
    FIXED LOGIC:
    - Only invalidate if swings are VERY close (within ATR threshold)
    - AND new swing is more extreme
    - Does NOT invalidate distant swings (they're part of trend)
    
    Args:
        new_swing: New swing that might invalidate old swing
        old_swing: Existing swing that might be invalidated
        chart_data: Chart data for ATR calculation
        atr_multiplier: Multiplier for ATR threshold (default: 1.0)
    
    Returns:
        True if old swing should be invalidated
    """
    # Validate both swings
    if not validate_swing(new_swing) or not validate_swing(old_swing):
        return False
    
    # Must be same type
    if new_swing["type"] != old_swing["type"]:
        return False
    
    # Calculate ATR at new swing location
    atr = safe_get_atr(chart_data, new_swing["index"])
    threshold = atr * atr_multiplier
    
    # Calculate price distance
    price_distance = abs(new_swing["price"] - old_swing["price"])
    
    # Only invalidate if very close
    if price_distance < threshold:
        # Check if new swing is more extreme
        if new_swing["type"] == "low":
            return new_swing["price"] < old_swing["price"]  # New is lower
        else:  # high
            return new_swing["price"] > old_swing["price"]  # New is higher
    
    # Don't invalidate distant swings
    return False


# ============================================================================
# SWING FILTERING & VALIDATION
# ============================================================================

def filter_alternating_swings(
    swings: List[Dict[str, Any]],
    chart_data: Dict[str, Any]
) -> List[Dict[str, Any]]:
    """
    Filter swings to ensure alternating highs/lows
    
    FIXED LOGIC:
    - Uses ATR-based invalidation (not overly aggressive)
    - Preserves trend structure
    - Properly handles consecutive same-type swings
    
    Args:
        swings: List of raw swings
        chart_data: Chart data for ATR calculation
    
    Returns:
        Filtered list of alternating swings
    """
    if not swings:
        return []
    
    # Sort by index
    sorted_swings = sorted(swings, key=lambda s: s.get("index", 0))
    
    validated = []
    last_high = None
    last_low = None
    
    for swing in sorted_swings:
        if not validate_swing(swing):
            continue
        
        swing_type = swing["type"]
        
        if swing_type == "high":
            # Check if we need to handle consecutive highs
            if validated and validated[-1]["type"] == "high":
                prev_swing = validated[-1]
                
                # Use ATR-based invalidation
                if should_invalidate_swing(swing, prev_swing, chart_data):
                    # New high invalidates previous high
                    validated.pop()
                    validated.append(swing)
                    last_high = swing
                else:
                    # Swings not close enough - skip this one
                    continue
            else:
                # No consecutive high issue
                validated.append(swing)
                last_high = swing
        
        else:  # low
            # Check if we need to handle consecutive lows
            if validated and validated[-1]["type"] == "low":
                prev_swing = validated[-1]
                
                # Use ATR-based invalidation
                if should_invalidate_swing(swing, prev_swing, chart_data):
                    # New low invalidates previous low
                    validated.pop()
                    validated.append(swing)
                    last_low = swing
                else:
                    # Swings not close enough - skip this one
                    continue
            else:
                # No consecutive low issue
                validated.append(swing)
                last_low = swing
    
    logger.info(f"Filtered to {len(validated)} alternating swings")
    return validated


# ============================================================================
# MARKET STRUCTURE ANALYSIS
# ============================================================================

def determine_market_structure(swings: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Determine market structure patterns (HH, HL, LH, LL)
    
    Args:
        swings: List of validated swings
    
    Returns:
        Swings with structure labels added
    """
    if len(swings) < 2:
        return swings
    
    # Separate highs and lows
    highs = [s for s in swings if s["type"] == "high"]
    lows = [s for s in swings if s["type"] == "low"]
    
    # Label highs
    for i, high in enumerate(highs):
        if i == 0:
            high["structure"] = "H"  # First high
        else:
            prev_high = highs[i - 1]
            if high["price"] > prev_high["price"]:
                high["structure"] = "HH"  # Higher High
            elif high["price"] < prev_high["price"]:
                high["structure"] = "LH"  # Lower High
            else:
                high["structure"] = "EH"  # Equal High
    
    # Label lows
    for i, low in enumerate(lows):
        if i == 0:
            low["structure"] = "L"  # First low
        else:
            prev_low = lows[i - 1]
            if low["price"] < prev_low["price"]:
                low["structure"] = "LL"  # Lower Low
            elif low["price"] > prev_low["price"]:
                low["structure"] = "HL"  # Higher Low
            else:
                low["structure"] = "EL"  # Equal Low
    
    return swings


# ============================================================================
# BOS/CHOCH DETECTION (FIXED ATTRIBUTION)
# ============================================================================


def detect_bos_and_choch(swings: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    CORRECTED BOS/CHOCH Detection with Proper Logic
    
    BOS (Break of Structure) = Continuation
    - HH breaks previous HH in uptrend
    - LL breaks previous LL in downtrend
    
    CHoCH (Change of Character) = Reversal
    - LL that breaks the HL which PRECEDED and ENABLED a HH (uptrend break)
    - HH that breaks the LH which PRECEDED and ENABLED a LL (downtrend break)
    
    CRITICAL RULE (from user feedback):
    For CHoCH, the broken swing must have been followed by at least one
    continuation move (HH after HL, or LL after LH) before the reversal.
    
    Example: HH, HL, HH, HL, HH, LL
    - The LL must break the HL that CREATED one of the HHs
    - Not just any HL in the sequence
    
    Args:
        swings: List of swings with structure labels
    
    Returns:
        Swings with bos/choch flags and break data
    """
    if len(swings) < 4:
        return swings
    
    # Initialize
    for swing in swings:
        swing["bos"] = False
        swing["choch"] = False
        swing["brokenSwingIndex"] = None
        swing["breakLevel"] = None
    
    # Add index tracking
    for idx, swing in enumerate(swings):
        swing["_idx"] = idx
    
    highs = [s for s in swings if s["type"] == "high"]
    lows = [s for s in swings if s["type"] == "low"]
    
    # ========================================
    # STEP 1: DETECT BOS (Continuation)
    # ========================================
    
    # Bullish BOS: HH breaks previous HH
    for i in range(1, len(highs)):
        if highs[i].get("structure") == "HH":
            highs[i]["bos"] = True
            highs[i]["brokenSwingIndex"] = highs[i-1]["_idx"]
            highs[i]["breakLevel"] = highs[i-1]["price"]
    
    # Bearish BOS: LL breaks previous LL
    for i in range(1, len(lows)):
        if lows[i].get("structure") == "LL":
            lows[i]["bos"] = True
            lows[i]["brokenSwingIndex"] = lows[i-1]["_idx"]
            lows[i]["breakLevel"] = lows[i-1]["price"]
    
    # ========================================
    # STEP 2: DETECT CHOCH (Reversal)
    # CHoCH overrides BOS
    # ========================================
    
    # BEARISH CHoCH: LL that breaks HL which created a HH
    for i in range(len(lows)):
        current_low = lows[i]
        
        # Only process LL structures
        if current_low.get("structure") != "LL":
            continue
        
        # Look backwards for HLs that this LL might be breaking
        for j in range(i-1, -1, -1):
            prev_low = lows[j]
            
            # Skip if not HL
            if prev_low.get("structure") != "HL":
                continue
            
            # Does this LL break below this HL?
            if current_low["price"] >= prev_low["price"]:
                continue  # Doesn't break this HL
            
            # KEY CHECK: Was this HL followed by at least one HH?
            # Find all highs between this HL and current LL
            highs_between = [
                h for h in highs
                if h["_idx"] > prev_low["_idx"] and h["_idx"] < current_low["_idx"]
            ]
            
            # Check if any of these highs were HH
            has_hh_after = any(h.get("structure") == "HH" for h in highs_between)
            
            if has_hh_after:
                # This HL created at least one HH, and we're breaking it = CHoCH!
                current_low["choch"] = True
                current_low["brokenSwingIndex"] = prev_low["_idx"]
                current_low["breakLevel"] = prev_low["price"]
                current_low["bos"] = False  # CHoCH takes priority
                break  # Found the CHoCH, stop looking
        
        # If no CHoCH found, the BOS flag (if set) remains
    
    # BULLISH CHoCH: HH that breaks LH which created a LL
    for i in range(len(highs)):
        current_high = highs[i]
        
        # Only process HH structures
        if current_high.get("structure") != "HH":
            continue
        
        # Look backwards for LHs that this HH might be breaking
        for j in range(i-1, -1, -1):
            prev_high = highs[j]
            
            # Skip if not LH
            if prev_high.get("structure") != "LH":
                continue
            
            # Does this HH break above this LH?
            if current_high["price"] <= prev_high["price"]:
                continue  # Doesn't break this LH
            
            # KEY CHECK: Was this LH followed by at least one LL?
            # Find all lows between this LH and current HH
            lows_between = [
                l for l in lows
                if l["_idx"] > prev_high["_idx"] and l["_idx"] < current_high["_idx"]
            ]
            
            # Check if any of these lows were LL
            has_ll_after = any(l.get("structure") == "LL" for l in lows_between)
            
            if has_ll_after:
                # This LH created at least one LL, and we're breaking it = CHoCH!
                current_high["choch"] = True
                current_high["brokenSwingIndex"] = prev_high["_idx"]
                current_high["breakLevel"] = prev_high["price"]
                current_high["bos"] = False  # CHoCH takes priority
                break  # Found the CHoCH, stop looking
        
        # If no CHoCH found, the BOS flag (if set) remains
    
    # Cleanup
    for swing in swings:
        if "_idx" in swing:
            del swing["_idx"]
    
    return swings



# ============================================================================
# MAIN DETECTION FUNCTION
# ============================================================================

def detect_swing_structure(
    chart_data: Dict[str, Any],
    timeframe: str = "1h",
    sensitivity_factor: float = 1.0,
    detect_micro: bool = True,
    is_higher_tf: bool = False,
    volatility_regime: str = "normal"
) -> List[Dict[str, Any]]:
    """
    Main function to detect swing structure with market analysis
    
    Args:
        chart_data: Chart data with OHLCV arrays
        timeframe: Timeframe string
        sensitivity_factor: Sensitivity multiplier
        detect_micro: Whether to detect micro swings
        is_higher_tf: Whether this is higher timeframe data
        volatility_regime: Volatility state
    
    Returns:
        List of swings with full analysis
    """
    if not validate_chart_data(chart_data):
        logger.error("Invalid chart data provided")
        return []
    
    all_swings = []
    
    # Use separate sensitivity settings for macro vs micro swings.
    # Base sensitivity_factor can still be used as a global multiplier if callers want to tune it.
    # Defaults (when sensitivity_factor=1.0):
    # - Macro swings: 0.5  → larger lookback  → fewer, higher‑timeframe swings
    # - Micro swings: 1.6  → smaller lookback → more frequent, intra‑structure swings
    macro_sensitivity = sensitivity_factor * 0.5
    micro_sensitivity = sensitivity_factor * 1.6
    
    # Detect macro swings
    macro_swings = detect_swings(
        chart_data=chart_data,
        timeframe=timeframe,
        sensitivity_factor=macro_sensitivity,
        is_micro=False,
        volatility_regime=volatility_regime
    )
    
    # Filter to alternating
    macro_swings = filter_alternating_swings(macro_swings, chart_data)
    
    # Add market structure
    macro_swings = determine_market_structure(macro_swings)
    
    # Add BOS/CHOCH
    macro_swings = detect_bos_and_choch(macro_swings)
    
    # Mark as higher TF if applicable
    for swing in macro_swings:
        swing["isHigherTF"] = is_higher_tf
    
    all_swings.extend(macro_swings)
    
    # Detect micro swings if requested
    if detect_micro:
        micro_swings = detect_swings(
            chart_data=chart_data,
            timeframe=timeframe,
            sensitivity_factor=micro_sensitivity,
            is_micro=True,
            volatility_regime=volatility_regime
        )
        
        # Filter to alternating
        micro_swings = filter_alternating_swings(micro_swings, chart_data)
        
        # Filter micro swings to be internal to macro swings (external structure)
        # This ensures micro swings are truly "internal" - occurring between macro swing points
        if macro_swings and len(macro_swings) >= 2:
            micro_swings = filter_internal_swings(micro_swings, macro_swings, chart_data)
        
        # Add market structure
        micro_swings = determine_market_structure(micro_swings)
        
        # Mark as micro/internal
        for swing in micro_swings:
            swing["isHigherTF"] = False
            swing["isInternal"] = True  # Explicitly mark as internal
        
        all_swings.extend(micro_swings)
    
    # Mark macro swings as external
    for swing in macro_swings:
        swing["isExternal"] = True  # Explicitly mark as external
    
    # Sort by index
    all_swings.sort(key=lambda s: s.get("index", 0))
    
    logger.info(f"Total swings detected: {len(all_swings)}")
    return all_swings


# ============================================================================
# MULTI-TIMEFRAME DETECTION
# ============================================================================

def detect_multi_timeframe_swings(
    chart_data: Dict[str, Any],
    current_timeframe: str,
    sensitivity_factor: float = 1.0,
    detect_micro: bool = True
) -> List[Dict[str, Any]]:
    """
    Detect swings across multiple timeframes
    
    Args:
        chart_data: Chart data for current timeframe
        current_timeframe: Current timeframe
        sensitivity_factor: Sensitivity multiplier
        detect_micro: Whether to detect micro swings
    
    Returns:
        Combined list of swings from multiple timeframes
    """
    if not validate_chart_data(chart_data):
        return []
    
    all_swings = []
    
    # Current timeframe swings
    current_swings = detect_swing_structure(
        chart_data=chart_data,
        timeframe=current_timeframe,
        sensitivity_factor=sensitivity_factor,
        detect_micro=detect_micro,
        is_higher_tf=False
    )
    
    all_swings.extend(current_swings)
    
    # Higher timeframe swings
    higher_tf = get_next_higher_timeframe(current_timeframe)
    
    if higher_tf:
        # Aggregate to higher timeframe
        aggregated_data, index_map = aggregate_candles(
            chart_data=chart_data,
            source_timeframe=current_timeframe,
            target_timeframe=higher_tf,
            return_index_map=True
        )
        
        if validate_chart_data(aggregated_data):
            # Detect swings on higher timeframe
            higher_swings = detect_swing_structure(
                chart_data=aggregated_data,
                timeframe=higher_tf,
                sensitivity_factor=sensitivity_factor,
                detect_micro=False,  # Don't detect micro on higher TF
                is_higher_tf=True
            )
            
            # Map indices back to original timeframe and refine them
            higher_swings = refine_swing_indices(higher_swings, chart_data, index_map)
            
            all_swings.extend(higher_swings)
    
    # Sort by index
    all_swings.sort(key=lambda s: s.get("index", 0))
    
    logger.info(f"Multi-timeframe detection: {len(all_swings)} total swings")
    return all_swings


# ============================================================================
# EXPORTS
# ============================================================================

__all__ = [
    'detect_swing_structure',
    'detect_multi_timeframe_swings',
    'detect_swings',
    'filter_alternating_swings',
    'determine_market_structure',
    'detect_bos_and_choch',
    'validate_swing',
    'validate_chart_data',
    'refine_swing_indices',
    'get_swing_lookback',
    'get_adjusted_swing_lookback',
    'aggregate_candles',
    'is_inside_bar',
    'is_swing_high_formed',
    'is_swing_low_formed',
    'find_highest_in_range',
    'find_lowest_in_range',
]
