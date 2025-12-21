"""
Swing Detection and Market Structure Analysis
Complete rewrite with robust error handling and fixed logic

Features:
- Robust None/type checking throughout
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
import json
import os
from datetime import datetime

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
# CANDLE REDUCTION (performance)
# ============================================================================
REDUCE_CANDLES_FACTOR = 0.5
REDUCE_MIN_KEEP = 50


def _maybe_reduce_chart(chart_data: Dict[str, Any], factor: float = REDUCE_CANDLES_FACTOR, min_keep: int = REDUCE_MIN_KEEP) -> Dict[str, Any]:
    try:
        n = len(chart_data.get("x", []))
        if n <= min_keep:
            return chart_data
        keep = max(int(n * factor), min_keep)
        new = {}
        for k, v in chart_data.items():
            if isinstance(v, list):
                new[k] = v[-keep:]
            else:
                new[k] = v
        logger.info(f"⏱️ Reduced chart candles from {n} to {keep} for performance")
        return new
    except Exception:
        return chart_data

# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================

def validate_chart_data(chart_data: Dict[str, Any], min_candles: int = 5) -> bool:
    """
    Validate chart data has required fields and sufficient data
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
    lengths = [len(chart_data[field]) for field in required_fields]
    if len(set(lengths)) > 1:
        logger.warning(f"Chart data arrays have mismatched lengths: {lengths}")
        return False
    return True


def validate_swing(swing: Dict[str, Any]) -> bool:
    if not swing or not isinstance(swing, dict):
        return False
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
    if "timestamp" in swing and swing["timestamp"] is None:
        pass
    return True


# ============================================================================
# LOOKBACK CALCULATION
# ============================================================================

def get_swing_lookback(timeframe: str) -> int:
    return BASE_LOOKBACK_MAP.get(timeframe, 10)


def get_adjusted_swing_lookback(
    timeframe: str,
    sensitivity_factor: float = 1.0,
    volatility_regime: str = "normal"
) -> int:
    base_lookback = get_swing_lookback(timeframe)
    adjusted = base_lookback / sensitivity_factor
    volatility_multipliers = {
        "compression": 0.8,
        "normal": 1.0,
        "expansion": 1.2
    }
    vol_mult = volatility_multipliers.get(volatility_regime, 1.0)
    adjusted *= vol_mult
    return max(2, int(adjusted))


# ============================================================================
# CORE SWING DETECTION
# ============================================================================

def is_inside_bar(chart_data: Dict[str, Any], index: int) -> bool:
    if index < 1 or index >= len(chart_data["high"]):
        return False
    try:
        return (chart_data["high"][index] < chart_data["high"][index - 1] and
                chart_data["low"][index] > chart_data["low"][index - 1])
    except (IndexError, TypeError):
        return False


def is_swing_high_formed(chart_data: Dict[str, Any], offset0: int, offset1: int, offset2: int) -> bool:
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
    volatility_regime: str = "normal"
) -> List[Dict[str, Any]]:
    if not validate_chart_data(chart_data, min_candles=10):
        logger.warning("Invalid chart data for swing detection")
        return []
    chart_data = _maybe_reduce_chart(chart_data)
    lookback = get_adjusted_swing_lookback(timeframe, sensitivity_factor, volatility_regime)
    swings = []
    n = len(chart_data["x"])
    offset1 = -1
    offset2 = -1
    prev_offset1 = -1
    prev_offset2 = -1
    for i in range(n):
        is_inside = is_inside_bar(chart_data, i)
        if not is_inside:
            if prev_offset1 >= 0 and prev_offset2 >= 0:
                if is_swing_high_formed(chart_data, i, prev_offset1, prev_offset2):
                    range_start = max(0, prev_offset2)
                    range_end = min(n - 1, i)
                    highest_idx, highest_price = find_highest_in_range(chart_data, range_start, range_end)
                    if highest_idx >= 0 and highest_idx < len(chart_data["high"]):
                        highest_price = chart_data["high"][highest_idx]
                    else:
                        highest_idx = prev_offset1
                        highest_price = chart_data["high"][prev_offset1] if prev_offset1 < len(chart_data["high"]) else 0
                    swing = {
                        "type": "high",
                        "index": highest_idx,
                        "price": highest_price,
                        "timestamp": chart_data["x"][highest_idx] if highest_idx < len(chart_data["x"]) else None,
                        "lookback": lookback,
                        "pivot_index": prev_offset1
                    }
                    swings.append(swing)
                if is_swing_low_formed(chart_data, i, prev_offset1, prev_offset2):
                    range_start = max(0, prev_offset2)
                    range_end = min(n - 1, i)
                    lowest_idx, lowest_price = find_lowest_in_range(chart_data, range_start, range_end)
                    if lowest_idx >= 0 and lowest_idx < len(chart_data["low"]):
                        lowest_price = chart_data["low"][lowest_idx]
                    else:
                        lowest_idx = prev_offset1
                        lowest_price = chart_data["low"][prev_offset1] if prev_offset1 < len(chart_data["low"]) else 0
                    swing = {
                        "type": "low",
                        "index": lowest_idx,
                        "price": lowest_price,
                        "timestamp": chart_data["x"][lowest_idx] if lowest_idx < len(chart_data["x"]) else None,
                        "lookback": lookback,
                        "pivot_index": prev_offset1
                    }
                    swings.append(swing)
            prev_offset2 = offset2
            prev_offset1 = offset1
            offset2 = offset1
            offset1 = i
    logger.info(f"Detected {len(swings)} raw swings (lookback={lookback})")
    return swings


# (rest of file continues with same logic: filter_alternating_swings,
# determine_market_structure, detect_swing_structure, export_swings_as_strings)

"""
Swing Detection and Market Structure Analysis
Complete rewrite with robust error handling and fixed logic

Features:
- Robust None/type checking throughout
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


def get_next_higher_timeframe(current_tf: str) -> Optional[str]:
    """
    Get the next higher timeframe for swing detection
    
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
        volatility_regime: Volatility state for adaptive lookback

    Returns:
        List of swing dictionaries
    """
    if not validate_chart_data(chart_data, min_candles=10):
        logger.warning("Invalid chart data for swing detection")
        return []

    # Calculate lookback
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

    logger.info(f"Detected {len(swings)} raw swings (lookback={lookback})")
    return swings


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
    - Preserves trend structure
    - Properly handles consecutive same-type swings
    
    Args:
        swings: List of raw swings
        chart_data: Chart data
    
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
                
                # FIXED: Always keep the HIGHER of the two consecutive highs
                # to ensure proper alternation (was skipping, leaving duplicates)
                if swing["price"] > prev_swing["price"]:
                    # New high is higher - replace previous
                    validated.pop()
                    validated.append(swing)
                    last_high = swing
                else:
                    # Previous high is higher - keep it, skip new one
                    continue
            else:
                # No consecutive high issue
                validated.append(swing)
                last_high = swing
        
        else:  # low
            # Check if we need to handle consecutive lows
            if validated and validated[-1]["type"] == "low":
                prev_swing = validated[-1]
                
                # FIXED: Always keep the LOWER of the two consecutive lows
                # to ensure proper alternation (was skipping, leaving duplicates)
                if swing["price"] < prev_swing["price"]:
                    # New low is lower - replace previous
                    validated.pop()
                    validated.append(swing)
                    last_low = swing
                else:
                    # Previous low is lower - keep it, skip new one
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
# MAIN DETECTION FUNCTION
# ============================================================================

def detect_swing_structure(
    chart_data: Dict[str, Any],
    timeframe: str = "1h",
    sensitivity_factor: float = 1.0,
    is_higher_tf: bool = False,
    volatility_regime: str = "normal"
) -> List[Dict[str, Any]]:
    """
    Main function to detect swing structure with market analysis
    
    Args:
        chart_data: Chart data with OHLCV arrays
        timeframe: Timeframe string
        sensitivity_factor: Sensitivity multiplier
        is_higher_tf: Whether this is higher timeframe data
        volatility_regime: Volatility state
    
    Returns:
        List of swings with full analysis
    """
    if not validate_chart_data(chart_data):
        logger.error("Invalid chart data provided")
        return []
    
    all_swings = []
    
    # Detect swings
    swings = detect_swings(
        chart_data=chart_data,
        timeframe=timeframe,
        sensitivity_factor=sensitivity_factor,
        volatility_regime=volatility_regime
    )
    
    # Filter to alternating
    swings = filter_alternating_swings(swings, chart_data)
    
    # Add market structure
    swings = determine_market_structure(swings)
    
    # Mark as higher TF if applicable
    for swing in swings:
        swing["isHigherTF"] = is_higher_tf
    
    all_swings.extend(swings)
    
    # Sort by index
    all_swings.sort(key=lambda s: s.get("index", 0))
    
    # Ensure every swing has an ID
    for swing in all_swings:
        swing_id = swing.get("id")
        if not swing_id:
            tf_key = timeframe.upper()
            type_letter = (swing.get("type", "X")[0].upper() if swing.get("type") else "X")

            ts = swing.get("timestamp")
            unix_ts = None
            if ts is not None:
                try:
                    if isinstance(ts, datetime):
                        unix_ts = int(ts.timestamp())
                    elif isinstance(ts, (int, float)):
                        unix_ts = int(ts)
                    else:
                        unix_ts = int(datetime.fromisoformat(str(ts).replace('Z', '+00:00')).timestamp())
                except Exception:
                    unix_ts = swing.get("index", -1)
            else:
                unix_ts = swing.get("index", -1)

            swing_id = f"{tf_key}_{type_letter}_{unix_ts}"
            swing["id"] = swing_id

    filtered_swings = []
    for swing in all_swings:
        # Convert timestamp to unix if it's a datetime
        timestamp_value = swing.get("timestamp")
        if isinstance(timestamp_value, datetime):
            timestamp_value = int(timestamp_value.timestamp())

        filtered_swing = {
            "id": swing.get("id"),
            "type": swing.get("type"),
            "price": swing.get("price"),
            "timestamp": timestamp_value,
            "structure": swing.get("structure"),

            # Helpful metadata (still strictly swing-related)
            "lookback": swing.get("lookback"),
        }
        filtered_swings.append(filtered_swing)
    
    logger.info(f"Total swings detected: {len(filtered_swings)}")
    return filtered_swings


# ============================================================================
# MULTI-TIMEFRAME DETECTION
# ============================================================================

def detect_multi_timeframe_swings(
    chart_data: Dict[str, Any],
    current_timeframe: str,
    sensitivity_factor: float = 1.0
) -> List[Dict[str, Any]]:
    """
    Detect swings across multiple timeframes
    
    Args:
        chart_data: Chart data for current timeframe
        current_timeframe: Current timeframe
        sensitivity_factor: Sensitivity multiplier
    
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
                is_higher_tf=True
            )
            
            # Map indices back to original timeframe
            for swing in higher_swings:
                agg_index = swing.get("index")
                if agg_index is not None and agg_index in index_map:
                    # Use middle index of mapped range
                    original_indices = index_map[agg_index]
                    if original_indices:
                        swing["index"] = original_indices[len(original_indices) // 2]
                        swing["timestamp"] = chart_data["x"][swing["index"]]
            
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
    'validate_swing',
    'validate_chart_data',
    'get_swing_lookback',
    'get_adjusted_swing_lookback',
    'aggregate_candles',
    'is_inside_bar',
    'is_swing_high_formed',
    'is_swing_low_formed',
    'find_highest_in_range',
    'find_lowest_in_range',
    'export_swings_as_strings',
]


def export_swings_as_strings(
    chart_data: Dict[str, Any],
    timeframe: str = "1H",
    sensitivity_factor: float = 1.0,
    volatility_regime: str = "normal"
) -> List[str]:
    """
    Detect swings and return them as a list of JSON strings.

    Each item is a JSON string representing a single swing object
    with fields: id, type, tf, timestamp, price, kind.
    
    Args:
        chart_data: Chart data with OHLCV arrays
        timeframe: Timeframe identifier
        sensitivity_factor: Sensitivity multiplier
        volatility_regime: Volatility state
    
    Returns:
        List of JSON strings, one per swing
    """
    # Detect swings using existing pipeline
    swings = detect_swing_structure(
        chart_data=chart_data,
        timeframe=timeframe,
        sensitivity_factor=sensitivity_factor,
        is_higher_tf=False,
        volatility_regime=volatility_regime,
    )

    exported: List[Dict[str, Any]] = []

    for s in swings:
        idx = s.get("index")
        price = s.get("price")
        kind = s.get("type") if s.get("type") in ("high", "low") else (s.get("type") or "unknown")

        # timestamp: convert to unix timestamp (seconds)
        ts = None
        ts_candidate = s.get("timestamp")
        if ts_candidate is not None:
            try:
                if isinstance(ts_candidate, (int, float)):
                    ts = int(ts_candidate)
                elif hasattr(ts_candidate, 'timestamp'):
                    ts = int(ts_candidate.timestamp())
                else:
                    dt = datetime.fromisoformat(str(ts_candidate).replace('Z', '+00:00'))
                    ts = int(dt.timestamp())
            except Exception as e:
                logger.warning(f"Failed to convert timestamp {ts_candidate}: {e}")
                ts = None

        tf_key = (timeframe or "").upper()
        type_letter = (kind[0].upper() if isinstance(kind, str) and len(kind) > 0 else 'X')
        id_ts = ts if ts is not None else (idx if idx is not None else -1)
        obj_id = f"{tf_key}_{type_letter}_{id_ts}"

        obj = {
            "id": obj_id,
            "type": "swing",
            "tf": tf_key,
            "timestamp": ts,
            "price": price,
            "kind": kind
        }

        exported.append(obj)

    # Return JSON strings (no file I/O)
    return [json.dumps(o, ensure_ascii=False) for o in exported]
