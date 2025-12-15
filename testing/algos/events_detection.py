"""
Events Detection Algorithm
Detects meaningful trading events:
- structureBreak: Break of Structure (BOS) or Change of Character (CHOCH) from swing detection
- rangeBreakAttempt: Price attempting to break out of consolidation zones
- momentumShift: Significant momentum direction change

Uses:
- Swing detection for structure breaks
- Consolidation zones + swing detection for range break attempts
- Swing detection + momentum detection for momentum shifts

Refactored for performance with precomputed swings and momentum.
Enhanced with improved trend detection, phase integration, and confidence scaling.
"""

from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
import logging
import math

from testing.algos.swing_detection import detect_swing_structure
from testing.algos.momentum_detection import calculate_momentum, calculate_atr
from testing.algos.phase_detection import detect_market_phases
from testing.indicators.consolidation_zones import calculate_consolidation_zones, ConsolidationConfig

logger = logging.getLogger(__name__)


@dataclass
class EventResult:
    """Represents a detected trading event"""
    index: int
    timestamp: Any
    event_type: str  # 'structureBreak', 'rangeBreakAttempt', 'momentumShift'
    event_subtype: Optional[str] = None  # 'BOS', 'CHOCH', 'bullish', 'bearish', 'neutral'
    confidence: float = 0.5  # Confidence score 0.0 to 1.0
    price: Optional[float] = None
    metadata: Optional[Dict[str, Any]] = None
    bars_ago: int = 0  # How many bars ago the event occurred
    event_strength: float = 0.5  # Combined strength score
    is_recent: bool = False  # Whether event is within recent threshold


@dataclass
class EventsConfig:
    """Configuration for Events Detection"""
    timeframe: str = "1h"
    swing_sensitivity: float = 1.0
    structure_break_lookback: int = 10  # Bars to look back for structure breaks
    range_break_attempt_lookback: int = 5  # Bars to look back for range break attempts
    momentum_shift_lookback: int = 5  # Bars to look back for momentum shifts
    momentum_threshold: float = 0.02  # 2% minimum change for momentum shift
    consolidation_lookback: int = 20  # Bars to look back for consolidation zones
    min_consolidation_length: int = 5  # Minimum bars for consolidation zone
    price_tolerance: float = 0.002  # 0.2% tolerance for break detection
    detect_multiple_range_attempts: bool = False  # If True, detect multiple break attempts per zone
    recent_threshold: int = 3  # Bars to consider as "recent"
    use_volume_for_range_confidence: bool = False  # Use volume for range break confidence


def get_timestamp_safe(chart_data: Dict[str, Any], index: int) -> Any:
    """Safely get timestamp from chart_data with fallback to None"""
    timestamps = chart_data.get("x", [])
    if index >= 0 and index < len(timestamps):
        return timestamps[index]
    return None


def calculate_atr_volatility(
    chart_data: Dict[str, Any],
    index: int,
    period: int = 14
) -> float:
    """
    Calculate ATR-based volatility for a specific bar index
    
    Args:
        chart_data: Chart data with OHLC arrays
        index: Bar index to calculate volatility for
        period: ATR period
    
    Returns:
        ATR volatility value (normalized as percentage)
    """
    try:
        atr_values = calculate_atr(chart_data, period)
        if index < len(atr_values) and atr_values[index] > 0:
            closes = chart_data.get("close", [])
            if index < len(closes) and closes[index] > 0:
                # Normalize ATR as percentage of price
                return atr_values[index] / closes[index]
    except Exception as e:
        logger.debug(f"Error calculating ATR volatility: {e}")
    
    return 0.0


def get_market_phase_for_index(
    phases: List[Dict],
    index: int
) -> str:
    """
    Get market phase for a specific bar index from precomputed phases
    
    Args:
        phases: List of phase objects with startIndex and endIndex
        index: Bar index to get phase for
    
    Returns:
        Phase type string or "unknown"
    """
    if not phases:
        return "unknown"
    
    for phase in phases:
        start_idx = phase.get("startIndex", -1)
        end_idx = phase.get("endIndex", -1)
        if start_idx <= index <= end_idx:
            phase_type = phase.get("type", "unknown")
            # Normalize phase type
            if phase_type:
                return phase_type.lower()
            return "unknown"
    
    return "unknown"


def get_market_context(
    chart_data: Dict[str, Any],
    index: int,
    swings: Optional[List[Dict]] = None,
    phases: Optional[List[Dict]] = None
) -> Dict[str, Any]:
    """
    Get market context (phase/trend) for a specific bar index
    Enhanced with swing-based trend detection (last 2-3 swings)
    
    Args:
        chart_data: Chart data with OHLC arrays
        index: Bar index to get context for
        swings: Optional precomputed swings for trend detection
        phases: Optional precomputed phases for phase detection
    
    Returns:
        Dictionary with market context information
    """
    context = {
        "trend": "neutral",
        "phase": "unknown"
    }
    
    if not chart_data or index < 0:
        return context
    
    closes = chart_data.get("close", [])
    if index >= len(closes):
        return context
    
    # Get phase from precomputed phases
    if phases:
        context["phase"] = get_market_phase_for_index(phases, index)
    
    # Enhanced trend detection using last 2-3 swings (weighted higher than raw closes)
    trend_score = 0.0
    
    if swings:
        # Get last 2-3 swings before this index
        relevant_swings = []
        for swing in reversed(swings):
            swing_index = swing.get("index", -1)
            if swing_index < index:
                relevant_swings.append(swing)
                if len(relevant_swings) >= 3:
                    break
        
        # Weight swing direction (swings are more reliable than raw price changes)
        swing_weight = 0.7  # 70% weight for swings
        if relevant_swings:
            for swing in relevant_swings:
                swing_type = swing.get("type", "")
                if swing_type == "high":
                    trend_score += swing_weight / len(relevant_swings)
                elif swing_type == "low":
                    trend_score -= swing_weight / len(relevant_swings)
    
    # Add price change component (weighted lower)
    price_weight = 0.3  # 30% weight for price changes
    if index >= 5:
        recent_closes = closes[max(0, index - 5):index + 1]
        if len(recent_closes) >= 2:
            price_change = (recent_closes[-1] - recent_closes[0]) / recent_closes[0]
            trend_score += price_change * price_weight * 100  # Scale to similar magnitude
    
    # Determine trend from combined score
    if trend_score > 0.1:
        context["trend"] = "bullish"
    elif trend_score < -0.1:
        context["trend"] = "bearish"
    else:
        context["trend"] = "neutral"
    
    return context


def calculate_range_break_confidence(
    break_price: float,
    zone_high: Optional[float],
    zone_low: Optional[float],
    is_upward: bool,
    volume: Optional[float] = None,
    avg_volume: Optional[float] = None,
    use_volume: bool = False
) -> float:
    """
    Calculate confidence for range break attempts based on distance from zone
    
    Args:
        break_price: Price at which break occurred
        zone_high: Zone high boundary
        zone_low: Zone low boundary
        is_upward: True if upward break, False if downward
        volume: Volume at break bar (optional)
        avg_volume: Average volume (optional)
        use_volume: Whether to use volume in confidence calculation
    
    Returns:
        Confidence score 0.0 to 1.0
    """
    base_confidence = 0.7
    
    if is_upward and zone_high:
        # Calculate how far above the zone the break occurred
        distance_pct = (break_price - zone_high) / zone_high if zone_high > 0 else 0.0
        # Stronger breaks (further from zone) = higher confidence
        distance_bonus = min(0.2, distance_pct * 10.0)  # Cap at 0.2
        base_confidence += distance_bonus
    elif not is_upward and zone_low:
        # Calculate how far below the zone the break occurred
        distance_pct = (zone_low - break_price) / zone_low if zone_low > 0 else 0.0
        # Stronger breaks (further from zone) = higher confidence
        distance_bonus = min(0.2, distance_pct * 10.0)  # Cap at 0.2
        base_confidence += distance_bonus
    
    # Optional volume boost
    if use_volume and volume is not None and avg_volume is not None and avg_volume > 0:
        volume_ratio = volume / avg_volume
        if volume_ratio > 1.2:  # 20% above average volume
            volume_bonus = min(0.1, (volume_ratio - 1.2) * 0.2)  # Cap at 0.1
            base_confidence += volume_bonus
    
    return min(0.95, base_confidence)  # Cap at 0.95


def calculate_event_strength(
    confidence: float,
    bars_ago: int,
    volatility: float,
    recent_threshold: int = 3
) -> float:
    """
    Calculate combined event strength from confidence, recency, and volatility
    
    Args:
        confidence: Base confidence score
        bars_ago: How many bars ago the event occurred
        volatility: Current volatility level
        recent_threshold: Threshold for recent events
    
    Returns:
        Combined strength score 0.0 to 1.0
    """
    # Recency factor (more recent = stronger)
    recency_factor = 1.0
    if bars_ago <= recent_threshold:
        recency_factor = 1.0 - (bars_ago / (recent_threshold + 1)) * 0.2  # Up to 20% boost
    else:
        recency_factor = 1.0 - min(0.3, (bars_ago - recent_threshold) / 20.0)  # Decay for older events
    
    # Volatility adjustment (higher volatility = slightly lower strength)
    volatility_adjustment = min(0.1, volatility * 2.0)
    
    strength = confidence * recency_factor - volatility_adjustment
    return max(0.0, min(1.0, strength))


def detect_structure_breaks(
    swings: List[Dict],
    chart_data: Dict[str, Any],
    current_index: int,
    config: EventsConfig,
    phases: Optional[List[Dict]] = None,
    volatility: Optional[float] = None
) -> List[EventResult]:
    """
    Detect structure breaks (BOS/CHOCH) using precomputed swings
    
    Args:
        swings: Precomputed swings with BOS/CHOCH markers
        chart_data: Chart data with OHLC arrays
        current_index: Current bar index
        config: EventsConfig with detection settings
        phases: Optional precomputed phases
        volatility: Optional volatility value for strength calculation
    
    Returns:
        List of EventResult objects for structure breaks
    """
    if not swings:
        return []
    
    events = []
    lookback_start = max(0, current_index - config.structure_break_lookback)
    recent_threshold = config.recent_threshold
    
    # Check recent swings for BOS/CHOCH
    for swing in swings:
        swing_index = swing.get("index", -1)
        
        # Only consider swings within lookback period
        if swing_index < lookback_start or swing_index > current_index:
            continue
        
        bars_ago = current_index - swing_index
        is_recent = bars_ago <= recent_threshold
        timestamp = get_timestamp_safe(chart_data, swing_index)
        market_context = get_market_context(chart_data, swing_index, swings, phases)
        
        # Use volatility if provided, otherwise calculate for this index
        event_volatility = volatility if volatility is not None else calculate_atr_volatility(chart_data, swing_index)
        
        # Normalize direction
        direction = "bullish" if swing.get("type") == "high" else "bearish"
        
        # Check for BOS (Break of Structure)
        if swing.get("bos", False):
            confidence = 0.8  # BOS is a strong signal
            event_strength = calculate_event_strength(confidence, bars_ago, event_volatility, recent_threshold)
            
            events.append(EventResult(
                index=swing_index,
                timestamp=timestamp,
                event_type="structureBreak",
                event_subtype="BOS",
                confidence=confidence,
                price=swing.get("price"),
                bars_ago=bars_ago,
                is_recent=is_recent,
                event_strength=event_strength,
                metadata={
                    "swing_type": swing.get("type"),
                    "structure": swing.get("structure"),
                    "direction": direction,
                    "trend": market_context["trend"],
                    "phase": market_context["phase"],
                    "volatility": event_volatility
                }
            ))
        
        # Check for CHOCH (Change of Character)
        if swing.get("choch", False):
            confidence = 0.9  # CHOCH is a very strong signal
            event_strength = calculate_event_strength(confidence, bars_ago, event_volatility, recent_threshold)
            
            events.append(EventResult(
                index=swing_index,
                timestamp=timestamp,
                event_type="structureBreak",
                event_subtype="CHOCH",
                confidence=confidence,
                price=swing.get("price"),
                bars_ago=bars_ago,
                is_recent=is_recent,
                event_strength=event_strength,
                metadata={
                    "swing_type": swing.get("type"),
                    "structure": swing.get("structure"),
                    "direction": direction,
                    "trend": market_context["trend"],
                    "phase": market_context["phase"],
                    "volatility": event_volatility
                }
            ))
    
    return events


def detect_range_break_attempts(
    zones: List[Dict],
    chart_data: Dict[str, Any],
    current_index: int,
    config: EventsConfig,
    phases: Optional[List[Dict]] = None,
    volatility: Optional[float] = None
) -> List[EventResult]:
    """
    Detect range break attempts using precomputed consolidation zones
    Enhanced with dynamic confidence scaling and multiple attempt detection
    
    Args:
        zones: Precomputed consolidation zones
        chart_data: Chart data with OHLC arrays
        current_index: Current bar index
        config: EventsConfig with detection settings
        phases: Optional precomputed phases
        volatility: Optional volatility value for strength calculation
    
    Returns:
        List of EventResult objects for range break attempts
    """
    if not zones:
        return []
    
    events = []
    lookback_start = max(0, current_index - config.range_break_attempt_lookback)
    recent_threshold = config.recent_threshold
    closes = chart_data.get("close", [])
    highs = chart_data.get("high", [])
    lows = chart_data.get("low", [])
    volumes = chart_data.get("volume", [])
    
    # Calculate average volume for confidence scaling (if volume available)
    avg_volume = None
    if config.use_volume_for_range_confidence and volumes:
        recent_volumes = [v for v in volumes[max(0, current_index - 20):current_index + 1] if v and v > 0]
        if recent_volumes:
            avg_volume = sum(recent_volumes) / len(recent_volumes)
    
    # Check all zones for break attempts within lookback window
    for zone_idx, zone in enumerate(zones):
        zone_start = zone.get("startIndex", 0)
        zone_end = zone.get("endIndex", 0)
        zone_high = zone.get("high")
        zone_low = zone.get("low")
        
        # Only consider zones that are recent or still active
        if zone_end < lookback_start:
            continue
        
        # Track break attempts for this zone (if not detecting multiple)
        upward_break_detected = False
        downward_break_detected = False
        
        # Check all bars within lookback window
        check_start = max(zone_end, lookback_start)
        check_end = min(current_index + 1, len(closes))
        
        for i in range(check_start, check_end):
            # Check for upward break attempt
            if (config.detect_multiple_range_attempts or not upward_break_detected) and zone_high and i < len(highs):
                if highs[i] > zone_high * (1 + config.price_tolerance):
                    # Price broke above zone high
                    bars_ago = current_index - i
                    is_recent = bars_ago <= recent_threshold
                    timestamp = get_timestamp_safe(chart_data, i)
                    market_context = get_market_context(chart_data, i, None, phases)
                    
                    # Calculate dynamic confidence based on distance from zone
                    volume = volumes[i] if i < len(volumes) else None
                    confidence = calculate_range_break_confidence(
                        highs[i], zone_high, zone_low, True,
                        volume, avg_volume, config.use_volume_for_range_confidence
                    )
                    
                    # Use volatility if provided, otherwise calculate for this index
                    event_volatility = volatility if volatility is not None else calculate_atr_volatility(chart_data, i)
                    event_strength = calculate_event_strength(confidence, bars_ago, event_volatility, recent_threshold)
                    
                    events.append(EventResult(
                        index=i,
                        timestamp=timestamp,
                        event_type="rangeBreakAttempt",
                        event_subtype="bullish",
                        confidence=confidence,
                        price=highs[i],
                        bars_ago=bars_ago,
                        is_recent=is_recent,
                        event_strength=event_strength,
                        metadata={
                            "zone_start": zone_start,
                            "zone_end": zone_end,
                            "zone_high": zone_high,
                            "zone_low": zone_low,
                            "related_zone_index": zone_idx,
                            "breakout_up": zone.get("breakoutUp", False),
                            "break_distance_pct": (highs[i] - zone_high) / zone_high if zone_high > 0 else 0.0,
                            "trend": market_context["trend"],
                            "phase": market_context["phase"],
                            "volatility": event_volatility,
                            "volume_ratio": volume / avg_volume if volume and avg_volume else None
                        }
                    ))
                    
                    if not config.detect_multiple_range_attempts:
                        upward_break_detected = True
            
            # Check for downward break attempt
            if (config.detect_multiple_range_attempts or not downward_break_detected) and zone_low and i < len(lows):
                if lows[i] < zone_low * (1 - config.price_tolerance):
                    # Price broke below zone low
                    bars_ago = current_index - i
                    is_recent = bars_ago <= recent_threshold
                    timestamp = get_timestamp_safe(chart_data, i)
                    market_context = get_market_context(chart_data, i, None, phases)
                    
                    # Calculate dynamic confidence based on distance from zone
                    volume = volumes[i] if i < len(volumes) else None
                    confidence = calculate_range_break_confidence(
                        lows[i], zone_high, zone_low, False,
                        volume, avg_volume, config.use_volume_for_range_confidence
                    )
                    
                    # Use volatility if provided, otherwise calculate for this index
                    event_volatility = volatility if volatility is not None else calculate_atr_volatility(chart_data, i)
                    event_strength = calculate_event_strength(confidence, bars_ago, event_volatility, recent_threshold)
                    
                    events.append(EventResult(
                        index=i,
                        timestamp=timestamp,
                        event_type="rangeBreakAttempt",
                        event_subtype="bearish",
                        confidence=confidence,
                        price=lows[i],
                        bars_ago=bars_ago,
                        is_recent=is_recent,
                        event_strength=event_strength,
                        metadata={
                            "zone_start": zone_start,
                            "zone_end": zone_end,
                            "zone_high": zone_high,
                            "zone_low": zone_low,
                            "related_zone_index": zone_idx,
                            "breakout_down": zone.get("breakoutDown", False),
                            "break_distance_pct": (zone_low - lows[i]) / zone_low if zone_low > 0 else 0.0,
                            "trend": market_context["trend"],
                            "phase": market_context["phase"],
                            "volatility": event_volatility,
                            "volume_ratio": volume / avg_volume if volume and avg_volume else None
                        }
                    ))
                    
                    if not config.detect_multiple_range_attempts:
                        downward_break_detected = True
    
    return events


def detect_momentum_shifts(
    momentum_results: List[Dict],
    chart_data: Dict[str, Any],
    current_index: int,
    config: EventsConfig,
    phases: Optional[List[Dict]] = None,
    volatility: Optional[float] = None
) -> List[EventResult]:
    """
    Detect momentum shifts using precomputed momentum results
    Enhanced with improved volatility calculation and all results iteration
    
    Args:
        momentum_results: Precomputed momentum calculation results
        chart_data: Chart data with OHLC arrays
        current_index: Current bar index
        config: EventsConfig with detection settings
        phases: Optional precomputed phases
        volatility: Optional volatility value for strength calculation
    
    Returns:
        List of EventResult objects for momentum shifts
    """
    if not momentum_results or len(momentum_results) < 2:
        return []
    
    events = []
    lookback_start = max(0, current_index - config.momentum_shift_lookback)
    recent_threshold = config.recent_threshold
    
    # Track previous momentum direction
    prev_direction = None
    prev_index = -1
    
    # Iterate over all momentum results (not just within lookback)
    # Calculate bars_ago for all to ensure no significant shifts are missed
    for momentum in momentum_results:
        momentum_index = momentum.get("index", -1)
        direction = momentum.get("direction")
        normalized_momentum = momentum.get("normalizedMomentum", 0.0)
        
        # Normalize direction to consistent format
        if direction:
            direction = direction.lower()  # Ensure lowercase: 'bullish', 'bearish', 'neutral'
        
        bars_ago = current_index - momentum_index
        
        # Check for significant momentum shift (even if outside lookback, if significant)
        if prev_direction is not None and direction and direction != prev_direction:
            # Check if momentum change is significant
            if abs(normalized_momentum) >= config.momentum_threshold:
                # Use lookback to filter, but allow very strong signals slightly outside
                is_within_lookback = momentum_index >= lookback_start and momentum_index <= current_index
                is_strong_signal = abs(normalized_momentum) >= config.momentum_threshold * 1.5
                
                if is_within_lookback or is_strong_signal:
                    is_recent = bars_ago <= recent_threshold
                    timestamp = get_timestamp_safe(chart_data, momentum_index)
                    market_context = get_market_context(chart_data, momentum_index, None, phases)
                    
                    # Use volatility if provided, otherwise calculate for this index
                    event_volatility = volatility if volatility is not None else calculate_atr_volatility(chart_data, momentum_index)
                    
                    # Refine confidence using normalized momentum strength and volatility
                    base_confidence = 0.5 + abs(normalized_momentum) * 10.0
                    # Adjust for volatility (higher volatility = slightly lower confidence)
                    volatility_adjustment = min(0.1, event_volatility * 2.0)
                    confidence = min(0.9, base_confidence - volatility_adjustment)
                    
                    event_strength = calculate_event_strength(confidence, bars_ago, event_volatility, recent_threshold)
                    
                    events.append(EventResult(
                        index=momentum_index,
                        timestamp=timestamp,
                        event_type="momentumShift",
                        event_subtype=direction,  # Normalized: 'bullish', 'bearish', or 'neutral'
                        confidence=confidence,
                        price=momentum.get("price"),
                        bars_ago=bars_ago,
                        is_recent=is_recent,
                        event_strength=event_strength,
                        metadata={
                            "previous_direction": prev_direction,
                            "new_direction": direction,
                            "normalized_momentum": normalized_momentum,
                            "score": momentum.get("score", 0.0),
                            "volatility": event_volatility,
                            "trend": market_context["trend"],
                            "phase": market_context["phase"]
                        }
                    ))
        
        prev_direction = direction
        prev_index = momentum_index
    
    return events


def detect_events(
    chart_data: Dict[str, Any],
    config: Optional[EventsConfig] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Detect all trading events (structure breaks, range break attempts, momentum shifts)
    Optimized with precomputed swings, momentum, phases, and volatility.
    
    Args:
        chart_data: Chart data with x, open, high, low, close arrays
        config: EventsConfig object (optional)
        **kwargs: Override config values
    
    Returns:
        Dictionary with events containing structureBreak, rangeBreakAttempt, momentumShift
    """
    if config is None:
        config = EventsConfig()
    
    # Allow kwargs to override config
    for key, value in kwargs.items():
        if hasattr(config, key):
            setattr(config, key, value)
    
    if not chart_data or not chart_data.get("close"):
        return {
            "events": {
                "structureBreak": False,
                "rangeBreakAttempt": False,
                "momentumShift": False
            },
            "eventDetails": {
                "structureBreaks": [],
                "rangeBreakAttempts": [],
                "momentumShifts": []
            }
        }
    
    # Get current index (last bar)
    current_index = len(chart_data["close"]) - 1
    
    # Precompute swings once (used for structure breaks and momentum)
    swings = []
    try:
        swings = detect_swing_structure(
            chart_data,
            timeframe=config.timeframe,
            sensitivity_factor=config.swing_sensitivity,
            detect_micro=False  # Use macro swings
        )
    except Exception as e:
        logger.warning(f"Error detecting swings: {e}")
    
    # Precompute momentum once (based on precomputed swings)
    momentum_results = []
    if len(swings) >= 2:
        try:
            momentum_results = calculate_momentum(
                swings,
                lookback=config.momentum_shift_lookback,
                use_swings=True,
                chart_data=chart_data
            )
        except Exception as e:
            logger.warning(f"Error calculating momentum: {e}")
    
    # Precompute consolidation zones once
    zones = []
    consolidation_config = ConsolidationConfig(
        loopback_period=10,
        min_consolidation_length=config.min_consolidation_length,
        max_bars_back=200
    )
    try:
        zones_data = calculate_consolidation_zones(chart_data, consolidation_config)
        zones = zones_data.get("zones", [])
    except Exception as e:
        logger.warning(f"Error calculating consolidation zones: {e}")
    
    # Precompute phases once
    phases = []
    try:
        phases_result = detect_market_phases(chart_data, None, None, {})
        if isinstance(phases_result, dict):
            phases = phases_result.get("phases", [])
        elif isinstance(phases_result, list):
            phases = phases_result
    except Exception as e:
        logger.warning(f"Error detecting phases: {e}")
    
    # Precompute volatility once (ATR-based)
    volatility = calculate_atr_volatility(chart_data, current_index)
    
    # Detect all event types using precomputed data
    structure_breaks = detect_structure_breaks(swings, chart_data, current_index, config, phases, volatility)
    range_break_attempts = detect_range_break_attempts(zones, chart_data, current_index, config, phases, volatility)
    momentum_shifts = detect_momentum_shifts(momentum_results, chart_data, current_index, config, phases, volatility)
    
    # Check if events occurred at or near current bar
    recent_threshold = config.recent_threshold
    
    has_structure_break = any(
        event.index >= current_index - recent_threshold 
        for event in structure_breaks
    )
    
    has_range_break_attempt = any(
        event.index >= current_index - recent_threshold 
        for event in range_break_attempts
    )
    
    has_momentum_shift = any(
        event.index >= current_index - recent_threshold 
        for event in momentum_shifts
    )
    
    return {
        "events": {
            "structureBreak": has_structure_break,
            "rangeBreakAttempt": has_range_break_attempt,
            "momentumShift": has_momentum_shift
        },
        "eventDetails": {
            "structureBreaks": [
                {
                    "index": event.index,
                    "timestamp": event.timestamp,
                    "subtype": event.event_subtype,
                    "confidence": event.confidence,
                    "price": event.price,
                    "barsAgo": event.bars_ago,
                    "isRecent": event.is_recent,
                    "eventStrength": event.event_strength,
                    "metadata": event.metadata
                }
                for event in structure_breaks
            ],
            "rangeBreakAttempts": [
                {
                    "index": event.index,
                    "timestamp": event.timestamp,
                    "subtype": event.event_subtype,
                    "confidence": event.confidence,
                    "price": event.price,
                    "barsAgo": event.bars_ago,
                    "isRecent": event.is_recent,
                    "eventStrength": event.event_strength,
                    "metadata": event.metadata
                }
                for event in range_break_attempts
            ],
            "momentumShifts": [
                {
                    "index": event.index,
                    "timestamp": event.timestamp,
                    "subtype": event.event_subtype,
                    "confidence": event.confidence,
                    "price": event.price,
                    "barsAgo": event.bars_ago,
                    "isRecent": event.is_recent,
                    "eventStrength": event.event_strength,
                    "metadata": event.metadata
                }
                for event in momentum_shifts
            ]
        }
    }
