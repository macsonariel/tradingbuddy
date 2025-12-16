"""
Swing Detection and Market Structure Indicator
Detects swing highs/lows and market structure (HH, HL, LH, LL)

Features:
- Invalidatable swings (new lower low removes previous low)
- Alternating swings (avoid multiple highs/lows in a row)
- Timeframe-adaptive lookback periods
- Right-side confirmation for real-time use
- Multi-timeframe support with candle aggregation
- Dynamic lookback adjustments per timeframe

MULTI-TIMEFRAME LOGIC:
- get_swing_lookback() / get_adjusted_swing_lookback(): Timeframe-aware lookback calculation
- aggregate_candles(): Aggregates lower TF candles into higher TF candles
- detect_multi_timeframe_swings(): Detects swings for multiple timeframes simultaneously
- Each swing includes timeframe and isHigherTF properties for identification
"""

from typing import Dict, List, Optional, Any, Union
import math

# Timeframe to minutes mapping (centralized constant)
TIMEFRAME_TO_MINUTES = {
    "1m": 1,
    "5m": 5,
    "15m": 15,
    "1h": 60,
    "4h": 240,
    "1d": 1440,
    "1w": 10080,  # 7 days * 24 hours * 60 minutes
    "1M": 43200   # ~30 days (approximate)
}

# Timeframe hierarchy for macro/micro detection
TIMEFRAME_HIERARCHY = ["1m", "5m", "15m", "1h", "4h", "1d", "1w", "1M"]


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


def get_swing_lookback(timeframe: str) -> int:
    """
    Get base lookback period based on timeframe
    Lower timeframes = smaller lookback, Higher timeframes = larger lookback
    
    Args:
        timeframe: Timeframe (1m, 5m, 15m, 1h, 4h, 1d, 1w, 1M)
    
    Returns:
        Base lookback period
    """
    lookback_map = {
        "1m": 2,   # 2 candles for 1m (more sensitive)
        "5m": 3,   # 3 candles for 5m
        "15m": 4,  # 4 candles for 15m
        "1h": 5,   # 5 candles for 1h
        "4h": 7,   # 7 candles for 4h
        "1d": 10,  # 10 candles for 1d
        "1w": 14,  # 14 candles for 1w (2 weeks)
        "1M": 20   # 20 candles for 1M (monthly)
    }
    return lookback_map.get(timeframe, 5)  # Default to 5


def get_adjusted_swing_lookback(timeframe: str, sensitivity_factor: float = 1.0) -> int:
    """
    Get dynamic lookback with sensitivity adjustment
    
    Args:
        timeframe: Timeframe (1m, 5m, 15m, 1h, 4h, 1d)
        sensitivity_factor: Multiplier for lookback (0.6 = more sensitive, 1.2 = less sensitive)
    
    Returns:
        Adjusted lookback period
    """
    base_lookback = get_swing_lookback(timeframe)
    
    # Apply sensitivity factor with timeframe-specific adjustments
    # Lower TFs get more sensitive (smaller multiplier), Higher TFs get stricter (larger multiplier)
    tf_multiplier = {
        "1m": 0.6,   # More sensitive for 1m
        "5m": 0.7,   # More sensitive for 5m
        "15m": 0.8,  # Slightly more sensitive for 15m
        "1h": 1.0,   # Standard for 1h
        "4h": 1.2,   # Stricter for 4h
        "1d": 1.5    # Stricter for 1d
    }
    
    tf_factor = tf_multiplier.get(timeframe, 1.0)
    adjusted_lookback = max(1, int(base_lookback * sensitivity_factor * tf_factor))
    
    return adjusted_lookback


def aggregate_candles(chart_data: Dict, source_timeframe: str, target_timeframe: str, return_index_map: bool = False) -> Dict:
    """
    MULTI-TIMEFRAME: Aggregate lower timeframe candles into higher timeframe candles
    
    This function groups lower TF candles (e.g., 1m) into higher TF candles (e.g., 1h).
    Each aggregated candle has:
    - Open: First candle's open
    - High: Maximum high of all candles in group
    - Low: Minimum low of all candles in group
    - Close: Last candle's close
    - Volume: Sum of all volumes in group
    - Timestamp: First candle's timestamp
    
    Args:
        chart_data: Chart data with x, open, high, low, close, volume arrays
        source_timeframe: Source timeframe (e.g., '1m', '5m')
        target_timeframe: Target timeframe (e.g., '1h', '4h')
        return_index_map: If True, also return mapping from aggregated index to original indices
    
    Returns:
        Aggregated chart data with same structure as input
        If return_index_map=True, returns tuple: (aggregated_data, index_map)
        where index_map[aggregated_idx] = list of original indices
    """
    if not chart_data or not chart_data.get("x") or len(chart_data["x"]) == 0:
        if return_index_map:
            return chart_data, {}
        return chart_data

    source_minutes = TIMEFRAME_TO_MINUTES.get(source_timeframe, 1)
    target_minutes = TIMEFRAME_TO_MINUTES.get(target_timeframe, 60)

    # If source is same or higher than target, return original
    if source_minutes >= target_minutes:
        if return_index_map:
            # Create identity mapping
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
    index_map = {}  # Maps aggregated index to list of original indices

    # Group candles by target timeframe
    i = 0
    agg_idx = 0
    while i < len(chart_data["x"]):
        group_end = min(int(i + aggregation_factor), len(chart_data["x"]))
        group = {
            "timestamps": [],
            "opens": [],
            "highs": [],
            "lows": [],
            "closes": [],
            "volumes": []
        }
        original_indices = []  # Track original indices in this group

        # Collect candles in this group
        for j in range(i, group_end):
            group["timestamps"].append(chart_data["x"][j])
            group["opens"].append(chart_data["open"][j])
            group["highs"].append(chart_data["high"][j])
            group["lows"].append(chart_data["low"][j])
            group["closes"].append(chart_data["close"][j])
            group["volumes"].append(chart_data.get("volume", [0] * len(chart_data["x"]))[j])
            original_indices.append(j)

        if len(group["timestamps"]) == 0:
            i += 1
            continue

        # Create aggregated candle
        aggregated["x"].append(group["timestamps"][0])  # Use first timestamp
        aggregated["open"].append(group["opens"][0])  # Open of first candle
        aggregated["high"].append(max(group["highs"]))  # Highest high
        aggregated["low"].append(min(group["lows"]))  # Lowest low
        aggregated["close"].append(group["closes"][-1])  # Close of last candle
        aggregated["volume"].append(sum(group["volumes"]))  # Sum of volumes
        
        # Store mapping: aggregated index -> original indices
        index_map[agg_idx] = original_indices
        agg_idx += 1

        i = group_end

    if return_index_map:
        return aggregated, index_map
    return aggregated


def detect_swings(chart_data: Dict, timeframe: str, sensitivity_factor: float = 1.0, is_micro: bool = False) -> List[Dict]:
    """
    Detect swing highs and lows from candlestick data
    Can detect both macro and micro swings based on lookback period
    
    Args:
        chart_data: Chart data with x, open, high, low, close arrays
        timeframe: Current timeframe (1m, 5m, 1h, etc.)
        sensitivity_factor: Optional sensitivity multiplier (default: 1.0)
        is_micro: If True, use smaller lookback for micro swings (default: False)
    
    Returns:
        Array of swing objects with type, index, price, timestamp, swingType
    """
    if not chart_data or not chart_data.get("x") or len(chart_data["x"]) < 5:
        return []

    # For micro swings, use smaller lookback (more sensitive)
    if is_micro:
        # Micro swings use 40-50% of normal lookback
        base_lookback = get_adjusted_swing_lookback(timeframe, sensitivity_factor)
        lookback = max(1, int(base_lookback * 0.4))
    else:
        # Macro swings use full lookback
        lookback = get_adjusted_swing_lookback(timeframe, sensitivity_factor)
    
    swings = []
    candles = []

    # Build candle objects
    for i in range(len(chart_data["x"])):
        candles.append({
            "index": i,
            "timestamp": chart_data["x"][i],
            "open": chart_data["open"][i],
            "high": chart_data["high"][i],
            "low": chart_data["low"][i],
            "close": chart_data["close"][i]
        })

    # Detect swing highs and lows
    min_lookback = max(1, int(lookback * 0.6))  # Use 60% of lookback for more sensitivity
    
    for i in range(min_lookback, len(candles) - min_lookback):
        candle = candles[i]
        
        # Skip if candle is invalid
        if not candle or candle.get("high") is None or candle.get("low") is None:
            continue
        
        is_swing_high = True
        is_swing_low = True
        high_count = 0
        low_count = 0
        total_candles = (lookback * 2) + 1

        # Check if current high is higher than most surrounding candles
        for j in range(i - lookback, i + lookback + 1):
            if j != i and 0 <= j < len(candles) and candles[j]:
                if candles[j]["high"] >= candle["high"]:
                    high_count += 1
        
        # Allow swing high if at least 70% of surrounding candles have lower highs
        if high_count > (total_candles - 1) * 0.3:
            is_swing_high = False

        # Check if current low is lower than most surrounding candles
        for j in range(i - lookback, i + lookback + 1):
            if j != i and 0 <= j < len(candles) and candles[j]:
                if candles[j]["low"] <= candle["low"]:
                    low_count += 1
        
        # Allow swing low if at least 70% of surrounding candles have higher lows
        if low_count > (total_candles - 1) * 0.3:
            is_swing_low = False

        # Add swing high
        if is_swing_high:
            swings.append({
                "type": "high",
                "index": i,
                "price": candle["high"],
                "timestamp": candle["timestamp"],
                "candle": candle,
                "swingType": "micro" if is_micro else "macro"
            })

        # Add swing low
        if is_swing_low:
            swings.append({
                "type": "low",
                "index": i,
                "price": candle["low"],
                "timestamp": candle["timestamp"],
                "candle": candle,
                "swingType": "micro" if is_micro else "macro"
            })

    return swings


def filter_and_validate_swings(swings: List[Dict]) -> List[Dict]:
    """
    Filter swings to ensure alternating pattern (high-low-high-low)
    Remove invalid swings based on invalidation rules
    
    Args:
        swings: Raw swing array
    
    Returns:
        Filtered and validated swings
    """
    if len(swings) == 0:
        return []

    # Sort by index
    swings.sort(key=lambda s: s["index"])

    validated_swings = []
    last_high = None
    last_low = None

    for swing in swings:
        if swing["type"] == "high":
            # Rule: Cannot have consecutive highs - must alternate or invalidate
            if len(validated_swings) > 0 and validated_swings[-1]["type"] == "high":
                # We have two highs in a row - invalidate the previous one
                prev_swing = validated_swings[-1]
                
                # If this high is higher, it invalidates the previous high
                if swing["price"] > prev_swing["price"]:
                    validated_swings.pop()  # Remove previous high
                    last_high = swing
                    validated_swings.append(swing)  # Add new higher high
                else:
                    # This high is lower, so skip it (previous high remains valid)
                    continue
            else:
                # No previous high, or previous was a low - can add this high
                # But check if there's a previous high that should be invalidated
                if last_high and swing["price"] > last_high["price"]:
                    # This high invalidates a previous high that might have been skipped
                    # Find and remove it if it exists in validated swings
                    prev_high_index = next(
                        (idx for idx, s in enumerate(validated_swings)
                         if s["type"] == "high" and s["index"] < swing["index"]),
                        -1
                    )
                    if prev_high_index >= 0:
                        validated_swings.pop(prev_high_index)
                last_high = swing
                validated_swings.append(swing)
        elif swing["type"] == "low":
            # Rule: Cannot have consecutive lows - must alternate or invalidate
            if len(validated_swings) > 0 and validated_swings[-1]["type"] == "low":
                # We have two lows in a row - invalidate the previous one
                prev_swing = validated_swings[-1]
                
                # If this low is lower, it invalidates the previous low
                if swing["price"] < prev_swing["price"]:
                    validated_swings.pop()  # Remove previous low
                    last_low = swing
                    validated_swings.append(swing)  # Add new lower low
                else:
                    # This low is higher, so skip it (previous low remains valid)
                    continue
            else:
                # No previous low, or previous was a high - can add this low
                # But check if there's a previous low that should be invalidated
                if last_low and swing["price"] < last_low["price"]:
                    # This low invalidates a previous low that might have been skipped
                    # Find and remove it if it exists in validated swings
                    prev_low_index = next(
                        (idx for idx, s in enumerate(validated_swings)
                         if s["type"] == "low" and s["index"] < swing["index"]),
                        -1
                    )
                    if prev_low_index >= 0:
                        validated_swings.pop(prev_low_index)
                last_low = swing
                validated_swings.append(swing)

    return validated_swings


def determine_market_structure(validated_swings: List[Dict], is_micro: bool = False) -> List[Dict]:
    """
    Determine market structure (HH, HL, LH, LL for macro or hh, hl, lh, ll for micro)
    
    Args:
        validated_swings: Filtered swings array
        is_micro: If True, use lowercase labels (hh, hl, lh, ll) for micro swings
    
    Returns:
        Swings with structure labels (uppercase for macro, lowercase for micro)
    """
    if len(validated_swings) < 2:
        return validated_swings

    structured_swings = []
    case_modifier = "" if not is_micro else ""  # Will use .lower() for micro

    for i in range(len(validated_swings)):
        swing = validated_swings[i].copy()
        
        if swing["type"] == "high":
            # Find previous high
            prev_high = None
            for j in range(i - 1, -1, -1):
                if validated_swings[j]["type"] == "high":
                    prev_high = validated_swings[j]
                    break
            
            if prev_high:
                if swing["price"] > prev_high["price"]:
                    swing["structure"] = "hh" if is_micro else "HH"  # Higher High
                else:
                    swing["structure"] = "lh" if is_micro else "LH"  # Lower High
            else:
                swing["structure"] = "h" if is_micro else "H"  # First high
        elif swing["type"] == "low":
            # Find previous low
            prev_low = None
            for j in range(i - 1, -1, -1):
                if validated_swings[j]["type"] == "low":
                    prev_low = validated_swings[j]
                    break
            
            if prev_low:
                if swing["price"] > prev_low["price"]:
                    swing["structure"] = "hl" if is_micro else "HL"  # Higher Low
                else:
                    swing["structure"] = "ll" if is_micro else "LL"  # Lower Low
            else:
                swing["structure"] = "l" if is_micro else "L"  # First low
        
        structured_swings.append(swing)

    return structured_swings


def detect_bos_and_choch(structured_swings: List[Dict], chart_data: Dict) -> List[Dict]:
    """
    Detect Break of Structure (BOS) and Change of Character (CHOCH)
    Uses price-based logic with state machine for deterministic, non-repainting detection
    
    Args:
        structured_swings: Swings with structure labels
        chart_data: Chart data with close prices for break detection
    
    Returns:
        Swings with BOS/CHOCH markers
    """
    if len(structured_swings) < 2 or not chart_data or not chart_data.get("close"):
        return structured_swings

    swings_with_bos = [s.copy() for s in structured_swings]
    
    # Structure state machine - persists during detection
    structure_state = {
        "direction": None,        # 'bullish' | 'bearish' | None
        "protectedHigh": None,    # Protected high level (for bearish structure)
        "protectedLow": None      # Protected low level (for bullish structure)
    }

    # Track previous swings for BOS detection
    previous_swing_high = None
    previous_swing_low = None

    # Process swings chronologically
    for i in range(len(swings_with_bos)):
        swing = swings_with_bos[i]
        swing_index = swing["index"]
        
        # Get close price at swing index (use the close of the candle at this swing)
        if swing_index >= len(chart_data["close"]):
            continue
        close_price = chart_data["close"][swing_index]
        if close_price is None:
            continue

        # ⚠️ CHECK CHOCH BEFORE BOS (CHOCH has priority)
        choch_detected = False
        
        if structure_state["direction"] == "bullish" and structure_state["protectedLow"] is not None:
            # Bullish structure: CHOCH occurs when close breaks below protected low
            if close_price < structure_state["protectedLow"]:
                swing["choch"] = True
                choch_detected = True
                
                # Reset structure state on CHOCH
                structure_state["direction"] = None
                structure_state["protectedHigh"] = None
                structure_state["protectedLow"] = None
        elif structure_state["direction"] == "bearish" and structure_state["protectedHigh"] is not None:
            # Bearish structure: CHOCH occurs when close breaks above protected high
            if close_price > structure_state["protectedHigh"]:
                swing["choch"] = True
                choch_detected = True
                
                # Reset structure state on CHOCH
                structure_state["direction"] = None
                structure_state["protectedHigh"] = None
                structure_state["protectedLow"] = None

        # Only check BOS if CHOCH was not detected
        if not choch_detected:
            # BOS Detection - uses price breaks, not pattern matching
            if structure_state["direction"] is None:
                # No structure yet - first BOS defines direction
                # Need to check if price breaks previous swing levels
                if swing["type"] == "high" and previous_swing_high is not None:
                    # Bullish BOS: Close breaks above previous swing high
                    if close_price > previous_swing_high["price"]:
                        swing["bos"] = True
                        structure_state["direction"] = "bullish"
                        # Set protected low to the last HL (if exists) or last low
                        if previous_swing_low is not None:
                            # Find the last HL (higher low) before this swing
                            for j in range(i - 1, -1, -1):
                                if swings_with_bos[j]["type"] == "low" and swings_with_bos[j].get("structure") == "HL":
                                    structure_state["protectedLow"] = swings_with_bos[j]["price"]
                                    break
                            # If no HL found, use last low
                            if structure_state["protectedLow"] is None:
                                structure_state["protectedLow"] = previous_swing_low["price"]
                elif swing["type"] == "low" and previous_swing_low is not None:
                    # Bearish BOS: Close breaks below previous swing low
                    if close_price < previous_swing_low["price"]:
                        swing["bos"] = True
                        structure_state["direction"] = "bearish"
                        # Set protected high to the last LH (if exists) or last high
                        if previous_swing_high is not None:
                            # Find the last LH (lower high) before this swing
                            for j in range(i - 1, -1, -1):
                                if swings_with_bos[j]["type"] == "high" and swings_with_bos[j].get("structure") == "LH":
                                    structure_state["protectedHigh"] = swings_with_bos[j]["price"]
                                    break
                            # If no LH found, use last high
                            if structure_state["protectedHigh"] is None:
                                structure_state["protectedHigh"] = previous_swing_high["price"]
            elif structure_state["direction"] == "bullish":
                # Bullish structure: BOS occurs when close breaks above previous swing high
                if swing["type"] == "high" and previous_swing_high is not None:
                    if close_price > previous_swing_high["price"]:
                        swing["bos"] = True
                        # Update protected low to the last HL
                        if previous_swing_low is not None:
                            for j in range(i - 1, -1, -1):
                                if swings_with_bos[j]["type"] == "low" and swings_with_bos[j].get("structure") == "HL":
                                    structure_state["protectedLow"] = swings_with_bos[j]["price"]
                                    break
            elif structure_state["direction"] == "bearish":
                # Bearish structure: BOS occurs when close breaks below previous swing low
                if swing["type"] == "low" and previous_swing_low is not None:
                    if close_price < previous_swing_low["price"]:
                        swing["bos"] = True
                        # Update protected high to the last LH
                        if previous_swing_high is not None:
                            for j in range(i - 1, -1, -1):
                                if swings_with_bos[j]["type"] == "high" and swings_with_bos[j].get("structure") == "LH":
                                    structure_state["protectedHigh"] = swings_with_bos[j]["price"]
                                    break

        # Update previous swing references AFTER processing
        if swing["type"] == "high":
            previous_swing_high = swing
        elif swing["type"] == "low":
            previous_swing_low = swing

    return swings_with_bos


def detect_swing_structure(
    chart_data: Dict,
    timeframe: str,
    is_higher_tf: bool = False,
    sensitivity_factor: float = 1.0,
    detect_micro: bool = True  # Changed default to True - always detect micro
) -> List[Dict]:
    """
    Detect swing structure with automatic macro/micro differentiation
    
    Macro swings = swings from next higher timeframe (aggregated from current data)
    Micro swings = swings from current timeframe
    
    Args:
        chart_data: Chart data (should be from current timeframe)
        timeframe: Current timeframe (e.g., '1h', '4h', '1d')
        is_higher_tf: Whether this is a higher timeframe (deprecated, auto-detected now)
        sensitivity_factor: Optional sensitivity multiplier (default: 1.0)
        detect_micro: If True, detect micro swings from current TF (default: True)
    
    Returns:
        Complete swing analysis with structure:
        - Macro swings: uppercase (HH, HL, LH, LL) from next higher TF
        - Micro swings: lowercase (hh, hl, lh, ll) from current TF
        
        Each swing is guaranteed to have:
        - "price": float - The swing price (high for swing highs, low for swing lows)
        - "timestamp": Any - The timestamp/date when the swing occurred
        - "type": str - "high" or "low"
        - "index": int - Candle index
        - "swingType": str - "macro" or "micro"
        - "structure": str - Market structure label (HH, HL, LH, LL for macro; hh, hl, lh, ll for micro)
        - Other optional fields: bos, choch, timeframe, isHigherTF, label
    """
    all_swings = []
    
    # Get next higher timeframe for macro swings
    macro_timeframe = get_next_higher_timeframe(timeframe)
    
    # Detect macro swings from next higher timeframe (if available)
    if macro_timeframe:
        # Aggregate current timeframe data to macro timeframe
        # Get index mapping to properly map macro swings back to original candles
        aggregated_macro_data, index_map = aggregate_candles(chart_data, timeframe, macro_timeframe, return_index_map=True)
        
        if aggregated_macro_data and len(aggregated_macro_data.get("x", [])) > 0:
            # Detect swings on aggregated macro timeframe data
            raw_macro_swings = detect_swings(aggregated_macro_data, macro_timeframe, sensitivity_factor, is_micro=False)
            validated_macro_swings = filter_and_validate_swings(raw_macro_swings)
            structured_macro_swings = determine_market_structure(validated_macro_swings, is_micro=False)
            complete_macro_swings = detect_bos_and_choch(structured_macro_swings, aggregated_macro_data)
            
            # Map macro swing indices back to current timeframe indices using the index map
            current_timestamps = chart_data.get("x", [])
            
            # Mark as macro and add to results (structure is uppercase: HH, HL, LH, LL)
            for swing in complete_macro_swings:
                swing_copy = swing.copy()
                swing_copy["timeframe"] = macro_timeframe  # Macro TF
                swing_copy["isHigherTF"] = True  # Macro is always higher TF
                swing_copy["swingType"] = "macro"  # Mark as macro swing
                # Structure is already uppercase (HH, HL, LH, LL) from determine_market_structure
                structure = swing_copy.get("structure", swing_copy["type"].upper())
                swing_copy["label"] = structure  # Keep uppercase for macro
                
                # Map macro swing index (from aggregated data) to original candle indices
                macro_agg_index = swing_copy.get("index")  # Index in aggregated data
                
                if macro_agg_index is not None and macro_agg_index in index_map:
                    # Get the original indices that make up this aggregated candle
                    original_indices = index_map[macro_agg_index]
                    
                    # Use the middle index (or first if only one) as the representative index
                    if len(original_indices) > 0:
                        representative_idx = original_indices[len(original_indices) // 2]  # Middle index
                        swing_copy["index"] = representative_idx
                        
                        # Update timestamp to match the original candle
                        if representative_idx < len(current_timestamps):
                            swing_copy["timestamp"] = current_timestamps[representative_idx]
                        else:
                            # Fallback: use the macro swing's original timestamp
                            pass
                    else:
                        # Fallback: try to find by timestamp
                        macro_timestamp = swing_copy.get("timestamp")
                        if macro_timestamp and current_timestamps:
                            closest_idx = 0
                            min_diff = float('inf')
                            for i, ts in enumerate(current_timestamps):
                                if isinstance(ts, (int, float)) and isinstance(macro_timestamp, (int, float)):
                                    diff = abs(ts - macro_timestamp)
                                elif hasattr(ts, 'timestamp') and hasattr(macro_timestamp, 'timestamp'):
                                    diff = abs(ts.timestamp() - macro_timestamp.timestamp())
                                else:
                                    continue
                                if diff < min_diff:
                                    min_diff = diff
                                    closest_idx = i
                            swing_copy["index"] = closest_idx
                            if closest_idx < len(current_timestamps):
                                swing_copy["timestamp"] = current_timestamps[closest_idx]
                else:
                    # Fallback: try to find by timestamp if index mapping failed
                    macro_timestamp = swing_copy.get("timestamp")
                    if macro_timestamp and current_timestamps:
                        closest_idx = 0
                        min_diff = float('inf')
                        for i, ts in enumerate(current_timestamps):
                            if isinstance(ts, (int, float)) and isinstance(macro_timestamp, (int, float)):
                                diff = abs(ts - macro_timestamp)
                            elif hasattr(ts, 'timestamp') and hasattr(macro_timestamp, 'timestamp'):
                                diff = abs(ts.timestamp() - macro_timestamp.timestamp())
                            else:
                                continue
                            if diff < min_diff:
                                min_diff = diff
                                closest_idx = i
                        swing_copy["index"] = closest_idx
                        if closest_idx < len(current_timestamps):
                            swing_copy["timestamp"] = current_timestamps[closest_idx]
                
                all_swings.append(swing_copy)
    
    # Detect micro swings from current timeframe (always lowercase)
    # BUT exclude micro swings that are at the same location as macro swings
    if detect_micro:
        # Detect swings on current timeframe data
        raw_micro_swings = detect_swings(chart_data, timeframe, sensitivity_factor, is_micro=True)
        validated_micro_swings = filter_and_validate_swings(raw_micro_swings)
        structured_micro_swings = determine_market_structure(validated_micro_swings, is_micro=True)
        complete_micro_swings = detect_bos_and_choch(structured_micro_swings, chart_data)
        
        # Get macro swing indices and timestamps to exclude from micro swings
        # Exclude micro swings that are at the same location OR very close to macro swings
        macro_indices = set()
        macro_timestamps = set()
        for swing in all_swings:
            if swing.get("swingType") == "macro":
                idx = swing.get("index")
                ts = swing.get("timestamp")
                if idx is not None:
                    macro_indices.add(idx)
                if ts is not None:
                    macro_timestamps.add(ts)
        
        # Mark as micro and add to results (structure is lowercase: hh, hl, lh, ll)
        # BUT skip micro swings that are at the same location as macro swings
        for swing in complete_micro_swings:
            micro_index = swing.get("index")
            micro_timestamp = swing.get("timestamp")
            
            # Skip this micro swing if:
            # 1. It's at the exact same index as a macro swing, OR
            # 2. It's at the exact same timestamp as a macro swing
            if micro_index in macro_indices or micro_timestamp in macro_timestamps:
                continue
            
            swing_copy = swing.copy()
            swing_copy["timeframe"] = timeframe  # Current TF
            swing_copy["isHigherTF"] = False  # Micro swings are from current TF
            swing_copy["swingType"] = "micro"  # Mark as micro swing
            # Structure is already lowercase (hh, hl, lh, ll) from determine_market_structure
            structure = swing_copy.get("structure", swing_copy["type"].lower())
            swing_copy["label"] = structure  # Keep lowercase for micro
            all_swings.append(swing_copy)
    
    # Sort all swings by index to maintain chronological order
    all_swings.sort(key=lambda s: s.get("index", 0))
    
    # Normalize swings to ensure price and timestamp are always present
    normalized_swings = []
    for swing in all_swings:
        normalized_swing = swing.copy()
        
        # Ensure price is always present
        if "price" not in normalized_swing or normalized_swing["price"] is None:
            # Fallback: get price from candle if available
            if "candle" in normalized_swing and normalized_swing["candle"]:
                candle = normalized_swing["candle"]
                if normalized_swing["type"] == "high":
                    normalized_swing["price"] = candle.get("high")
                elif normalized_swing["type"] == "low":
                    normalized_swing["price"] = candle.get("low")
            # If still no price, try to get from chart_data
            if ("price" not in normalized_swing or normalized_swing["price"] is None) and "index" in normalized_swing:
                swing_index = normalized_swing["index"]
                if swing_index is not None and swing_index < len(chart_data.get("high", [])):
                    if normalized_swing["type"] == "high":
                        normalized_swing["price"] = chart_data["high"][swing_index]
                    elif normalized_swing["type"] == "low":
                        normalized_swing["price"] = chart_data["low"][swing_index]
        
        # Ensure timestamp is always present
        if "timestamp" not in normalized_swing or normalized_swing["timestamp"] is None:
            # Fallback: get timestamp from chart_data using index
            if "index" in normalized_swing:
                swing_index = normalized_swing["index"]
                if swing_index is not None and swing_index < len(chart_data.get("x", [])):
                    normalized_swing["timestamp"] = chart_data["x"][swing_index]
        
        # Ensure both price and timestamp are present before adding
        if normalized_swing.get("price") is not None and normalized_swing.get("timestamp") is not None:
            normalized_swings.append(normalized_swing)
        else:
            # Log warning if we can't guarantee price/timestamp
            import logging
            logger = logging.getLogger(__name__)
            logger.warning(f"Swing at index {normalized_swing.get('index')} missing price or timestamp, skipping")
    
    return normalized_swings


def detect_multi_timeframe_swings(
    chart_data: Dict,
    base_timeframe: str,
    timeframes: Optional[List[str]] = None,
    options: Optional[Dict] = None
) -> Dict[str, List[Dict]]:
    """
    Detect swings for multiple timeframes simultaneously
    Aggregates lower timeframe data and detects swings for each timeframe
    
    Args:
        chart_data: Base chart data (should be lowest timeframe)
        base_timeframe: Base timeframe of chart_data (e.g., '1m', '5m')
        timeframes: Array of timeframes to detect (e.g., ['1h', '4h', '1d'])
        options: Options dictionary
            - sensitivityFactor: Sensitivity multiplier (default: 1.0)
    
    Returns:
        Dictionary with timeframe keys and swing arrays as values
    """
    if timeframes is None:
        timeframes = []
    if options is None:
        options = {}
    
    sensitivity_factor = options.get("sensitivityFactor", 1.0)
    result = {}

    # Detect swings for base timeframe
    result[base_timeframe] = detect_swing_structure(chart_data, base_timeframe, False, sensitivity_factor)

    # Detect swings for each requested higher timeframe
    for tf in timeframes:
        # Aggregate candles to target timeframe (don't need index map here)
        aggregated_data = aggregate_candles(chart_data, base_timeframe, tf, return_index_map=False)
        
        # Determine if this is a higher timeframe
        base_minutes = TIMEFRAME_TO_MINUTES.get(base_timeframe, 1)
        target_minutes = TIMEFRAME_TO_MINUTES.get(tf, 60)
        is_higher_tf = target_minutes > base_minutes

        # Detect swings on aggregated data
        result[tf] = detect_swing_structure(aggregated_data, tf, is_higher_tf, sensitivity_factor)

    return result

