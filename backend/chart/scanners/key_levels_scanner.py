"""
Key Levels Detection Algorithm
Identifies immediate support/resistance and structural highs/lows using swing detection and consolidation zones

Returns:
- immediateResistance: Areas where market tested and is failing to break above
- immediateSupport: Areas where market tested and is failing to break below
- structuralHigh: Macro swing highs
- structuralLow: Macro swing lows
"""

from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
import logging

from backend.chart.scanners.swing_scanner_legacy import detect_swing_structure
from backend.chart.scanners.range_scanner import calculate_consolidation_zones, ConsolidationConfig

logger = logging.getLogger(__name__)


@dataclass
class KeyLevel:
    """Represents a key price level"""
    price: float
    index: int
    timestamp: Any
    strength: float = 1.0  # Strength/confidence score (0.0 to 1.0)
    touches: int = 1  # Number of times price has tested this level
    level_type: str = ""  # 'resistance', 'support', 'structural_high', 'structural_low'
    source: str = ""  # 'swing', 'consolidation', 'recent_test'
    label: str = ""  # Human-readable label: 'Support', 'Resistance', 'Support-Resistance', 'Resistance-Support'


@dataclass
class KeyLevelsConfig:
    """Configuration for Key Levels Detection"""
    timeframe: str = "1h"
    lookback_period: int = 50  # Bars to look back for immediate levels
    consolidation_lookback: int = 20  # Bars to look back for consolidation zones
    min_touches: int = 2  # Minimum touches to consider a level significant
    price_tolerance: float = 0.002  # 0.2% tolerance for level matching
    structural_swing_sensitivity: float = 1.0  # Sensitivity for structural swings
    consolidation_distance_pct: float = 0.005  # 0.5% - distance threshold for consolidating nearby levels
    invalidate_broken_levels: bool = True  # Remove levels that are broken by price action
    respect_bounce_bars: int = 3  # Bars to look ahead for bounce after touch
    respect_min_bounce_pct: float = 0.001  # 0.1% minimum bounce to count as respect
    strength_decay_enabled: bool = True  # Enable strength decay for old levels
    strength_decay_period: int = 20  # Bars after which decay starts
    strength_decay_rate: float = 0.05  # Strength reduction per decay period
    min_strength_threshold: float = 0.2  # Minimum strength to keep a level


def find_immediate_resistance(
    chart_data: Dict[str, Any],
    current_index: int,
    lookback: int,
    price_tolerance: float
) -> List[KeyLevel]:
    """
    Find immediate resistance levels (areas where market tested and failed to break above)
    
    Args:
        chart_data: Chart data with OHLC arrays
        current_index: Current bar index
        lookback: Number of bars to look back
        price_tolerance: Price tolerance for level matching
    
    Returns:
        List of resistance levels
    """
    if not chart_data or not chart_data.get("high") or not chart_data.get("close"):
        return []
    
    highs = chart_data["high"]
    closes = chart_data["close"]
    timestamps = chart_data.get("x", [])
    current_price = closes[current_index] if current_index < len(closes) else closes[-1]
    
    # Look back for recent highs that haven't been broken
    start_idx = max(0, current_index - lookback)
    resistance_levels = []
    tested_levels = {}  # price_key -> (price, index, timestamp, touches)
    
    # Find all significant highs in the lookback period
    for i in range(start_idx, current_index + 1):
        if i >= len(highs):
            continue
        
        test_high = highs[i]
        
        # Check if this high is still valid (not broken by subsequent closes)
        is_broken = False
        if i < current_index:
            # Check if any subsequent bar closed above this high
            for j in range(i + 1, current_index + 1):
                if j < len(closes) and closes[j] > test_high:
                    is_broken = True
                    break
        
        # If not broken and above current price, it's a potential resistance
        if not is_broken and test_high > current_price:
            # Group similar price levels together
            level_key = round(test_high / (current_price * price_tolerance)) * (current_price * price_tolerance)
            
            if level_key not in tested_levels:
                tested_levels[level_key] = {
                    "price": test_high,
                    "index": i,
                    "timestamp": timestamps[i] if i < len(timestamps) else None,
                    "touches": 1
                }
            else:
                # Update if this is a higher high at similar level
                if test_high > tested_levels[level_key]["price"]:
                    tested_levels[level_key]["price"] = test_high
                    tested_levels[level_key]["index"] = i
                    tested_levels[level_key]["timestamp"] = timestamps[i] if i < len(timestamps) else None
                tested_levels[level_key]["touches"] += 1
    
    # Convert to KeyLevel objects
    for level_data in tested_levels.values():
        resistance_levels.append(KeyLevel(
            price=level_data["price"],
            index=level_data["index"],
            timestamp=level_data["timestamp"],
            strength=min(1.0, 0.5 + level_data["touches"] * 0.15),  # More touches = stronger
            touches=level_data["touches"],
            level_type="resistance",
            source="recent_test",
            label="Resistance"
        ))
    
    # Sort by price (ascending - closest resistance first)
    resistance_levels.sort(key=lambda x: x.price)
    
    return resistance_levels


def find_immediate_support(
    chart_data: Dict[str, Any],
    current_index: int,
    lookback: int,
    price_tolerance: float
) -> List[KeyLevel]:
    """
    Find immediate support levels (areas where market tested and failed to break below)
    
    Args:
        chart_data: Chart data with OHLC arrays
        current_index: Current bar index
        lookback: Number of bars to look back
        price_tolerance: Price tolerance for level matching
    
    Returns:
        List of support levels
    """
    if not chart_data or not chart_data.get("low") or not chart_data.get("close"):
        return []
    
    lows = chart_data["low"]
    closes = chart_data["close"]
    timestamps = chart_data.get("x", [])
    current_price = closes[current_index] if current_index < len(closes) else closes[-1]
    
    # Look back for recent lows that haven't been broken
    start_idx = max(0, current_index - lookback)
    support_levels = []
    tested_levels = {}  # price_key -> (price, index, timestamp, touches)
    
    # Find all significant lows in the lookback period
    for i in range(start_idx, current_index + 1):
        if i >= len(lows):
            continue
        
        test_low = lows[i]
        
        # Check if this low is still valid (not broken by subsequent closes)
        is_broken = False
        if i < current_index:
            # Check if any subsequent bar closed below this low
            for j in range(i + 1, current_index + 1):
                if j < len(closes) and closes[j] < test_low:
                    is_broken = True
                    break
        
        # If not broken and below current price, it's a potential support
        if not is_broken and test_low < current_price:
            # Group similar price levels together
            level_key = round(test_low / (current_price * price_tolerance)) * (current_price * price_tolerance)
            
            if level_key not in tested_levels:
                tested_levels[level_key] = {
                    "price": test_low,
                    "index": i,
                    "timestamp": timestamps[i] if i < len(timestamps) else None,
                    "touches": 1
                }
            else:
                # Update if this is a lower low at similar level
                if test_low < tested_levels[level_key]["price"]:
                    tested_levels[level_key]["price"] = test_low
                    tested_levels[level_key]["index"] = i
                    tested_levels[level_key]["timestamp"] = timestamps[i] if i < len(timestamps) else None
                tested_levels[level_key]["touches"] += 1
    
    # Convert to KeyLevel objects
    for level_data in tested_levels.values():
        support_levels.append(KeyLevel(
            price=level_data["price"],
            index=level_data["index"],
            timestamp=level_data["timestamp"],
            strength=min(1.0, 0.5 + level_data["touches"] * 0.15),  # More touches = stronger
            touches=level_data["touches"],
            level_type="support",
            source="recent_test",
            label="Support"
        ))
    
    # Sort by price (descending - closest support first)
    support_levels.sort(key=lambda x: x.price, reverse=True)
    
    return support_levels


def get_structural_levels(
    chart_data: Dict[str, Any],
    timeframe: str,
    sensitivity: float = 1.0
) -> Tuple[List[KeyLevel], List[KeyLevel]]:
    """
    Get structural highs and lows from macro swing detection
    
    Args:
        chart_data: Chart data with OHLC arrays
        timeframe: Timeframe for swing detection
        sensitivity: Sensitivity factor for swing detection
    
    Returns:
        Tuple of (structural_highs, structural_lows)
    """
    if not chart_data or not chart_data.get("high") or not chart_data.get("low"):
        return [], []
    
    # Detect macro swings (structural levels)
    swings = detect_swing_structure(
        chart_data,
        timeframe=timeframe,
        sensitivity_factor=sensitivity,
        detect_micro=False  # Only macro swings for structural levels
    )
    
    timestamps = chart_data.get("x", [])
    structural_highs = []
    structural_lows = []
    
    for swing in swings:
        if swing.get("type") == "high" and swing.get("swingType") == "macro":
            structural_highs.append(KeyLevel(
                price=swing["price"],
                index=swing["index"],
                timestamp=swing.get("timestamp"),
                strength=0.9,  # Structural levels are strong
                touches=1,
                level_type="structural_high",
                source="swing",
                label="Resistance"
            ))
        elif swing.get("type") == "low" and swing.get("swingType") == "macro":
            structural_lows.append(KeyLevel(
                price=swing["price"],
                index=swing["index"],
                timestamp=swing.get("timestamp"),
                strength=0.9,  # Structural levels are strong
                touches=1,
                level_type="structural_low",
                source="swing",
                label="Support"
            ))
    
    # Sort structural highs by price (ascending)
    structural_highs.sort(key=lambda x: x.price)
    # Sort structural lows by price (descending)
    structural_lows.sort(key=lambda x: x.price, reverse=True)
    
    return structural_highs, structural_lows


def enhance_with_consolidation_zones(
    resistance_levels: List[KeyLevel],
    support_levels: List[KeyLevel],
    chart_data: Dict[str, Any],
    current_index: int,
    price_tolerance: float
) -> Tuple[List[KeyLevel], List[KeyLevel]]:
    """
    Enhance immediate levels with consolidation zone boundaries
    
    Args:
        resistance_levels: Existing resistance levels
        support_levels: Existing support levels
        chart_data: Chart data
        current_index: Current bar index
        price_tolerance: Price tolerance for matching
    
    Returns:
        Enhanced (resistance_levels, support_levels)
    """
    # Get consolidation zones
    consolidation_config = ConsolidationConfig(
        loopback_period=10,
        min_consolidation_length=5,
        max_bars_back=200
    )
    
    try:
        zones_data = calculate_consolidation_zones(chart_data, consolidation_config)
        zones = zones_data.get("zones", [])
        
        # Only consider recent zones (within lookback)
        lookback = 50
        start_idx = max(0, current_index - lookback)
        
        for zone in zones:
            zone_start = zone.get("startIndex", 0)
            zone_end = zone.get("endIndex", 0)
            zone_high = zone.get("high")
            zone_low = zone.get("low")
            
            # Only consider zones that are recent or still active
            if zone_end >= start_idx and zone_high and zone_low:
                current_price = chart_data.get("close", [0])[current_index] if current_index < len(chart_data.get("close", [])) else chart_data.get("close", [0])[-1]
                
                # Add zone high as resistance if above current price
                if zone_high > current_price:
                    # Check if we already have a similar level
                    existing = False
                    for res in resistance_levels:
                        if abs(res.price - zone_high) / zone_high < price_tolerance:
                            existing = True
                            # Increase strength if found
                            res.strength = min(1.0, res.strength + 0.2)
                            res.touches += 1
                            res.source = "consolidation"
                            break
                    
                    if not existing:
                        resistance_levels.append(KeyLevel(
                            price=zone_high,
                            index=zone_end,
                            timestamp=chart_data.get("x", [None])[zone_end] if zone_end < len(chart_data.get("x", [])) else None,
                            strength=0.7,
                            touches=1,
                            level_type="resistance",
                            source="consolidation",
                            label="Resistance"
                        ))
                
                # Add zone low as support if below current price
                if zone_low < current_price:
                    # Check if we already have a similar level
                    existing = False
                    for sup in support_levels:
                        if abs(sup.price - zone_low) / zone_low < price_tolerance:
                            existing = True
                            # Increase strength if found
                            sup.strength = min(1.0, sup.strength + 0.2)
                            sup.touches += 1
                            sup.source = "consolidation"
                            break
                    
                    if not existing:
                        support_levels.append(KeyLevel(
                            price=zone_low,
                            index=zone_end,
                            timestamp=chart_data.get("x", [None])[zone_end] if zone_end < len(chart_data.get("x", [])) else None,
                            strength=0.7,
                            touches=1,
                            level_type="support",
                            source="consolidation",
                            label="Support"
                        ))
    except Exception as e:
        logger.warning(f"Error enhancing with consolidation zones: {e}")
    
    # Re-sort after adding consolidation levels
    resistance_levels.sort(key=lambda x: x.price)
    support_levels.sort(key=lambda x: x.price, reverse=True)
    
    return resistance_levels, support_levels


def consolidate_nearby_levels(
    levels: List[KeyLevel],
    current_price: float,
    distance_threshold_pct: float
) -> List[KeyLevel]:
    """
    Consolidate levels that are too close to each other by averaging them
    
    Args:
        levels: List of KeyLevel objects to consolidate
        current_price: Current price (for percentage calculation)
        distance_threshold_pct: Percentage threshold for considering levels "too close" (e.g., 0.005 = 0.5%)
    
    Returns:
        Consolidated list of KeyLevel objects
    """
    if not levels or len(levels) == 0:
        return []
    
    # Sort levels by price
    sorted_levels = sorted(levels, key=lambda x: x.price)
    consolidated = []
    used_indices = set()
    
    for i, level in enumerate(sorted_levels):
        if i in used_indices:
            continue
        
        # Find all levels within the distance threshold
        nearby_levels = [level]
        nearby_indices = [i]
        
        for j in range(i + 1, len(sorted_levels)):
            if j in used_indices:
                continue
            
            other_level = sorted_levels[j]
            # Calculate distance as percentage of current price
            price_diff = abs(level.price - other_level.price)
            distance_pct = price_diff / current_price if current_price > 0 else 0
            
            if distance_pct <= distance_threshold_pct:
                nearby_levels.append(other_level)
                nearby_indices.append(j)
        
        # Mark all nearby levels as used
        used_indices.update(nearby_indices)
        
        # If only one level, keep it as is
        if len(nearby_levels) == 1:
            consolidated.append(level)
        else:
            # Average the nearby levels
            avg_price = sum(l.price for l in nearby_levels) / len(nearby_levels)
            
            # Use maximum strength (strongest level wins)
            max_strength = max(l.strength for l in nearby_levels)
            
            # Sum touches (all touches count)
            total_touches = sum(l.touches for l in nearby_levels)
            
            # Use most recent index and timestamp
            most_recent = max(nearby_levels, key=lambda x: x.index)
            
            # Combine sources
            sources = list(set(l.source for l in nearby_levels))
            combined_source = ", ".join(sources) if len(sources) > 1 else sources[0] if sources else ""
            
            # Create consolidated level
            # Use label from first level or generate based on level type
            consolidated_label = nearby_levels[0].label if nearby_levels[0].label else generate_key_level_label(level.level_type)
            consolidated_level = KeyLevel(
                price=avg_price,
                index=most_recent.index,
                timestamp=most_recent.timestamp,
                strength=min(1.0, max_strength),  # Cap at 1.0
                touches=total_touches,
                level_type=level.level_type,  # Keep original type
                source=combined_source,
                label=consolidated_label
            )
            consolidated.append(consolidated_level)
    
    return consolidated


def check_level_role_reversal(
    level: KeyLevel,
    chart_data: Dict[str, Any],
    current_index: int,
    price_tolerance: float
) -> Tuple[bool, Optional[str], int]:
    """
    Check if a level has been broken and if it has undergone a role reversal
    
    Args:
        level: KeyLevel to check
        chart_data: Chart data with OHLC arrays
        current_index: Current bar index
        price_tolerance: Price tolerance for break detection
    
    Returns:
        Tuple of (is_broken, new_role_type, break_index)
        - is_broken: True if level was broken
        - new_role_type: New role type if role reversal occurred (None if just broken)
        - break_index: Index where break occurred (-1 if not broken)
    """
    if level.index >= current_index:
        return False, None, -1  # Level is at or after current bar, can't be broken yet
    
    closes = chart_data.get("close", [])
    highs = chart_data.get("high", [])
    lows = chart_data.get("low", [])
    
    if not closes or level.index >= len(closes):
        return False, None, -1
    
    break_index = -1
    is_broken = False
    
    # Check subsequent bars after level was created for break
    for i in range(level.index + 1, min(current_index + 1, len(closes))):
        if level.level_type in ["resistance", "structural_high"]:
            # Resistance is broken if price closes above it
            if closes[i] > level.price * (1 + price_tolerance):
                is_broken = True
                break_index = i
                break
        elif level.level_type in ["support", "structural_low"]:
            # Support is broken if price closes below it
            if closes[i] < level.price * (1 - price_tolerance):
                is_broken = True
                break_index = i
                break
    
    if not is_broken:
        return False, None, -1
    
    # Check for role reversal after break
    # Look for price testing the level from the opposite side
    new_role_type = None
    
    if break_index > 0 and break_index < len(closes):
        # Check if price later tests the level from the opposite side
        for i in range(break_index + 1, min(current_index + 1, len(closes))):
            if level.level_type in ["resistance", "structural_high"]:
                # Former resistance broken above, check if price tests from below (becomes support)
                if i < len(lows) and lows[i] <= level.price * (1 + price_tolerance):
                    # Price tested from below - role reversal to support
                    if level.level_type == "resistance":
                        new_role_type = "support"
                    elif level.level_type == "structural_high":
                        new_role_type = "structural_low"
                    break
            elif level.level_type in ["support", "structural_low"]:
                # Former support broken below, check if price tests from above (becomes resistance)
                if i < len(highs) and highs[i] >= level.price * (1 - price_tolerance):
                    # Price tested from above - role reversal to resistance
                    if level.level_type == "support":
                        new_role_type = "resistance"
                    elif level.level_type == "structural_low":
                        new_role_type = "structural_high"
                    break
    
    return is_broken, new_role_type, break_index


def check_level_respect(
    level: KeyLevel,
    chart_data: Dict[str, Any],
    current_index: int,
    bounce_bars: int,
    min_bounce_pct: float,
    price_tolerance: float
) -> Tuple[bool, float]:
    """
    Check if a level shows respect (touch followed by bounce)
    Works for both original role and role-reversed levels
    
    Args:
        level: KeyLevel to check
        chart_data: Chart data with OHLC arrays
        current_index: Current bar index
        bounce_bars: Number of bars to look ahead for bounce
        min_bounce_pct: Minimum bounce percentage to count as respect
        price_tolerance: Price tolerance for touch detection
    
    Returns:
        Tuple of (has_respect, respect_strength_multiplier)
    """
    if level.index >= current_index:
        return False, 1.0  # Level is at or after current bar, can't have respect yet
    
    closes = chart_data.get("close", [])
    highs = chart_data.get("high", [])
    lows = chart_data.get("low", [])
    
    if not closes or level.index >= len(closes):
        return False, 1.0
    
    # Check if level was touched (from the appropriate side based on current role)
    touched = False
    touch_index = -1
    
    for i in range(level.index, min(current_index + 1, len(closes))):
        if level.level_type in ["resistance", "structural_high"]:
            # Resistance touched if high reaches the level
            if i < len(highs) and highs[i] >= level.price * (1 - price_tolerance):
                touched = True
                touch_index = i
                break
        elif level.level_type in ["support", "structural_low"]:
            # Support touched if low reaches the level
            if i < len(lows) and lows[i] <= level.price * (1 + price_tolerance):
                touched = True
                touch_index = i
                break
    
    if not touched:
        return False, 1.0  # Never touched, no respect to evaluate
    
    # Check for bounce after touch
    if touch_index < 0 or touch_index >= len(closes):
        return False, 1.0
    
    # Look ahead for bounce
    bounce_detected = False
    bounce_strength = 0.0
    
    for i in range(touch_index + 1, min(touch_index + bounce_bars + 1, len(closes), current_index + 1)):
        if level.level_type in ["resistance", "structural_high"]:
            # Bounce means price moves down after touching resistance
            if i < len(closes):
                bounce_pct = (level.price - closes[i]) / level.price
                if bounce_pct >= min_bounce_pct:
                    bounce_detected = True
                    bounce_strength = max(bounce_strength, bounce_pct)
        elif level.level_type in ["support", "structural_low"]:
            # Bounce means price moves up after touching support
            if i < len(closes):
                bounce_pct = (closes[i] - level.price) / level.price
                if bounce_pct >= min_bounce_pct:
                    bounce_detected = True
                    bounce_strength = max(bounce_strength, bounce_pct)
    
    if bounce_detected:
        # Stronger bounce = higher multiplier (capped at 1.5x)
        respect_multiplier = min(1.5, 1.0 + bounce_strength * 5.0)
        return True, respect_multiplier
    else:
        # No bounce = reduce strength
        return False, 0.7  # Reduce strength by 30% if no bounce


def apply_strength_decay(
    level: KeyLevel,
    current_index: int,
    decay_period: int,
    decay_rate: float
) -> float:
    """
    Apply strength decay for levels that haven't been tested recently
    
    Args:
        level: KeyLevel to apply decay to
        current_index: Current bar index
        decay_period: Bars after which decay starts
        decay_rate: Strength reduction per decay period
    
    Returns:
        Adjusted strength value
    """
    bars_since_level = current_index - level.index
    
    if bars_since_level <= decay_period:
        return level.strength  # No decay yet
    
    # Calculate number of decay periods
    decay_periods = (bars_since_level - decay_period) // decay_period
    
    # Apply decay
    decayed_strength = level.strength * (1.0 - decay_rate) ** decay_periods
    
    return max(0.0, decayed_strength)


def validate_and_adjust_levels(
    levels: List[KeyLevel],
    chart_data: Dict[str, Any],
    current_index: int,
    config: KeyLevelsConfig
) -> List[KeyLevel]:
    """
    Validate levels by checking for breaks, role reversals, respect, and applying decay
    
    Args:
        levels: List of KeyLevel objects to validate
        chart_data: Chart data with OHLC arrays
        current_index: Current bar index
        config: KeyLevelsConfig with validation settings
    
    Returns:
        Validated and adjusted list of KeyLevel objects
    """
    validated_levels = []
    
    for level in levels:
        # 1. Check for role reversal (broken level that becomes opposite role)
        is_broken, new_role_type, break_index = check_level_role_reversal(
            level,
            chart_data,
            current_index,
            config.price_tolerance
        )
        
        # Store original level type for label generation
        original_level_type = level.level_type
        
        # Handle role reversal or broken level
        if is_broken:
            if new_role_type is not None:
                # Role reversal occurred - update level type and adjust strength
                # Role-reversed levels get slightly reduced strength (0.85x) to reflect new role
                # but keep historical touches
                adjusted_strength = level.strength * 0.85
                updated_level_type = new_role_type
                
                # Update source to indicate role reversal
                updated_source = f"{level.source} (reversed)" if level.source else "reversed"
                
                # Generate label for role-reversed level
                updated_label = generate_key_level_label(
                    updated_level_type,
                    original_level_type=original_level_type,
                    is_role_reversed=True
                )
            else:
                # Broken but no role reversal - remove if invalidate_broken_levels is True
                if config.invalidate_broken_levels:
                    continue  # Skip broken levels without role reversal
                else:
                    # Keep but reduce strength significantly
                    adjusted_strength = level.strength * 0.5
                    updated_level_type = level.level_type
                    updated_source = level.source
                    updated_label = level.label if level.label else generate_key_level_label(level.level_type)
        else:
            # Not broken - keep original role
            adjusted_strength = level.strength
            updated_level_type = level.level_type
            updated_source = level.source
            updated_label = level.label if level.label else generate_key_level_label(level.level_type)
        
        # 2. Check for respect and adjust strength (works for both original and role-reversed levels)
        has_respect, respect_multiplier = check_level_respect(
            KeyLevel(
                price=level.price,
                index=level.index,
                timestamp=level.timestamp,
                strength=adjusted_strength,
                touches=level.touches,
                level_type=updated_level_type,  # Use updated role for respect check
                source=updated_source,
                label=updated_label
            ),
            chart_data,
            current_index,
            config.respect_bounce_bars,
            config.respect_min_bounce_pct,
            config.price_tolerance
        )
        
        # Adjust strength based on respect
        adjusted_strength = adjusted_strength * respect_multiplier
        
        # 3. Apply decay if enabled
        if config.strength_decay_enabled:
            adjusted_strength = apply_strength_decay(
                KeyLevel(
                    price=level.price,
                    index=level.index,
                    timestamp=level.timestamp,
                    strength=adjusted_strength,
                    touches=level.touches,
                    level_type=updated_level_type,
                    source=updated_source,
                    label=updated_label
                ),
                current_index,
                config.strength_decay_period,
                config.strength_decay_rate
            )
        
        # 4. Filter by minimum strength
        if adjusted_strength < config.min_strength_threshold:
            continue  # Skip levels below minimum strength
        
        # Create adjusted level with updated role if reversed
        validated_level = KeyLevel(
            price=level.price,
            index=level.index,
            timestamp=level.timestamp,
            strength=min(1.0, adjusted_strength),  # Cap at 1.0
            touches=level.touches,  # Keep historical touches
            level_type=updated_level_type,  # Use updated role
            source=updated_source,
            label=updated_label
        )
        
        validated_levels.append(validated_level)
    
    return validated_levels


def generate_key_level_label(
    level_type: str,
    original_level_type: Optional[str] = None,
    is_role_reversed: bool = False
) -> str:
    """
    Generate a human-readable label for a key level
    
    Args:
        level_type: Current level type ('resistance', 'support', 'structural_high', 'structural_low')
        original_level_type: Original level type before role reversal (if applicable)
        is_role_reversed: Whether this level has undergone a role reversal
    
    Returns:
        Label string: 'Support', 'Resistance', 'Support-Resistance', 'Resistance-Support'
    """
    if is_role_reversed and original_level_type:
        # Role reversal occurred
        if original_level_type in ["resistance", "structural_high"]:
            # Resistance turned into Support
            return "Resistance-Support"
        elif original_level_type in ["support", "structural_low"]:
            # Support turned into Resistance
            return "Support-Resistance"
    
    # No role reversal - use current level type
    if level_type in ["resistance", "structural_high"]:
        return "Resistance"
    elif level_type in ["support", "structural_low"]:
        return "Support"
    else:
        # Fallback
        return level_type.title() if level_type else "Unknown"


def key_level_to_dict(level: KeyLevel) -> Dict[str, Any]:
    """Convert KeyLevel to dictionary"""
    return {
        "price": level.price,
        "index": level.index,
        "timestamp": level.timestamp,
        "strength": level.strength,
        "touches": level.touches,
        "levelType": level.level_type,
        "source": level.source,
        "label": level.label if level.label else generate_key_level_label(level.level_type)
    }


def detect_key_levels(
    chart_data: Dict[str, Any],
    config: Optional[KeyLevelsConfig] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Detect key price levels (immediate support/resistance and structural highs/lows)
    
    Args:
        chart_data: Chart data with x, open, high, low, close arrays
        config: KeyLevelsConfig object (optional)
        **kwargs: Override config values
    
    Returns:
        Dictionary with keyLevels containing immediateResistance, immediateSupport,
        structuralHigh, and structuralLow arrays
    """
    if config is None:
        config = KeyLevelsConfig()
    
    # Allow kwargs to override config
    for key, value in kwargs.items():
        if hasattr(config, key):
            setattr(config, key, value)
    
    if not chart_data or not chart_data.get("close"):
        return {
            "keyLevels": {
                "immediateResistance": [],
                "immediateSupport": [],
                "structuralHigh": [],
                "structuralLow": []
            }
        }
    
    # Get current index (last bar)
    current_index = len(chart_data["close"]) - 1
    
    # 1. Get structural levels (macro swings)
    structural_highs, structural_lows = get_structural_levels(
        chart_data,
        config.timeframe,
        config.structural_swing_sensitivity
    )
    
    # 2. Find immediate resistance levels
    immediate_resistance = find_immediate_resistance(
        chart_data,
        current_index,
        config.lookback_period,
        config.price_tolerance
    )
    
    # 3. Find immediate support levels
    immediate_support = find_immediate_support(
        chart_data,
        current_index,
        config.lookback_period,
        config.price_tolerance
    )
    
    # 4. Enhance with consolidation zones
    immediate_resistance, immediate_support = enhance_with_consolidation_zones(
        immediate_resistance,
        immediate_support,
        chart_data,
        current_index,
        config.price_tolerance
    )
    
    # Filter by minimum touches if specified
    if config.min_touches > 1:
        immediate_resistance = [r for r in immediate_resistance if r.touches >= config.min_touches]
        immediate_support = [s for s in immediate_support if s.touches >= config.min_touches]
    
    # Get current price for consolidation distance calculation
    current_price = chart_data["close"][current_index] if current_index < len(chart_data["close"]) else chart_data["close"][-1]
    
    # Consolidate nearby levels to avoid clutter
    immediate_resistance = consolidate_nearby_levels(
        immediate_resistance,
        current_price,
        config.consolidation_distance_pct
    )
    immediate_support = consolidate_nearby_levels(
        immediate_support,
        current_price,
        config.consolidation_distance_pct
    )
    structural_highs = consolidate_nearby_levels(
        structural_highs,
        current_price,
        config.consolidation_distance_pct
    )
    structural_lows = consolidate_nearby_levels(
        structural_lows,
        current_price,
        config.consolidation_distance_pct
    )
    
    # Validate levels: check for breaks, respect, and apply decay
    immediate_resistance = validate_and_adjust_levels(
        immediate_resistance,
        chart_data,
        current_index,
        config
    )
    immediate_support = validate_and_adjust_levels(
        immediate_support,
        chart_data,
        current_index,
        config
    )
    structural_highs = validate_and_adjust_levels(
        structural_highs,
        chart_data,
        current_index,
        config
    )
    structural_lows = validate_and_adjust_levels(
        structural_lows,
        chart_data,
        current_index,
        config
    )
    
    # Re-categorize all levels after validation (role reversals may have changed types)
    # Combine all levels and re-categorize by current level_type
    all_levels = immediate_resistance + immediate_support + structural_highs + structural_lows
    
    # Re-categorize based on current level_type (after role reversals)
    recategorized_resistance = []
    recategorized_support = []
    recategorized_structural_highs = []
    recategorized_structural_lows = []
    
    for level in all_levels:
        if level.level_type == "resistance":
            recategorized_resistance.append(level)
        elif level.level_type == "support":
            recategorized_support.append(level)
        elif level.level_type == "structural_high":
            recategorized_structural_highs.append(level)
        elif level.level_type == "structural_low":
            recategorized_structural_lows.append(level)
    
    # Sort by price (resistance ascending, support descending)
    recategorized_resistance.sort(key=lambda x: x.price)
    recategorized_support.sort(key=lambda x: x.price, reverse=True)
    recategorized_structural_highs.sort(key=lambda x: x.price)
    recategorized_structural_lows.sort(key=lambda x: x.price, reverse=True)
    
    # Limit to top N levels (closest to current price)
    # Keep top 5 resistance and top 5 support
    immediate_resistance = recategorized_resistance[:5]
    immediate_support = recategorized_support[:5]
    
    # Keep top 10 structural highs and lows
    structural_highs = recategorized_structural_highs[:10]
    structural_lows = recategorized_structural_lows[:10]
    
    return {
        "keyLevels": {
            "immediateResistance": [key_level_to_dict(level) for level in immediate_resistance],
            "immediateSupport": [key_level_to_dict(level) for level in immediate_support],
            "structuralHigh": [key_level_to_dict(level) for level in structural_highs],
            "structuralLow": [key_level_to_dict(level) for level in structural_lows]
        }
    }

