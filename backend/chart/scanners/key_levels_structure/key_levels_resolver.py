"""
Key Levels Resolver

Migrated from key_levels_scanner.py - Complete key level detection with:
- Immediate support/resistance detection
- Structural highs/lows from swing points
- Consolidation zone enhancement
- Level consolidation (merging nearby levels)
- Role reversal detection (support becomes resistance and vice versa)
- Strength decay for aging levels
- Touch counting and respect validation

Uses swing points from universal_structure.swing_scanner ONLY.
No external ATR - all calculations are internal.

Version: 2.0 (Full migration from key_levels_scanner)
"""

from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


# ============================================================================
# DATA CLASSES
# ============================================================================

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
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "price": self.price,
            "index": self.index,
            "timestamp": self.timestamp,
            "strength": self.strength,
            "touches": self.touches,
            "levelType": self.level_type,
            "source": self.source,
            "label": self.label if self.label else generate_key_level_label(self.level_type)
        }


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


# ============================================================================
# SCORING SYSTEM
# ============================================================================

def calculate_key_level_strength(
    touches: int,
    level_type: str,
    current_index: int,
    level_index: int,
    current_price: float,
    level_price: float,
    config: KeyLevelsConfig
) -> float:
    """
    Calculate key level strength based on multiple factors.

    Args:
        touches: Number of times the level has been touched
        level_type: Type of level ('resistance', 'support', 'structural_high', 'structural_low')
        current_index: Current bar index
        level_index: Index where level was last touched
        current_price: Current price
        level_price: Level price
        config: Configuration object

    Returns:
        Strength score between 0.0 and 1.0
    """
    if touches <= 0:
        return 0.0

    # Base score from touches (diminishing returns)
    # Formula: base + (touches / (touches + k)) where k=2 for diminishing returns
    touch_score = touches / (touches + 2.0)  # Max ~0.8 at high touch counts

    # Recency bonus (more recent levels are stronger)
    bars_since_touch = current_index - level_index
    recency_factor = max(0.1, 1.0 - (bars_since_touch / 50.0))  # Decay over 50 bars

    # Time decay for old levels
    if config.strength_decay_enabled and bars_since_touch > config.strength_decay_period:
        decay_periods = (bars_since_touch - config.strength_decay_period) / config.strength_decay_period
        decay_factor = max(0.3, 1.0 - (decay_periods * config.strength_decay_rate))
    else:
        decay_factor = 1.0

    # Proximity bonus (levels closer to current price are more relevant)
    price_distance_pct = abs(level_price - current_price) / current_price
    proximity_factor = max(0.5, 1.0 - (price_distance_pct / 0.05))  # Bonus within 5% of current price

    # Level type bonus
    type_bonus = 1.0
    if 'structural' in level_type:
        type_bonus = 1.2  # Structural levels are stronger
    elif level_type in ['resistance', 'support']:
        type_bonus = 1.0  # Standard levels

    # Calculate final strength
    strength = touch_score * recency_factor * decay_factor * proximity_factor * type_bonus

    # Ensure minimum strength threshold
    strength = max(config.min_strength_threshold, strength)

    # Cap at 1.0
    return min(1.0, strength)


def calculate_touch_score(touches: int) -> float:
    """
    Calculate score component based on number of touches with diminishing returns.

    Args:
        touches: Number of touches

    Returns:
        Touch score between 0.0 and 1.0
    """
    if touches <= 0:
        return 0.0
    elif touches == 1:
        return 0.3  # First touch gets base score
    elif touches == 2:
        return 0.5  # Second touch significant boost
    elif touches == 3:
        return 0.7  # Third touch very strong
    elif touches == 4:
        return 0.85  # Fourth touch excellent
    else:
        # For 5+ touches, use diminishing returns formula
        return min(0.95, 0.85 + (touches - 4) * 0.02)


# ============================================================================
# IMMEDIATE LEVEL DETECTION
# ============================================================================

def _detect_consolidation_zones(
    chart_data: Dict[str, Any],
    lookback_period: int = 10,
    min_consolidation_length: int = 5,
    max_bars_back: int = 200
) -> List[Dict[str, Any]]:
    """
    Detect consolidation zones (internal implementation).
    
    Args:
        chart_data: Chart data with OHLC arrays
        lookback_period: Period for identifying consolidation
        min_consolidation_length: Minimum bars for a valid zone
        max_bars_back: Maximum bars to look back
    
    Returns:
        List of consolidation zone dictionaries with high, low, startIndex, endIndex
    """
    if not chart_data:
        return []
    
    highs = chart_data.get("high", [])
    lows = chart_data.get("low", [])
    closes = chart_data.get("close", [])
    
    if not highs or not lows or len(highs) < min_consolidation_length:
        return []
    
    zones = []
    n = len(highs)
    start_idx = max(0, n - max_bars_back)
    
    i = start_idx
    while i < n - min_consolidation_length:
        # Look for consolidation starting at i
        zone_high = highs[i]
        zone_low = lows[i]
        zone_start = i
        zone_end = i
        
        # Calculate initial range
        initial_range = zone_high - zone_low
        if initial_range <= 0:
            i += 1
            continue
        
        # Extend zone while price stays within tolerance
        tolerance = initial_range * 0.5  # Allow 50% expansion
        
        for j in range(i + 1, min(i + lookback_period * 2, n)):
            bar_high = highs[j]
            bar_low = lows[j]
            
            # Check if bar is within zone range (with tolerance)
            if bar_low >= zone_low - tolerance and bar_high <= zone_high + tolerance:
                zone_end = j
                zone_high = max(zone_high, bar_high)
                zone_low = min(zone_low, bar_low)
            else:
                # Bar broke out of zone
                break
        
        # Check if zone is long enough
        zone_length = zone_end - zone_start + 1
        if zone_length >= min_consolidation_length:
            zones.append({
                "high": zone_high,
                "low": zone_low,
                "startIndex": zone_start,
                "endIndex": zone_end,
                "length": zone_length
            })
            i = zone_end + 1  # Skip past this zone
        else:
            i += 1
    
    return zones


# ============================================================================
# LABEL GENERATION
# ============================================================================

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
            return "Resistance-Support"
        elif original_level_type in ["support", "structural_low"]:
            return "Support-Resistance"
    
    # No role reversal - use current level type
    if level_type in ["resistance", "structural_high"]:
        return "Resistance"
    elif level_type in ["support", "structural_low"]:
        return "Support"
    else:
        return level_type.title() if level_type else "Unknown"


# ============================================================================
# IMMEDIATE SUPPORT/RESISTANCE DETECTION
# ============================================================================

def find_immediate_resistance(
    chart_data: Dict[str, Any],
    current_index: int,
    lookback: int,
    price_tolerance: float,
    config: KeyLevelsConfig
) -> List[KeyLevel]:
    """
    Find immediate resistance levels (areas where market tested and failed to break above)
    """
    if not chart_data or not chart_data.get("high") or not chart_data.get("close"):
        return []
    
    highs = chart_data["high"]
    closes = chart_data["close"]
    timestamps = chart_data.get("x", [])
    current_price = closes[current_index] if current_index < len(closes) else closes[-1]
    
    start_idx = max(0, current_index - lookback)
    resistance_levels = []
    tested_levels = {}
    
    for i in range(start_idx, current_index + 1):
        if i >= len(highs):
            continue
        
        test_high = highs[i]
        
        # Check if this high is still valid (not broken by subsequent closes)
        is_broken = False
        if i < current_index:
            for j in range(i + 1, current_index + 1):
                if j < len(closes) and closes[j] > test_high:
                    is_broken = True
                    break
        
        if not is_broken and test_high > current_price:
            level_key = round(test_high / (current_price * price_tolerance)) * (current_price * price_tolerance)
            
            if level_key not in tested_levels:
                tested_levels[level_key] = {
                    "price": test_high,
                    "index": i,
                    "timestamp": timestamps[i] if i < len(timestamps) else None,
                    "touches": 1
                }
            else:
                if test_high > tested_levels[level_key]["price"]:
                    tested_levels[level_key]["price"] = test_high
                    tested_levels[level_key]["index"] = i
                    tested_levels[level_key]["timestamp"] = timestamps[i] if i < len(timestamps) else None
                tested_levels[level_key]["touches"] += 1
    
    for level_data in tested_levels.values():
        resistance_levels.append(KeyLevel(
            price=level_data["price"],
            index=level_data["index"],
            timestamp=level_data["timestamp"],
            strength=calculate_key_level_strength(
                touches=level_data["touches"],
                level_type="resistance",
                current_index=current_index,
                level_index=level_data["index"],
                current_price=current_price,
                level_price=level_data["price"],
                config=config
            ),
            touches=level_data["touches"],
            level_type="resistance",
            source="recent_test",
            label="Resistance"
        ))
    
    resistance_levels.sort(key=lambda x: x.price)
    return resistance_levels


def find_immediate_support(
    chart_data: Dict[str, Any],
    current_index: int,
    lookback: int,
    price_tolerance: float,
    config: KeyLevelsConfig
) -> List[KeyLevel]:
    """
    Find immediate support levels (areas where market tested and failed to break below)
    """
    if not chart_data or not chart_data.get("low") or not chart_data.get("close"):
        return []
    
    lows = chart_data["low"]
    closes = chart_data["close"]
    timestamps = chart_data.get("x", [])
    current_price = closes[current_index] if current_index < len(closes) else closes[-1]
    
    start_idx = max(0, current_index - lookback)
    support_levels = []
    tested_levels = {}
    
    for i in range(start_idx, current_index + 1):
        if i >= len(lows):
            continue
        
        test_low = lows[i]
        
        is_broken = False
        if i < current_index:
            for j in range(i + 1, current_index + 1):
                if j < len(closes) and closes[j] < test_low:
                    is_broken = True
                    break
        
        if not is_broken and test_low < current_price:
            level_key = round(test_low / (current_price * price_tolerance)) * (current_price * price_tolerance)
            
            if level_key not in tested_levels:
                tested_levels[level_key] = {
                    "price": test_low,
                    "index": i,
                    "timestamp": timestamps[i] if i < len(timestamps) else None,
                    "touches": 1
                }
            else:
                if test_low < tested_levels[level_key]["price"]:
                    tested_levels[level_key]["price"] = test_low
                    tested_levels[level_key]["index"] = i
                    tested_levels[level_key]["timestamp"] = timestamps[i] if i < len(timestamps) else None
                tested_levels[level_key]["touches"] += 1
    
    for level_data in tested_levels.values():
        support_levels.append(KeyLevel(
            price=level_data["price"],
            index=level_data["index"],
            timestamp=level_data["timestamp"],
            strength=calculate_key_level_strength(
                touches=level_data["touches"],
                level_type="support",
                current_index=current_index,
                level_index=level_data["index"],
                current_price=current_price,
                level_price=level_data["price"],
                config=config
            ),
            touches=level_data["touches"],
            level_type="support",
            source="recent_test",
            label="Support"
        ))
    
    support_levels.sort(key=lambda x: x.price, reverse=True)
    return support_levels


# ============================================================================
# STRUCTURAL LEVELS FROM SWINGS
# ============================================================================

def get_structural_levels_from_swings(
    swings: List[Dict[str, Any]],
    chart_data: Optional[Dict[str, Any]] = None,
    config: Optional[KeyLevelsConfig] = None
) -> Tuple[List[KeyLevel], List[KeyLevel]]:
    """
    Get structural highs and lows from swing points (provided externally).
    
    Args:
        swings: List of swing dictionaries with type, price, index, timestamp
        chart_data: Optional chart data for timestamp lookup
    
    Returns:
        Tuple of (structural_highs, structural_lows)
    """
    if not swings:
        return [], []
    
    timestamps = chart_data.get("x", []) if chart_data else []
    closes = chart_data.get("close", []) if chart_data else []
    current_index = len(closes) - 1 if closes else 0
    current_price = closes[-1] if closes else 0
    
    structural_highs = []
    structural_lows = []
    
    for swing in swings:
        swing_type = swing.get("type")
        price = swing.get("price")
        index = swing.get("index")
        timestamp = swing.get("timestamp")
        
        # Skip invalid swings
        if price is None or price <= 0:
            continue
        if swing_type not in ["high", "low"]:
            continue
        if index is None:
            continue
        
        # Use timestamp from swing or lookup from chart_data
        if timestamp is None and timestamps and index < len(timestamps):
            timestamp = timestamps[index]
        
        if swing_type == "high":
            structural_highs.append(KeyLevel(
                price=price,
                index=index,
                timestamp=timestamp,
                strength=calculate_key_level_strength(
                    touches=1,
                    level_type="structural_high",
                    current_index=current_index,
                    level_index=index,
                    current_price=current_price,
                    level_price=price,
                    config=config or KeyLevelsConfig()
                ),
                touches=1,
                level_type="structural_high",
                source="swing",
                label="Resistance"
            ))
        elif swing_type == "low":
            structural_lows.append(KeyLevel(
                price=price,
                index=index,
                timestamp=timestamp,
                strength=calculate_key_level_strength(
                    touches=1,
                    level_type="structural_low",
                    current_index=current_index,
                    level_index=index,
                    current_price=current_price,
                    level_price=price,
                    config=config or KeyLevelsConfig()
                ),
                touches=1,
                level_type="structural_low",
                source="swing",
                label="Support"
            ))
    
    structural_highs.sort(key=lambda x: x.price)
    structural_lows.sort(key=lambda x: x.price, reverse=True)
    
    return structural_highs, structural_lows


# ============================================================================
# CONSOLIDATION ZONE ENHANCEMENT
# ============================================================================

def enhance_with_consolidation_zones(
    resistance_levels: List[KeyLevel],
    support_levels: List[KeyLevel],
    chart_data: Dict[str, Any],
    current_index: int,
    config: KeyLevelsConfig
) -> Tuple[List[KeyLevel], List[KeyLevel]]:
    """
    Enhance immediate levels with consolidation zone boundaries
    """
    try:
        zones = _detect_consolidation_zones(
            chart_data,
            lookback_period=config.consolidation_lookback,
            min_consolidation_length=5,
            max_bars_back=200
        )
        
        start_idx = max(0, current_index - config.lookback_period)
        
        for zone in zones:
            zone_start = zone.get("startIndex", 0)
            zone_end = zone.get("endIndex", 0)
            zone_high = zone.get("high")
            zone_low = zone.get("low")
            
            if zone_end >= start_idx and zone_high and zone_low:
                closes = chart_data.get("close", [])
                current_price = closes[current_index] if current_index < len(closes) else closes[-1]
                timestamps = chart_data.get("x", [])
                
                # Add zone high as resistance if above current price
                if zone_high > current_price:
                    existing = False
                    for res in resistance_levels:
                        if abs(res.price - zone_high) / zone_high < config.price_tolerance:
                            existing = True
                            res.touches += 1
                            # Recalculate strength with updated touches
                            res.strength = calculate_key_level_strength(
                                touches=res.touches,
                                level_type=res.level_type,
                                current_index=current_index,
                                level_index=res.index,
                                current_price=current_price,
                                level_price=res.price,
                                config=config
                            )
                            res.source = "consolidation"
                            break
                    
                    if not existing:
                        resistance_levels.append(KeyLevel(
                            price=zone_high,
                            index=zone_end,
                            timestamp=timestamps[zone_end] if zone_end < len(timestamps) else None,
                            strength=calculate_key_level_strength(
                                touches=1,
                                level_type="resistance",
                                current_index=current_index,
                                level_index=zone_end,
                                current_price=current_price,
                                level_price=zone_high,
                                config=config
                            ),
                            touches=1,
                            level_type="resistance",
                            source="consolidation",
                            label="Resistance"
                        ))
                
                # Add zone low as support if below current price
                if zone_low < current_price:
                    existing = False
                    for sup in support_levels:
                        if abs(sup.price - zone_low) / zone_low < config.price_tolerance:
                            existing = True
                            sup.touches += 1
                            # Recalculate strength with updated touches
                            sup.strength = calculate_key_level_strength(
                                touches=sup.touches,
                                level_type=sup.level_type,
                                current_index=current_index,
                                level_index=sup.index,
                                current_price=current_price,
                                level_price=sup.price,
                                config=config
                            )
                            sup.source = "consolidation"
                            break
                    
                    if not existing:
                        support_levels.append(KeyLevel(
                            price=zone_low,
                            index=zone_end,
                            timestamp=timestamps[zone_end] if zone_end < len(timestamps) else None,
                            strength=calculate_key_level_strength(
                                touches=1,
                                level_type="support",
                                current_index=current_index,
                                level_index=zone_end,
                                current_price=current_price,
                                level_price=zone_low,
                                config=config
                            ),
                            touches=1,
                            level_type="support",
                            source="consolidation",
                            label="Support"
                        ))
    except Exception as e:
        logger.warning(f"Error enhancing with consolidation zones: {e}")
    
    resistance_levels.sort(key=lambda x: x.price)
    support_levels.sort(key=lambda x: x.price, reverse=True)
    
    return resistance_levels, support_levels


# ============================================================================
# LEVEL CONSOLIDATION
# ============================================================================

def consolidate_nearby_levels(
    levels: List[KeyLevel],
    current_price: float,
    distance_threshold_pct: float
) -> List[KeyLevel]:
    """
    Consolidate levels that are too close to each other by averaging them
    """
    if not levels or len(levels) == 0:
        return []
    
    sorted_levels = sorted(levels, key=lambda x: x.price)
    consolidated = []
    used_indices = set()
    
    for i, level in enumerate(sorted_levels):
        if i in used_indices:
            continue
        
        nearby_levels = [level]
        nearby_indices = [i]
        
        for j in range(i + 1, len(sorted_levels)):
            if j in used_indices:
                continue
            
            other_level = sorted_levels[j]
            price_diff = abs(level.price - other_level.price)
            distance_pct = price_diff / current_price if current_price > 0 else 0
            
            if distance_pct <= distance_threshold_pct:
                nearby_levels.append(other_level)
                nearby_indices.append(j)
        
        used_indices.update(nearby_indices)
        
        if len(nearby_levels) == 1:
            consolidated.append(level)
        else:
            avg_price = sum(l.price for l in nearby_levels) / len(nearby_levels)
            max_strength = max(l.strength for l in nearby_levels)
            total_touches = sum(l.touches for l in nearby_levels)
            most_recent = max(nearby_levels, key=lambda x: x.index)
            sources = list(set(l.source for l in nearby_levels))
            combined_source = ", ".join(sources) if len(sources) > 1 else sources[0] if sources else ""
            consolidated_label = nearby_levels[0].label if nearby_levels[0].label else generate_key_level_label(level.level_type)
            
            consolidated_level = KeyLevel(
                price=avg_price,
                index=most_recent.index,
                timestamp=most_recent.timestamp,
                strength=min(1.0, max_strength),
                touches=total_touches,
                level_type=level.level_type,
                source=combined_source,
                label=consolidated_label
            )
            consolidated.append(consolidated_level)
    
    return consolidated


# ============================================================================
# ROLE REVERSAL DETECTION
# ============================================================================

def check_level_role_reversal(
    level: KeyLevel,
    chart_data: Dict[str, Any],
    current_index: int,
    price_tolerance: float
) -> Tuple[bool, Optional[str], int]:
    """
    Check if a level has been broken and if it has undergone a role reversal
    
    Returns:
        Tuple of (is_broken, new_role_type, break_index)
    """
    if level.index >= current_index:
        return False, None, -1
    
    closes = chart_data.get("close", [])
    highs = chart_data.get("high", [])
    lows = chart_data.get("low", [])
    
    if not closes or level.index >= len(closes):
        return False, None, -1
    
    break_index = -1
    is_broken = False
    
    for i in range(level.index + 1, min(current_index + 1, len(closes))):
        if level.level_type in ["resistance", "structural_high"]:
            if closes[i] > level.price * (1 + price_tolerance):
                is_broken = True
                break_index = i
                break
        elif level.level_type in ["support", "structural_low"]:
            if closes[i] < level.price * (1 - price_tolerance):
                is_broken = True
                break_index = i
                break
    
    if not is_broken:
        return False, None, -1
    
    new_role_type = None
    
    if break_index > 0 and break_index < len(closes):
        for i in range(break_index + 1, min(current_index + 1, len(closes))):
            if level.level_type in ["resistance", "structural_high"]:
                if i < len(lows) and lows[i] <= level.price * (1 + price_tolerance):
                    new_role_type = "support" if level.level_type == "resistance" else "structural_low"
                    break
            elif level.level_type in ["support", "structural_low"]:
                if i < len(highs) and highs[i] >= level.price * (1 - price_tolerance):
                    new_role_type = "resistance" if level.level_type == "support" else "structural_high"
                    break
    
    return is_broken, new_role_type, break_index


# ============================================================================
# LEVEL RESPECT CHECK
# ============================================================================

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
    
    Returns:
        Tuple of (has_respect, respect_strength_multiplier)
    """
    if level.index >= current_index:
        return False, 1.0
    
    closes = chart_data.get("close", [])
    highs = chart_data.get("high", [])
    lows = chart_data.get("low", [])
    
    if not closes or level.index >= len(closes):
        return False, 1.0
    
    touched = False
    touch_index = -1
    
    for i in range(level.index, min(current_index + 1, len(closes))):
        if level.level_type in ["resistance", "structural_high"]:
            if i < len(highs) and highs[i] >= level.price * (1 - price_tolerance):
                touched = True
                touch_index = i
                break
        elif level.level_type in ["support", "structural_low"]:
            if i < len(lows) and lows[i] <= level.price * (1 + price_tolerance):
                touched = True
                touch_index = i
                break
    
    if not touched:
        return False, 1.0
    
    if touch_index < 0 or touch_index >= len(closes):
        return False, 1.0
    
    bounce_detected = False
    bounce_strength = 0.0
    
    for i in range(touch_index + 1, min(touch_index + bounce_bars + 1, len(closes), current_index + 1)):
        if level.level_type in ["resistance", "structural_high"]:
            if i < len(closes):
                bounce_pct = (level.price - closes[i]) / level.price
                if bounce_pct >= min_bounce_pct:
                    bounce_detected = True
                    bounce_strength = max(bounce_strength, bounce_pct)
        elif level.level_type in ["support", "structural_low"]:
            if i < len(closes):
                bounce_pct = (closes[i] - level.price) / level.price
                if bounce_pct >= min_bounce_pct:
                    bounce_detected = True
                    bounce_strength = max(bounce_strength, bounce_pct)
    
    if bounce_detected:
        respect_multiplier = min(1.5, 1.0 + bounce_strength * 5.0)
        return True, respect_multiplier
    else:
        return False, 0.7


# ============================================================================
# STRENGTH DECAY
# ============================================================================

def apply_strength_decay(
    level: KeyLevel,
    current_index: int,
    decay_period: int,
    decay_rate: float
) -> float:
    """
    Apply strength decay for levels that haven't been tested recently
    """
    bars_since_level = current_index - level.index
    
    if bars_since_level <= decay_period:
        return level.strength
    
    decay_periods = (bars_since_level - decay_period) // decay_period
    decayed_strength = level.strength * (1.0 - decay_rate) ** decay_periods
    
    return max(0.0, decayed_strength)


# ============================================================================
# LEVEL VALIDATION
# ============================================================================

def validate_and_adjust_levels(
    levels: List[KeyLevel],
    chart_data: Dict[str, Any],
    current_index: int,
    config: KeyLevelsConfig
) -> List[KeyLevel]:
    """
    Validate levels by checking for breaks, role reversals, respect, and applying decay
    """
    validated_levels = []
    
    for level in levels:
        is_broken, new_role_type, break_index = check_level_role_reversal(
            level, chart_data, current_index, config.price_tolerance
        )
        
        original_level_type = level.level_type
        
        if is_broken:
            if new_role_type is not None:
                adjusted_strength = level.strength * 0.85
                updated_level_type = new_role_type
                updated_source = f"{level.source} (reversed)" if level.source else "reversed"
                updated_label = generate_key_level_label(
                    updated_level_type,
                    original_level_type=original_level_type,
                    is_role_reversed=True
                )
            else:
                if config.invalidate_broken_levels:
                    continue
                else:
                    adjusted_strength = level.strength * 0.5
                    updated_level_type = level.level_type
                    updated_source = level.source
                    updated_label = level.label if level.label else generate_key_level_label(level.level_type)
        else:
            adjusted_strength = level.strength
            updated_level_type = level.level_type
            updated_source = level.source
            updated_label = level.label if level.label else generate_key_level_label(level.level_type)
        
        temp_level = KeyLevel(
            price=level.price,
            index=level.index,
            timestamp=level.timestamp,
            strength=adjusted_strength,
            touches=level.touches,
            level_type=updated_level_type,
            source=updated_source,
            label=updated_label
        )
        
        has_respect, respect_multiplier = check_level_respect(
            temp_level, chart_data, current_index,
            config.respect_bounce_bars, config.respect_min_bounce_pct, config.price_tolerance
        )
        
        adjusted_strength = adjusted_strength * respect_multiplier
        
        if config.strength_decay_enabled:
            adjusted_strength = apply_strength_decay(
                temp_level, current_index, config.strength_decay_period, config.strength_decay_rate
            )
        
        if adjusted_strength < config.min_strength_threshold:
            continue
        
        validated_level = KeyLevel(
            price=level.price,
            index=level.index,
            timestamp=level.timestamp,
            strength=min(1.0, adjusted_strength),
            touches=level.touches,
            level_type=updated_level_type,
            source=updated_source,
            label=updated_label
        )
        
        validated_levels.append(validated_level)
    
    return validated_levels


# ============================================================================
# MAIN DETECTION FUNCTION
# ============================================================================

def detect_key_levels(
    chart_data: Dict[str, Any],
    swings: List[Dict[str, Any]],
    config: Optional[KeyLevelsConfig] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Detect key price levels using provided swing points.
    
    Args:
        chart_data: Chart data with x, open, high, low, close arrays
        swings: List of swing dictionaries from swing_scanner/swing_resolver
        config: KeyLevelsConfig object (optional)
        **kwargs: Override config values
    
    Returns:
        Dictionary with keyLevels containing immediateResistance, immediateSupport,
        structuralHigh, and structuralLow arrays
    """
    if config is None:
        config = KeyLevelsConfig()
    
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
    
    current_index = len(chart_data["close"]) - 1
    
    # 1. Get structural levels from provided swings
    structural_highs, structural_lows = get_structural_levels_from_swings(swings, chart_data, config)
    
    # 2. Find immediate resistance levels
    immediate_resistance = find_immediate_resistance(
        chart_data, current_index, config.lookback_period, config.price_tolerance, config
    )
    
    # 3. Find immediate support levels
    immediate_support = find_immediate_support(
        chart_data, current_index, config.lookback_period, config.price_tolerance, config
    )
    
    # 4. Enhance with consolidation zones
    immediate_resistance, immediate_support = enhance_with_consolidation_zones(
        immediate_resistance, immediate_support, chart_data, current_index, config
    )
    
    # Filter by minimum touches
    if config.min_touches > 1:
        immediate_resistance = [r for r in immediate_resistance if r.touches >= config.min_touches]
        immediate_support = [s for s in immediate_support if s.touches >= config.min_touches]
    
    current_price = chart_data["close"][current_index] if current_index < len(chart_data["close"]) else chart_data["close"][-1]
    
    # Consolidate nearby levels
    immediate_resistance = consolidate_nearby_levels(immediate_resistance, current_price, config.consolidation_distance_pct)
    immediate_support = consolidate_nearby_levels(immediate_support, current_price, config.consolidation_distance_pct)
    structural_highs = consolidate_nearby_levels(structural_highs, current_price, config.consolidation_distance_pct)
    structural_lows = consolidate_nearby_levels(structural_lows, current_price, config.consolidation_distance_pct)
    
    # Validate levels
    immediate_resistance = validate_and_adjust_levels(immediate_resistance, chart_data, current_index, config)
    immediate_support = validate_and_adjust_levels(immediate_support, chart_data, current_index, config)
    structural_highs = validate_and_adjust_levels(structural_highs, chart_data, current_index, config)
    structural_lows = validate_and_adjust_levels(structural_lows, chart_data, current_index, config)
    
    # Re-categorize after validation (role reversals may have changed types)
    all_levels = immediate_resistance + immediate_support + structural_highs + structural_lows
    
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
    
    recategorized_resistance.sort(key=lambda x: x.price)
    recategorized_support.sort(key=lambda x: x.price, reverse=True)
    recategorized_structural_highs.sort(key=lambda x: x.price)
    recategorized_structural_lows.sort(key=lambda x: x.price, reverse=True)
    
    # Limit to top N levels
    immediate_resistance = recategorized_resistance[:5]
    immediate_support = recategorized_support[:5]
    structural_highs = recategorized_structural_highs[:10]
    structural_lows = recategorized_structural_lows[:10]
    
    return {
        "keyLevels": {
            "immediateResistance": [level.to_dict() for level in immediate_resistance],
            "immediateSupport": [level.to_dict() for level in immediate_support],
            "structuralHigh": [level.to_dict() for level in structural_highs],
            "structuralLow": [level.to_dict() for level in structural_lows]
        }
    }


# ============================================================================
# SIMPLIFIED API FOR PIPELINE (backwards compatible)
# ============================================================================

def get_key_levels_as_dict(
    swings: List[Dict[str, Any]],
    chart_data: Optional[Dict[str, Any]] = None,
    config: Optional[KeyLevelsConfig] = None
) -> List[Dict[str, Any]]:
    """
    Simplified function to get key levels as dictionaries for the pipeline.
    
    If chart_data is provided, runs full detection with consolidation, validation, etc.
    If only swings provided, returns structural levels from swings directly.
    
    Args:
        swings: List of swing dictionaries from swing_scanner
        chart_data: Optional chart data for full analysis
        config: Optional configuration
    
    Returns:
        List of key level dictionaries (flat list of all levels)
    """
    if not swings:
        logger.warning("No swings provided to get_key_levels_as_dict")
        return []
    
    if chart_data:
        # Full detection with chart data
        result = detect_key_levels(chart_data, swings, config)
        key_levels = result.get("keyLevels", {})
        
        # Flatten all levels into single list
        all_levels = []
        all_levels.extend(key_levels.get("immediateResistance", []))
        all_levels.extend(key_levels.get("immediateSupport", []))
        all_levels.extend(key_levels.get("structuralHigh", []))
        all_levels.extend(key_levels.get("structuralLow", []))
        
        return all_levels
    else:
        # Simple extraction from swings only
        structural_highs, structural_lows = get_structural_levels_from_swings(swings)
        
        all_levels = []
        for level in structural_highs + structural_lows:
            all_levels.append(level.to_dict())
        
        return all_levels


def extract_key_levels_from_swings(swings: List[Dict[str, Any]]) -> List[KeyLevel]:
    """
    Legacy function: Extract key levels from swing points - one level per swing.
    Use get_key_levels_as_dict for dictionary output.
    """
    structural_highs, structural_lows = get_structural_levels_from_swings(swings)
    return structural_highs + structural_lows


__all__ = [
    'KeyLevel',
    'KeyLevelsConfig',
    'detect_key_levels',
    'get_key_levels_as_dict',
    'extract_key_levels_from_swings',
    'get_structural_levels_from_swings',
    'generate_key_level_label',
]

