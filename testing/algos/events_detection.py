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
    event_type: str  # 'structureBreak', 'rangeBreakAttempt', 'momentumShift', 'rangeState'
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
    event_clustering_window: int = 3  # Bars within which same-type events are merged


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
    
    # Enhanced trend detection using swing price progression
    # Compare swing prices to identify Higher Highs + Higher Lows (bullish) vs Lower Highs + Lower Lows (bearish)
    
    if swings and len(swings) >= 2:
        # Get last 3-4 swings before this index (need at least 2 swings of each type)
        relevant_swings = []
        for swing in reversed(swings):
            swing_index = swing.get("index", -1)
            if swing_index < index:
                relevant_swings.append(swing)
                if len(relevant_swings) >= 4:  # Get more swings to have enough highs and lows
                    break
        
        if len(relevant_swings) >= 2:
            # Separate swings into highs and lows with their indices for ordering
            swing_highs = []  # List of (index, price) tuples
            swing_lows = []   # List of (index, price) tuples
            
            for swing in relevant_swings:
                swing_type = swing.get("type", "")
                swing_price = swing.get("price")
                swing_index = swing.get("index", -1)
                if swing_price is None or swing_index < 0:
                    continue
                
                if swing_type == "high":
                    swing_highs.append((swing_index, swing_price))
                elif swing_type == "low":
                    swing_lows.append((swing_index, swing_price))
            
            # Sort by index (chronological order)
            swing_highs.sort(key=lambda x: x[0])
            swing_lows.sort(key=lambda x: x[0])
            
            # Analyze swing progression
            bullish_signals = 0
            bearish_signals = 0
            
            # Check for Higher Highs (bullish) or Lower Highs (bearish)
            if len(swing_highs) >= 2:
                # Compare consecutive highs (most recent vs previous)
                recent_high = swing_highs[-1][1]  # Most recent high price
                previous_high = swing_highs[-2][1]  # Previous high price
                
                if recent_high > previous_high:
                    bullish_signals += 1  # Higher High
                elif recent_high < previous_high:
                    bearish_signals += 1  # Lower High
            
            # Check for Higher Lows (bullish) or Lower Lows (bearish)
            if len(swing_lows) >= 2:
                # Compare consecutive lows (most recent vs previous)
                recent_low = swing_lows[-1][1]  # Most recent low price
                previous_low = swing_lows[-2][1]  # Previous low price
                
                if recent_low > previous_low:
                    bullish_signals += 1  # Higher Low
                elif recent_low < previous_low:
                    bearish_signals += 1  # Lower Low
            
            # Determine trend based on swing structure
            # Need both Higher Highs + Higher Lows for bullish, or Lower Highs + Lower Lows for bearish
            if bullish_signals >= 2:
                context["trend"] = "bullish"  # Higher Highs + Higher Lows
            elif bearish_signals >= 2:
                context["trend"] = "bearish"  # Lower Highs + Lower Lows
            elif bullish_signals == 1 and bearish_signals == 0:
                context["trend"] = "bullish"  # Partial bullish structure
            elif bearish_signals == 1 and bullish_signals == 0:
                context["trend"] = "bearish"  # Partial bearish structure
            else:
                context["trend"] = "neutral"  # Mixed or insufficient structure
        else:
            # Fallback: use price change if insufficient swings
            if index >= 5:
                recent_closes = closes[max(0, index - 5):index + 1]
                if len(recent_closes) >= 2:
                    price_change = (recent_closes[-1] - recent_closes[0]) / recent_closes[0]
                    if price_change > 0.01:  # 1% up
                        context["trend"] = "bullish"
                    elif price_change < -0.01:  # 1% down
                        context["trend"] = "bearish"
                    else:
                        context["trend"] = "neutral"
    else:
        # Fallback: use price change if no swings available
        if index >= 5:
            recent_closes = closes[max(0, index - 5):index + 1]
            if len(recent_closes) >= 2:
                price_change = (recent_closes[-1] - recent_closes[0]) / recent_closes[0]
                if price_change > 0.01:  # 1% up
                    context["trend"] = "bullish"
                elif price_change < -0.01:  # 1% down
                    context["trend"] = "bearish"
                else:
                    context["trend"] = "neutral"
    
    return context


def get_market_context_cached(
    index: int,
    context_cache: Dict[int, Dict[str, Any]],
    chart_data: Dict[str, Any],
    swings: Optional[List[Dict]] = None,
    phases: Optional[List[Dict]] = None
) -> Dict[str, Any]:
    """
    Get market context with caching to avoid repeated calculations.
    
    Args:
        index: Bar index to get context for
        context_cache: Dictionary cache mapping index -> market context
        chart_data: Chart data with OHLC arrays
        swings: Optional precomputed swings for trend detection
        phases: Optional precomputed phases for phase detection
    
    Returns:
        Dictionary with market context information (cached if available)
    """
    # Check cache first
    if index in context_cache:
        return context_cache[index]
    
    # Calculate and cache
    context = get_market_context(chart_data, index, swings, phases)
    context_cache[index] = context
    return context


def calculate_phase_alignment_and_adjust_confidence(
    phase: str,
    event_type: str,
    event_subtype: str,
    base_confidence: float,
    direction: Optional[str] = None
) -> Tuple[float, bool]:
    """
    Calculate phase alignment and adjust confidence based on market phase.
    
    DESIGN RULE: Every directional event MUST derive both confidence and phase_alignment
    from this function to ensure consistency.
    
    Phase-aware confidence scaling:
    - Breakouts during accumulation/distribution (Pre-Uptrend/Pre-Downtrend) → lower confidence
    - Breakouts during markup/markdown (Uptrend/Downtrend) → higher confidence
    - Events in Range/Indecision → neutral or lower confidence
    
    Args:
        phase: Market phase (Uptrend, Downtrend, Pre-Uptrend, Pre-Downtrend, Range, Indecision)
        event_type: Type of event (structureBreak, rangeBreakAttempt, momentumShift)
        event_subtype: Subtype of event (BOS, CHOCH, bullish, bearish, etc.)
        base_confidence: Base confidence score before phase adjustment
        direction: Optional direction for structure breaks (bullish/bearish)
    
    Returns:
        Tuple of (adjusted_confidence, phase_alignment)
        phase_alignment: True if event aligns with phase, False otherwise
    
    Applied to:
    - BOS (Break of Structure)
    - CHOCH (Change of Character)
    - Bullish range break attempts
    - Bearish range break attempts
    - Momentum shifts (after base confidence is computed)
    """
    phase_lower = phase.lower() if phase else "unknown"
    phase_alignment = False
    confidence_adjustment = 0.0
    
    # Determine event direction
    event_direction = direction
    if not event_direction:
        if event_subtype and event_subtype.lower() in ["bullish", "bos"]:
            event_direction = "bullish"
        elif event_subtype and event_subtype.lower() in ["bearish"]:
            event_direction = "bearish"
        elif event_subtype and event_subtype.lower() == "choch":
            # CHOCH direction is in metadata, but we can infer from context
            event_direction = None  # Will be determined from metadata if available
    
    # Phase-aware confidence adjustments
    if phase_lower == "uptrend":
        # Markup phase: bullish events align, bearish events don't
        if event_direction == "bullish":
            phase_alignment = True
            confidence_adjustment = 0.1  # Higher confidence in markup
        elif event_direction == "bearish":
            phase_alignment = False
            confidence_adjustment = -0.1  # Lower confidence (counter-trend)
    
    elif phase_lower == "downtrend":
        # Markdown phase: bearish events align, bullish events don't
        if event_direction == "bearish":
            phase_alignment = True
            confidence_adjustment = 0.1  # Higher confidence in markdown
        elif event_direction == "bullish":
            phase_alignment = False
            confidence_adjustment = -0.1  # Lower confidence (counter-trend)
    
    elif phase_lower in ["pre-uptrend", "pre-downtrend"]:
        # Accumulation/Distribution phase: breakouts are less reliable
        phase_alignment = False
        confidence_adjustment = -0.15  # Lower confidence during accumulation/distribution
    
    elif phase_lower in ["range", "indecision"]:
        # Range/Indecision: events are less reliable
        phase_alignment = False
        confidence_adjustment = -0.1  # Lower confidence in ranging markets
    
    else:
        # Unknown phase: neutral
        phase_alignment = False
        confidence_adjustment = 0.0
    
    # Apply adjustment
    adjusted_confidence = base_confidence + confidence_adjustment
    adjusted_confidence = max(0.1, min(0.95, adjusted_confidence))  # Clamp between 0.1 and 0.95
    
    return adjusted_confidence, phase_alignment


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
    Calculate confidence for range break attempts based on distance from zone.
    
    DESIGN RULE: Confidence = Signal quality only.
    This function does NOT use volatility - volatility is only applied in calculate_event_strength().
    
    Args:
        break_price: Price at which break occurred
        zone_high: Zone high boundary
        zone_low: Zone low boundary
        is_upward: True if upward break, False if downward
        volume: Volume at break bar (optional)
        avg_volume: Average volume (optional)
        use_volume: Whether to use volume in confidence calculation
    
    Returns:
        Confidence score 0.0 to 1.0 (signal quality only, no volatility penalty)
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
    Calculate event strength from confidence, recency, and volatility.
    
    DESIGN RULE:
    - Confidence = Signal quality (pattern recognition, phase alignment, structure confirmation)
    - Strength = Execution quality (confidence + recency + volatility)
    
    Volatility is ONLY applied here, not in confidence calculations, to avoid double-penalization.
    Higher volatility reduces execution quality but does not affect signal quality.
    
    Args:
        confidence: Signal quality score (0.0 to 1.0) - does NOT include volatility
        bars_ago: How many bars ago the event occurred
        volatility: Current volatility level (ATR-based, normalized as percentage)
        recent_threshold: Threshold for recent events
    
    Returns:
        Combined strength score 0.0 to 1.0 (execution quality)
    """
    # Recency factor (more recent = stronger execution quality)
    recency_factor = 1.0
    if bars_ago <= recent_threshold:
        recency_factor = 1.0 - (bars_ago / (recent_threshold + 1)) * 0.2  # Up to 20% boost
    else:
        recency_factor = 1.0 - min(0.3, (bars_ago - recent_threshold) / 20.0)  # Decay for older events
    
    # Volatility adjustment (higher volatility = lower execution quality)
    # This is the ONLY place volatility affects the score
    volatility_adjustment = min(0.1, volatility * 2.0)
    
    strength = confidence * recency_factor - volatility_adjustment
    return max(0.0, min(1.0, strength))


def detect_structure_breaks(
    swings: List[Dict],
    chart_data: Dict[str, Any],
    current_index: int,
    config: EventsConfig,
    phases: Optional[List[Dict]] = None,
    volatility: Optional[float] = None,
    context_cache: Optional[Dict[int, Dict[str, Any]]] = None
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
        # Use cached context if available, otherwise calculate
        if context_cache is not None:
            market_context = get_market_context_cached(swing_index, context_cache, chart_data, swings, phases)
        else:
            market_context = get_market_context(chart_data, swing_index, swings, phases)
        
        # Use volatility if provided, otherwise calculate for this index
        event_volatility = volatility if volatility is not None else calculate_atr_volatility(chart_data, swing_index)
        
        # Normalize direction for BOS (based on swing type)
        direction = "bullish" if swing.get("type") == "high" else "bearish"
        
        # Check for BOS (Break of Structure)
        if swing.get("bos", False):
            base_confidence = 0.8  # BOS is a strong signal
            # Apply phase-aware confidence adjustment
            confidence, phase_alignment = calculate_phase_alignment_and_adjust_confidence(
                market_context["phase"], "structureBreak", "BOS", base_confidence, direction
            )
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
                    "phase_alignment": phase_alignment,
                    "volatility": event_volatility
                }
            ))
        
        # Check for CHOCH (Change of Character)
        if swing.get("choch", False):
            # Get previous trend (before the CHOCH event)
            # Find swings that occurred before this CHOCH swing
            previous_swings = [s for s in swings if s.get("index", -1) < swing_index]
            previous_context_index = max(0, swing_index - 10)  # Look back further for context
            
            # Get market context from before the CHOCH using previous swings
            # Use cached context if available (though previous_context_index may differ from swing_index)
            if context_cache is not None and previous_context_index in context_cache:
                previous_market_context = context_cache[previous_context_index]
            else:
                previous_market_context = get_market_context(
                    chart_data, 
                    previous_context_index, 
                    previous_swings,  # Only use swings before CHOCH
                    phases
                )
                # Cache it for potential future use
                if context_cache is not None:
                    context_cache[previous_context_index] = previous_market_context
            previous_trend = previous_market_context.get("trend", "neutral")
            
            # Determine new trend direction based on structure break
            # High break = bullish structure, Low break = bearish structure
            new_trend = "bullish" if swing.get("type") == "high" else "bearish"
            
            # CHOCH direction represents the new dominant structure direction (reversal direction)
            choch_direction = new_trend
            
            base_confidence = 0.9  # CHOCH is a very strong signal
            # Apply phase-aware confidence adjustment
            confidence, phase_alignment = calculate_phase_alignment_and_adjust_confidence(
                market_context["phase"], "structureBreak", "CHOCH", base_confidence, choch_direction
            )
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
                    "direction": choch_direction,  # New trend direction (reversal)
                    "previous_trend": previous_trend,  # Trend before CHOCH
                    "new_trend": new_trend,  # New trend after CHOCH
                    "trend": market_context["trend"],  # Current trend at CHOCH index
                    "phase": market_context["phase"],
                    "phase_alignment": phase_alignment,
                    "volatility": event_volatility
                }
            ))
    
    return events


def classify_break_type(
    break_index: int,
    zone_high: Optional[float],
    zone_low: Optional[float],
    is_upward: bool,
    closes: List[float],
    highs: List[float],
    lows: List[float],
    current_index: int,
    lookahead_bars: int = 5,
    min_acceptance_closes: int = 2
) -> Dict[str, Any]:
    """
    Classify break type: attempt, acceptance, or rejection
    
    Args:
        break_index: Index where break occurred
        zone_high: Zone high boundary
        zone_low: Zone low boundary
        is_upward: True if upward break, False if downward
        closes: List of close prices
        highs: List of high prices
        lows: List of low prices
        current_index: Current bar index (can't look ahead beyond this)
        lookahead_bars: Number of bars to look ahead for classification
        min_acceptance_closes: Minimum closes outside zone to consider acceptance
    
    Returns:
        Dictionary with break_type, closes_outside, and rejection_info
    """
    if break_index >= len(closes) or break_index >= current_index:
        return {
            "break_type": "attempt",
            "closes_outside": 0,
            "rejection_index": None,
            "distance_persistence": 0.0
        }
    
    # Determine how many bars we can look ahead
    lookahead_end = min(break_index + lookahead_bars + 1, current_index + 1, len(closes))
    
    closes_outside = 0
    rejection_index = None
    total_distance = 0.0
    distance_count = 0
    
    # Check subsequent bars after the break
    for i in range(break_index + 1, lookahead_end):
        if i >= len(closes):
            break
        
        close_price = closes[i]
        
        if is_upward and zone_high:
            # Upward break: check if close is still above zone
            if close_price > zone_high:
                closes_outside += 1
                # Track distance persistence
                distance = (close_price - zone_high) / zone_high if zone_high > 0 else 0.0
                total_distance += distance
                distance_count += 1
            else:
                # Price returned inside zone (rejection)
                rejection_index = i
                break
        elif not is_upward and zone_low:
            # Downward break: check if close is still below zone
            if close_price < zone_low:
                closes_outside += 1
                # Track distance persistence
                distance = (zone_low - close_price) / zone_low if zone_low > 0 else 0.0
                total_distance += distance
                distance_count += 1
            else:
                # Price returned inside zone (rejection)
                rejection_index = i
                break
    
    # Calculate average distance persistence
    avg_distance_persistence = total_distance / distance_count if distance_count > 0 else 0.0
    
    # Classify break type
    if rejection_index is not None:
        break_type = "rejection"
    elif closes_outside >= min_acceptance_closes:
        break_type = "acceptance"
    else:
        break_type = "attempt"  # Not enough closes outside yet, or at current bar
    
    return {
        "break_type": break_type,
        "closes_outside": closes_outside,
        "rejection_index": rejection_index,
        "distance_persistence": avg_distance_persistence
    }


def detect_range_break_attempts(
    zones: List[Dict],
    chart_data: Dict[str, Any],
    current_index: int,
    config: EventsConfig,
    phases: Optional[List[Dict]] = None,
    volatility: Optional[float] = None,
    context_cache: Optional[Dict[int, Dict[str, Any]]] = None
) -> List[EventResult]:
    """
    Detect range break attempts using precomputed consolidation zones
    Enhanced with dynamic confidence scaling, multiple attempt detection, and break type classification
    
    Args:
        zones: Precomputed consolidation zones
        chart_data: Chart data with OHLC arrays
        current_index: Current bar index
        config: EventsConfig with detection settings
        phases: Optional precomputed phases
        volatility: Optional volatility value for strength calculation
    
    Returns:
        List of EventResult objects for range break attempts with break_type metadata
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
                    # Use cached context if available, otherwise calculate
                    if context_cache is not None:
                        market_context = get_market_context_cached(i, context_cache, chart_data, None, phases)
                    else:
                        market_context = get_market_context(chart_data, i, None, phases)
                    
                    # Classify break type (attempt, acceptance, rejection)
                    break_classification = classify_break_type(
                        i, zone_high, zone_low, True,
                        closes, highs, lows, current_index
                    )
                    
                    # Calculate dynamic confidence based on distance from zone
                    volume = volumes[i] if i < len(volumes) else None
                    base_confidence = calculate_range_break_confidence(
                        highs[i], zone_high, zone_low, True,
                        volume, avg_volume, config.use_volume_for_range_confidence
                    )
                    
                    # Apply phase-aware confidence adjustment
                    confidence, phase_alignment = calculate_phase_alignment_and_adjust_confidence(
                        market_context["phase"], "rangeBreakAttempt", "bullish", base_confidence, "bullish"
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
                            "break_type": break_classification["break_type"],  # "attempt", "acceptance", or "rejection"
                            "closes_outside": break_classification["closes_outside"],
                            "rejection_index": break_classification["rejection_index"],
                            "distance_persistence": break_classification["distance_persistence"],
                            "trend": market_context["trend"],
                            "phase": market_context["phase"],
                            "phase_alignment": phase_alignment,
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
                    # Use cached context if available, otherwise calculate
                    if context_cache is not None:
                        market_context = get_market_context_cached(i, context_cache, chart_data, None, phases)
                    else:
                        market_context = get_market_context(chart_data, i, None, phases)
                    
                    # Classify break type (attempt, acceptance, rejection)
                    break_classification = classify_break_type(
                        i, zone_high, zone_low, False,
                        closes, highs, lows, current_index
                    )
                    
                    # Calculate dynamic confidence based on distance from zone
                    volume = volumes[i] if i < len(volumes) else None
                    base_confidence = calculate_range_break_confidence(
                        lows[i], zone_high, zone_low, False,
                        volume, avg_volume, config.use_volume_for_range_confidence
                    )
                    
                    # Apply phase-aware confidence adjustment
                    confidence, phase_alignment = calculate_phase_alignment_and_adjust_confidence(
                        market_context["phase"], "rangeBreakAttempt", "bearish", base_confidence, "bearish"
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
                            "break_type": break_classification["break_type"],  # "attempt", "acceptance", or "rejection"
                            "closes_outside": break_classification["closes_outside"],
                            "rejection_index": break_classification["rejection_index"],
                            "distance_persistence": break_classification["distance_persistence"],
                            "trend": market_context["trend"],
                            "phase": market_context["phase"],
                            "phase_alignment": phase_alignment,
                            "volatility": event_volatility,
                            "volume_ratio": volume / avg_volume if volume and avg_volume else None
                        }
                    ))
                    
                    if not config.detect_multiple_range_attempts:
                        downward_break_detected = True
    
    return events


def calculate_compression_strength(
    zone_high: float,
    zone_low: float,
    chart_data: Dict[str, Any],
    zone_start: int,
    zone_end: int,
    current_index: int
) -> float:
    """
    Calculate compression strength of a consolidation zone.
    
    NOTE: This uses ATR (volatility) as a reference metric to measure compression,
    but does NOT penalize confidence based on volatility. ATR is used to normalize
    the range width measurement, which is a signal quality metric, not an execution penalty.
    
    Volatility penalty is ONLY applied in calculate_event_strength().
    
    Args:
        zone_high: Zone high boundary
        zone_low: Zone low boundary
        chart_data: Chart data with OHLC arrays
        zone_start: Zone start index
        zone_end: Zone end index
        current_index: Current bar index
    
    Returns:
        Compression strength score 0.0 to 1.0 (higher = more compressed)
    """
    if zone_high <= zone_low or zone_high <= 0:
        return 0.0
    
    # Calculate range width as percentage
    range_width_pct = (zone_high - zone_low) / zone_high
    
    # Calculate average ATR over the zone period
    try:
        atr_values = calculate_atr(chart_data, period=14)
        zone_atr_values = []
        end_idx = min(zone_end + 1, len(atr_values), current_index + 1)
        for i in range(zone_start, end_idx):
            if i < len(atr_values) and atr_values[i] > 0:
                closes = chart_data.get("close", [])
                if i < len(closes) and closes[i] > 0:
                    atr_pct = atr_values[i] / closes[i]
                    zone_atr_values.append(atr_pct)
        
        if zone_atr_values:
            avg_atr_pct = sum(zone_atr_values) / len(zone_atr_values)
            # Compression strength = how much smaller the range is vs ATR
            # If range is much smaller than ATR, compression is high
            if avg_atr_pct > 0:
                compression_ratio = range_width_pct / avg_atr_pct
                # Invert: smaller ratio = higher compression
                # Normalize to 0-1 scale (range width < 0.5x ATR = strong compression)
                strength = max(0.0, min(1.0, 1.0 - (compression_ratio / 2.0)))
                return strength
    except Exception as e:
        logger.debug(f"Error calculating compression strength: {e}")
    
    # Fallback: use simple range width (smaller = more compressed)
    # Very tight ranges (< 1%) = high compression
    if range_width_pct < 0.01:
        return 0.9
    elif range_width_pct < 0.02:
        return 0.7
    elif range_width_pct < 0.03:
        return 0.5
    else:
        return 0.3


def detect_active_range_states(
    zones: List[Dict],
    chart_data: Dict[str, Any],
    current_index: int,
    config: EventsConfig,
    phases: Optional[List[Dict]] = None,
    volatility: Optional[float] = None,
    range_break_attempts: Optional[List[EventResult]] = None,
    context_cache: Optional[Dict[int, Dict[str, Any]]] = None
) -> List[EventResult]:
    """
    Detect active consolidation zones (range states) where price remains within range
    
    Args:
        zones: Precomputed consolidation zones
        chart_data: Chart data with OHLC arrays
        current_index: Current bar index
        config: EventsConfig with detection settings
        phases: Optional precomputed phases
        volatility: Optional volatility value
        range_break_attempts: List of range break attempt events (to avoid duplicates)
    
    Returns:
        List of EventResult objects for active range states
    """
    if not zones:
        return []
    
    events = []
    closes = chart_data.get("close", [])
    highs = chart_data.get("high", [])
    lows = chart_data.get("low", [])
    
    # Get indices where range breaks occurred (to exclude zones with recent breaks)
    break_indices = set()
    if range_break_attempts:
        for break_event in range_break_attempts:
            break_indices.add(break_event.index)
    
    # Check each zone for active state
    for zone_idx, zone in enumerate(zones):
        zone_start = zone.get("startIndex", 0)
        zone_end = zone.get("endIndex", 0)
        zone_high = zone.get("high")
        zone_low = zone.get("low")
        
        if zone_high is None or zone_low is None:
            continue
        
        # Only consider zones that are recent or still active
        # Zone should have ended recently or still be active
        if zone_end < current_index - config.range_break_attempt_lookback:
            continue
        
        # Check if current price is within the zone
        if current_index >= len(closes):
            continue
        
        current_close = closes[current_index]
        current_high = highs[current_index] if current_index < len(highs) else current_close
        current_low = lows[current_index] if current_index < len(lows) else current_close
        
        # Check if price is within zone boundaries (with small tolerance)
        is_within_zone = (current_low >= zone_low * (1 - config.price_tolerance) and 
                         current_high <= zone_high * (1 + config.price_tolerance))
        
        if not is_within_zone:
            continue
        
        # Check if there were any break attempts in the lookback period
        # If there were recent breaks, don't emit range state (break attempt already covers it)
        has_recent_break = False
        lookback_start = max(0, current_index - config.range_break_attempt_lookback)
        for i in range(lookback_start, current_index + 1):
            if i in break_indices:
                has_recent_break = True
                break
        
        if has_recent_break:
            continue
        
        # Calculate range duration (how long the zone has been active)
        range_duration = current_index - zone_start + 1
        
        # Calculate compression strength
        compression_strength = calculate_compression_strength(
            zone_high, zone_low, chart_data, zone_start, zone_end, current_index
        )
        
        # Only emit if zone has been active for minimum duration
        if range_duration < config.min_consolidation_length:
            continue
        
        # Create range state event
        timestamp = get_timestamp_safe(chart_data, current_index)
        # Use cached context if available, otherwise calculate
        if context_cache is not None:
            market_context = get_market_context_cached(current_index, context_cache, chart_data, None, phases)
        else:
            market_context = get_market_context(chart_data, current_index, None, phases)
        
        # Use volatility if provided, otherwise calculate for this index
        event_volatility = volatility if volatility is not None else calculate_atr_volatility(chart_data, current_index)
        
        # Confidence based on compression strength and duration
        # Longer duration + higher compression = higher confidence
        duration_factor = min(1.0, range_duration / (config.min_consolidation_length * 2))
        confidence = 0.5 + (compression_strength * 0.3) + (duration_factor * 0.2)
        confidence = min(0.9, confidence)
        
        event_strength = calculate_event_strength(confidence, 0, event_volatility, config.recent_threshold)
        
        events.append(EventResult(
            index=current_index,
            timestamp=timestamp,
            event_type="rangeState",
            event_subtype="active",
            confidence=confidence,
            price=current_close,
            bars_ago=0,
            is_recent=True,
            event_strength=event_strength,
            metadata={
                "zone_start": zone_start,
                "zone_end": zone_end,
                "range_high": zone_high,
                "range_low": zone_low,
                "range_duration": range_duration,
                "compression_strength": compression_strength,
                "related_zone_index": zone_idx,
                "trend": market_context["trend"],
                "phase": market_context["phase"],
                "volatility": event_volatility,
                "is_state": True  # Flag to distinguish state from discrete events
            }
        ))
    
    return events


def check_momentum_structure_alignment(
    momentum_index: int,
    structure_breaks: List[EventResult],
    zones: List[Dict],
    chart_data: Dict[str, Any],
    alignment_window: int = 3
) -> Dict[str, Any]:
    """
    Check if momentum shift aligns with structure breaks or is within a range
    
    Args:
        momentum_index: Index where momentum shift occurred
        structure_breaks: List of structure break events (BOS/CHOCH)
        zones: List of consolidation zones
        chart_data: Chart data with OHLC arrays
        alignment_window: Bars to look around momentum index for structure breaks
    
    Returns:
        Dictionary with alignment information
    """
    aligned_with_structure = False
    is_in_range = False
    nearby_structure_break = None
    
    # Check for nearby structure breaks (BOS/CHOCH)
    for structure_break in structure_breaks:
        break_index = structure_break.index
        # Check if structure break is within alignment window
        if abs(break_index - momentum_index) <= alignment_window:
            aligned_with_structure = True
            nearby_structure_break = {
                "index": break_index,
                "subtype": structure_break.event_subtype,
                "direction": structure_break.metadata.get("direction") if structure_break.metadata else None
            }
            break
    
    # Check if momentum shift is within a consolidation zone
    closes = chart_data.get("close", [])
    if momentum_index < len(closes):
        current_price = closes[momentum_index]
        
        for zone in zones:
            zone_start = zone.get("startIndex", 0)
            zone_end = zone.get("endIndex", 0)
            zone_high = zone.get("high")
            zone_low = zone.get("low")
            
            if zone_high is None or zone_low is None:
                continue
            
            # Check if momentum shift index is within zone boundaries
            if zone_start <= momentum_index <= zone_end:
                # Check if price is within zone
                if zone_low <= current_price <= zone_high:
                    is_in_range = True
                    break
    
    return {
        "aligned_with_structure": aligned_with_structure,
        "is_in_range": is_in_range,
        "nearby_structure_break": nearby_structure_break
    }


def detect_momentum_shifts(
    momentum_results: List[Dict],
    chart_data: Dict[str, Any],
    current_index: int,
    config: EventsConfig,
    phases: Optional[List[Dict]] = None,
    volatility: Optional[float] = None,
    structure_breaks: Optional[List[EventResult]] = None,
    zones: Optional[List[Dict]] = None,
    context_cache: Optional[Dict[int, Dict[str, Any]]] = None
) -> List[EventResult]:
    """
    Detect momentum shifts using precomputed momentum results
    Enhanced with structure alignment confirmation to reduce false positives
    
    Args:
        momentum_results: Precomputed momentum calculation results
        chart_data: Chart data with OHLC arrays
        current_index: Current bar index
        config: EventsConfig with detection settings
        phases: Optional precomputed phases
        volatility: Optional volatility value for strength calculation
        structure_breaks: Optional list of structure break events for alignment check
        zones: Optional list of consolidation zones for range detection
    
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
        normalized_momentum = momentum.get("normalizedMomentum", 0.0)
        
        # Fix direction using price delta AFTER the swing (not from swing type)
        # This ensures bullish shift = price starts moving up, bearish shift = price starts moving down
        closes = chart_data.get("close", [])
        if momentum_index >= 0 and momentum_index < len(closes):
            price_now = closes[momentum_index]
            # Get price at next bar (or current if at end)
            next_index = min(momentum_index + 1, len(closes) - 1)
            price_next = closes[next_index]
            
            price_delta = price_next - price_now
            
            if price_delta > 0:
                direction = "bullish"
            elif price_delta < 0:
                direction = "bearish"
            else:
                direction = "neutral"
        else:
            # Fallback if index is invalid
            direction = "neutral"
        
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
                    # Use cached context if available, otherwise calculate
                    if context_cache is not None:
                        market_context = get_market_context_cached(momentum_index, context_cache, chart_data, None, phases)
                    else:
                        market_context = get_market_context(chart_data, momentum_index, None, phases)
                    
                    # Check structure alignment and range context
                    alignment_info = check_momentum_structure_alignment(
                        momentum_index, 
                        structure_breaks or [], 
                        zones or [],
                        chart_data
                    )
                    aligned_with_structure = alignment_info["aligned_with_structure"]
                    is_in_range = alignment_info["is_in_range"]
                    
                    # Use volatility if provided, otherwise calculate for this index
                    event_volatility = volatility if volatility is not None else calculate_atr_volatility(chart_data, momentum_index)
                    
                    # Refine confidence using normalized momentum strength and structure alignment
                    # Note: Volatility adjustment is applied only in calculate_event_strength to avoid double counting
                    base_confidence = 0.5 + abs(normalized_momentum) * 10.0
                    
                    # Adjust confidence based on structure alignment
                    if aligned_with_structure:
                        # Momentum shift after BOS/CHOCH → higher confidence
                        base_confidence = min(0.95, base_confidence + 0.15)
                    else:
                        # Standard confidence
                        base_confidence = min(0.9, base_confidence)
                    
                    # Apply phase-aware confidence adjustment FIRST (before range penalty)
                    # This ensures phase alignment (bullish in markup, bearish in markdown) is properly rewarded
                    confidence, phase_alignment = calculate_phase_alignment_and_adjust_confidence(
                        market_context["phase"], "momentumShift", direction, base_confidence, direction
                    )
                    
                    # Apply heavy penalty for momentum shifts inside range (likely oscillation)
                    # This is applied AFTER phase adjustment to ensure range context is heavily penalized
                    if is_in_range:
                        # Momentum inside range → heavily penalized (reduces confidence significantly)
                        confidence = max(0.2, confidence - 0.25)  # Heavier penalty: -0.25 instead of -0.2
                    
                    event_strength = calculate_event_strength(confidence, bars_ago, event_volatility, recent_threshold)
                    
                    events.append(EventResult(
                        index=momentum_index,
                        timestamp=timestamp,
                        event_type="momentumShift",
                        event_subtype=f"to_{direction}",  # Transition format: 'to_bullish', 'to_bearish', or 'to_neutral'
                        confidence=confidence,
                        price=momentum.get("price"),
                        bars_ago=bars_ago,
                        is_recent=is_recent,
                        event_strength=event_strength,
                        metadata={
                            "from_direction": prev_direction,  # Previous direction before shift
                            "to_direction": direction,  # New direction after shift
                            "normalized_momentum": normalized_momentum,
                            "score": momentum.get("score", 0.0),
                            "aligned_with_structure": aligned_with_structure,
                            "is_in_range": is_in_range,
                            "nearby_structure_break": alignment_info.get("nearby_structure_break"),
                            "volatility": event_volatility,
                            "trend": market_context["trend"],
                            "phase": market_context["phase"],
                            "phase_alignment": phase_alignment
                        }
                    ))
        
        prev_direction = direction
        prev_index = momentum_index
    
    return events


def generate_event_summary(event: EventResult) -> str:
    """
    Generate a human-readable, non-technical summary of an event for AI narrative explanation.
    
    Args:
        event: EventResult to generate summary for
    
    Returns:
        Human-readable event summary string
    """
    event_type = event.event_type
    event_subtype = event.event_subtype or ""
    metadata = event.metadata or {}
    confidence = event.confidence
    
    # Determine confidence level description
    if confidence >= 0.8:
        confidence_desc = "strong"
    elif confidence >= 0.6:
        confidence_desc = "moderate"
    elif confidence >= 0.4:
        confidence_desc = "weak"
    else:
        confidence_desc = "very weak"
    
    # Structure Break summaries
    if event_type == "structureBreak":
        if event_subtype == "BOS":
            direction = metadata.get("direction", "unknown")
            phase_alignment = metadata.get("phase_alignment", False)
            
            if direction == "bullish":
                if phase_alignment:
                    return f"Price broke above a key resistance level with {confidence_desc} momentum, confirming an upward trend continuation"
                else:
                    return f"Price broke above a key resistance level with {confidence_desc} momentum, though it may be counter to the current market phase"
            elif direction == "bearish":
                if phase_alignment:
                    return f"Price broke below a key support level with {confidence_desc} momentum, confirming a downward trend continuation"
                else:
                    return f"Price broke below a key support level with {confidence_desc} momentum, though it may be counter to the current market phase"
            else:
                return f"Price broke a key market structure level with {confidence_desc} momentum"
        
        elif event_subtype == "CHOCH":
            direction = metadata.get("direction", "unknown")
            previous_trend = metadata.get("previous_trend", "unknown")
            phase_alignment = metadata.get("phase_alignment", False)
            
            if direction == "bullish":
                if phase_alignment:
                    return f"Market character changed from {previous_trend} to bullish with {confidence_desc} confirmation, indicating a potential trend reversal upward"
                else:
                    return f"Market character changed from {previous_trend} to bullish with {confidence_desc} confirmation, though context suggests caution"
            elif direction == "bearish":
                if phase_alignment:
                    return f"Market character changed from {previous_trend} to bearish with {confidence_desc} confirmation, indicating a potential trend reversal downward"
                else:
                    return f"Market character changed from {previous_trend} to bearish with {confidence_desc} confirmation, though context suggests caution"
            else:
                return f"Market character changed with {confidence_desc} confirmation, indicating a potential trend shift"
    
    # Range Break Attempt summaries
    elif event_type == "rangeBreakAttempt":
        break_type = metadata.get("break_type", "attempt")
        direction = "upward" if event_subtype == "bullish" else "downward"
        closes_outside = metadata.get("closes_outside", 0)
        phase_alignment = metadata.get("phase_alignment", False)
        
        if break_type == "acceptance":
            if phase_alignment:
                return f"Price successfully broke {direction} out of a consolidation range with {closes_outside} closes confirming the move, showing {confidence_desc} follow-through"
            else:
                return f"Price successfully broke {direction} out of a consolidation range with {closes_outside} closes confirming the move, though market phase context suggests {confidence_desc} reliability"
        elif break_type == "rejection":
            return f"Price attempted to break {direction} out of a consolidation range but failed, with price returning inside the range - indicating {confidence_desc} rejection"
        else:  # attempt
            if phase_alignment:
                return f"Price is attempting to break {direction} out of a consolidation range with {confidence_desc} initial momentum"
            else:
                return f"Price is attempting to break {direction} out of a consolidation range, though the current market phase suggests {confidence_desc} reliability"
    
    # Momentum Shift summaries
    elif event_type == "momentumShift":
        # Parse transition direction from event_subtype (format: "to_bullish", "to_bearish", "to_neutral")
        to_direction = "unknown"
        if event_subtype and event_subtype.startswith("to_"):
            to_direction = event_subtype[3:]  # Remove "to_" prefix
        else:
            # Fallback: try to get from metadata
            to_direction = metadata.get("to_direction", "unknown")
        
        from_direction = metadata.get("from_direction", "unknown")
        aligned_with_structure = metadata.get("aligned_with_structure", False)
        is_in_range = metadata.get("is_in_range", False)
        phase_alignment = metadata.get("phase_alignment", False)
        
        if to_direction == "bullish":
            if aligned_with_structure and phase_alignment:
                return f"Momentum shifted from {from_direction} to bullish with {confidence_desc} strength, aligned with recent structure breaks and market phase"
            elif aligned_with_structure:
                return f"Momentum shifted from {from_direction} to bullish with {confidence_desc} strength, following a recent structure break"
            elif is_in_range:
                return f"Momentum shifted from {from_direction} to bullish with {confidence_desc} strength, though occurring within a range suggests possible oscillation"
            else:
                return f"Momentum shifted from {from_direction} to bullish with {confidence_desc} strength"
        elif to_direction == "bearish":
            if aligned_with_structure and phase_alignment:
                return f"Momentum shifted from {from_direction} to bearish with {confidence_desc} strength, aligned with recent structure breaks and market phase"
            elif aligned_with_structure:
                return f"Momentum shifted from {from_direction} to bearish with {confidence_desc} strength, following a recent structure break"
            elif is_in_range:
                return f"Momentum shifted from {from_direction} to bearish with {confidence_desc} strength, though occurring within a range suggests possible oscillation"
            else:
                return f"Momentum shifted from {from_direction} to bearish with {confidence_desc} strength"
        else:
            return f"Momentum shifted from {from_direction} to neutral with {confidence_desc} confirmation"
    
    # Range State summaries
    elif event_type == "rangeState":
        range_duration = metadata.get("range_duration", 0)
        compression_strength = metadata.get("compression_strength", 0.0)
        phase = metadata.get("phase", "unknown")
        
        if compression_strength >= 0.7:
            compression_desc = "tight"
        elif compression_strength >= 0.4:
            compression_desc = "moderate"
        else:
            compression_desc = "wide"
        
        return f"Price is consolidating in a {compression_desc} range for {range_duration} bars, showing {confidence_desc} compression during the {phase} phase"
    
    # Default fallback
    return f"A {event_type} event occurred with {confidence_desc} confidence"


def determine_event_intent(event: EventResult) -> str:
    """
    Determine the intent of an event based on its type, subtype, and metadata.
    
    Intent categories:
    - continuation: Trend continuation signals (BOS with phase alignment, aligned momentum shifts)
    - reversal: Trend reversal signals (CHOCH)
    - expansion: Price expansion signals (range break acceptance)
    - compression: Price compression signals (rangeState)
    - failure: Failed breakout attempts (range break rejection)
    
    Args:
        event: EventResult to determine intent for
    
    Returns:
        One of: "continuation", "reversal", "expansion", "compression", "failure"
    """
    event_type = event.event_type
    event_subtype = event.event_subtype or ""
    metadata = event.metadata or {}
    
    # Structure Break intents
    if event_type == "structureBreak":
        if event_subtype == "BOS":
            # BOS with phase alignment → continuation
            phase_alignment = metadata.get("phase_alignment", False)
            if phase_alignment:
                return "continuation"
            else:
                # BOS without phase alignment could still be continuation, but weaker
                return "continuation"
        elif event_subtype == "CHOCH":
            # CHOCH → reversal
            return "reversal"
        else:
            # Unknown structure break type
            return "continuation"  # Default to continuation for structure breaks
    
    # Range Break Attempt intents
    elif event_type == "rangeBreakAttempt":
        break_type = metadata.get("break_type", "attempt")
        if break_type == "acceptance":
            # Range acceptance → expansion
            return "expansion"
        elif break_type == "rejection":
            # Range rejection → failure
            return "failure"
        else:
            # Range attempt (not yet accepted/rejected) → could be expansion or failure
            # Default to expansion as it represents intent to expand
            return "expansion"
    
    # Range State intent
    elif event_type == "rangeState":
        # RangeState → compression
        return "compression"
    
    # Momentum Shift intents
    elif event_type == "momentumShift":
        # Momentum shifts can be continuation if aligned with structure
        aligned_with_structure = metadata.get("aligned_with_structure", False)
        phase_alignment = metadata.get("phase_alignment", False)
        is_in_range = metadata.get("is_in_range", False)
        
        if aligned_with_structure and phase_alignment:
            # Aligned momentum shift → continuation
            return "continuation"
        elif is_in_range:
            # Momentum shift in range → could be oscillation, default to continuation
            return "continuation"
        else:
            # Unaligned momentum shift → could be reversal or continuation
            # Default to continuation as momentum shifts typically continue short-term moves
            return "continuation"
    
    # Default fallback
    return "continuation"


def normalize_event_metadata(
    event: EventResult,
    chart_data: Dict[str, Any],
    swings: Optional[List[Dict]] = None,
    phases: Optional[List[Dict]] = None,
    structure_breaks: Optional[List[EventResult]] = None
) -> EventResult:
    """
    Normalize event metadata to ensure base schema is present for all events.
    
    Base schema includes:
    - trend: Market trend at event index
    - phase: Market phase at event index
    - volatility: Volatility at event index
    - structure_context: Context about market structure (BOS/CHOCH nearby, etc.)
    
    Args:
        event: EventResult to normalize
        chart_data: Chart data with OHLC arrays
        swings: Optional precomputed swings for structure context
        phases: Optional precomputed phases
        structure_breaks: Optional structure break events for context
    
    Returns:
        EventResult with normalized metadata
    """
    # Get base metadata or create new dict
    metadata = event.metadata.copy() if event.metadata else {}
    
    # Ensure base fields are present
    # Reuse market_context if already calculated to avoid duplicate calls
    market_context = None
    if "trend" not in metadata or "phase" not in metadata:
        market_context = get_market_context(chart_data, event.index, swings, phases)
    
    if "trend" not in metadata:
        metadata["trend"] = market_context.get("trend", "neutral") if market_context else "neutral"
    
    if "phase" not in metadata:
        metadata["phase"] = market_context.get("phase", "unknown") if market_context else "unknown"
    
    if "volatility" not in metadata:
        metadata["volatility"] = calculate_atr_volatility(chart_data, event.index)
    
    # Add structure_context if not present
    if "structure_context" not in metadata:
        structure_context = {
            "has_recent_structure_break": False,
            "nearby_structure_breaks": []
        }
        
        # Check for nearby structure breaks
        if structure_breaks:
            for sb in structure_breaks:
                distance = abs(sb.index - event.index)
                if distance <= 5:  # Within 5 bars
                    structure_context["has_recent_structure_break"] = True
                    structure_context["nearby_structure_breaks"].append({
                        "index": sb.index,
                        "subtype": sb.event_subtype,
                        "distance": distance,
                        "direction": sb.metadata.get("direction") if sb.metadata else None
                    })
        
        # Limit to closest 3 structure breaks
        structure_context["nearby_structure_breaks"].sort(key=lambda x: x["distance"])
        structure_context["nearby_structure_breaks"] = structure_context["nearby_structure_breaks"][:3]
        
        metadata["structure_context"] = structure_context
    
    # Guarantee fields required by generate_event_summary()
    # These must be present with explicit defaults to avoid schema leaks
    
    # direction: Required for structureBreak and rangeBreakAttempt summaries
    if "direction" not in metadata:
        # Infer direction from event_subtype or event_type if available
        if event.event_type == "structureBreak":
            if event.event_subtype == "BOS":
                # BOS direction can be inferred from swing type, but default to unknown if not set
                metadata["direction"] = "unknown"
            elif event.event_subtype == "CHOCH":
                # CHOCH direction should be in metadata, but if missing, default to unknown
                metadata["direction"] = "unknown"
            else:
                metadata["direction"] = "unknown"
        elif event.event_type == "rangeBreakAttempt":
            # For range breaks, infer from subtype
            if event.event_subtype == "bullish":
                metadata["direction"] = "bullish"
            elif event.event_subtype == "bearish":
                metadata["direction"] = "bearish"
            else:
                metadata["direction"] = "unknown"
        else:
            # For other event types, direction is not applicable
            metadata["direction"] = "unknown"
    
    # phase_alignment: Required for structureBreak, rangeBreakAttempt, and momentumShift summaries
    if "phase_alignment" not in metadata:
        metadata["phase_alignment"] = False
    
    # previous_trend: Required for CHOCH summaries
    if "previous_trend" not in metadata:
        # For CHOCH events, if not present, use current trend as fallback
        # For other events, default to unknown
        if event.event_type == "structureBreak" and event.event_subtype == "CHOCH":
            # trend is already guaranteed to exist at this point (set earlier in function at line 1503-1504)
            metadata["previous_trend"] = metadata["trend"]
        else:
            metadata["previous_trend"] = "unknown"
    
    # event_intent: Derived field for AI reasoning - categorizes event intent
    # Must be calculated after all other metadata is normalized
    if "event_intent" not in metadata:
        # Create temporary event with current metadata for intent determination
        temp_event = EventResult(
            index=event.index,
            timestamp=event.timestamp,
            event_type=event.event_type,
            event_subtype=event.event_subtype,
            confidence=event.confidence,
            price=event.price,
            bars_ago=event.bars_ago,
            is_recent=event.is_recent,
            event_strength=event.event_strength,
            metadata=metadata
        )
        metadata["event_intent"] = determine_event_intent(temp_event)
    
    # Generate human-readable event summary for AI narrative explanation
    if "event_summary" not in metadata:
        # Create event with updated metadata for summary generation
        event_with_metadata = EventResult(
            index=event.index,
            timestamp=event.timestamp,
            event_type=event.event_type,
            event_subtype=event.event_subtype,
            confidence=event.confidence,
            price=event.price,
            bars_ago=event.bars_ago,
            is_recent=event.is_recent,
            event_strength=event.event_strength,
            metadata=metadata
        )
        metadata["event_summary"] = generate_event_summary(event_with_metadata)
    
    # Create normalized event
    normalized_event = EventResult(
        index=event.index,
        timestamp=event.timestamp,
        event_type=event.event_type,
        event_subtype=event.event_subtype,
        confidence=event.confidence,
        price=event.price,
        bars_ago=event.bars_ago,
        is_recent=event.is_recent,
        event_strength=event.event_strength,
        metadata=metadata
    )
    
    return normalized_event


def cluster_events(
    events: List[EventResult],
    clustering_window: int
) -> List[EventResult]:
    """
    Cluster events of the same type that occur within clustering_window bars.
    Merges events by keeping the strongest event (highest event_strength) and
    storing merged indices for traceability.
    
    Args:
        events: List of EventResult objects to cluster
        clustering_window: Number of bars within which events are merged
    
    Returns:
        List of clustered EventResult objects
    """
    if not events or clustering_window <= 0:
        return events
    
    # Sort events by index
    sorted_events = sorted(events, key=lambda e: e.index)
    
    if len(sorted_events) == 0:
        return []
    
    clustered = []
    current_cluster = [sorted_events[0]]
    
    for i in range(1, len(sorted_events)):
        current_event = sorted_events[i]
        last_clustered = current_cluster[-1]
        
        # Check if events are of the same type and within clustering window
        same_type = (current_event.event_type == last_clustered.event_type and
                    current_event.event_subtype == last_clustered.event_subtype)
        within_window = (current_event.index - last_clustered.index) <= clustering_window
        
        if same_type and within_window:
            # Add to current cluster
            current_cluster.append(current_event)
        else:
            # Finalize current cluster and start new one
            clustered.append(merge_event_cluster(current_cluster))
            current_cluster = [current_event]
    
    # Don't forget the last cluster
    if current_cluster:
        clustered.append(merge_event_cluster(current_cluster))
    
    return clustered


def merge_event_cluster(cluster: List[EventResult]) -> EventResult:
    """
    Merge a cluster of events by keeping the strongest event and storing merged indices.
    Preserves temporal context by storing merged_min_bars_ago and merged_max_bars_ago.
    
    Args:
        cluster: List of EventResult objects to merge (must be same type/subtype)
    
    Returns:
        Single EventResult representing the merged cluster
    """
    if len(cluster) == 1:
        return cluster[0]
    
    # Find the strongest event (highest event_strength)
    strongest = max(cluster, key=lambda e: e.event_strength)
    
    # Collect all indices from the cluster
    merged_indices = [e.index for e in cluster]
    merged_indices.sort()
    
    # Calculate temporal context from all events in cluster
    # bars_ago values are relative to the same current_index, so we can find min/max
    bars_ago_values = [e.bars_ago for e in cluster]
    merged_min_bars_ago = min(bars_ago_values)
    merged_max_bars_ago = max(bars_ago_values)
    
    # Create merged metadata
    merged_metadata = strongest.metadata.copy() if strongest.metadata else {}
    merged_metadata["merged_indices"] = merged_indices
    merged_metadata["merged_count"] = len(cluster)
    merged_metadata["merged_min_bars_ago"] = merged_min_bars_ago
    merged_metadata["merged_max_bars_ago"] = merged_max_bars_ago
    
    # Create merged event (using strongest event as base)
    # Keep strongest event's bars_ago and is_recent as primary, but preserve temporal context in metadata
    merged_event = EventResult(
        index=strongest.index,  # Use strongest event's index
        timestamp=strongest.timestamp,
        event_type=strongest.event_type,
        event_subtype=strongest.event_subtype,
        confidence=strongest.confidence,
        price=strongest.price,
        bars_ago=strongest.bars_ago,  # Primary: strongest event's bars_ago
        is_recent=strongest.is_recent,  # Primary: strongest event's is_recent
        event_strength=strongest.event_strength,  # Keep highest strength
        metadata=merged_metadata
    )
    
    return merged_event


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
                "momentumShift": False,
                "rangeState": False
            },
            "eventDetails": {
                "structureBreaks": [],
                "rangeBreakAttempts": [],
                "momentumShifts": [],
                "rangeStates": []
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
        # Pass None for config to use default PhaseConfig
        phases_result = detect_market_phases(chart_data, None, None, None)
        if isinstance(phases_result, dict):
            phases = phases_result.get("phases", [])
        elif isinstance(phases_result, list):
            phases = phases_result
    except Exception as e:
        logger.warning(f"Error detecting phases: {e}")
    
    # Precompute volatility once (ATR-based)
    volatility = calculate_atr_volatility(chart_data, current_index)
    
    # Create market context cache to avoid repeated calculations
    # This significantly improves performance on lower timeframes where the same index
    # may be accessed multiple times across different event detection loops
    context_cache: Dict[int, Dict[str, Any]] = {}
    
    # Detect all event types using precomputed data and context cache
    structure_breaks = detect_structure_breaks(swings, chart_data, current_index, config, phases, volatility, context_cache)
    range_break_attempts = detect_range_break_attempts(zones, chart_data, current_index, config, phases, volatility, context_cache)
    # Momentum shifts need structure breaks and zones for alignment checking
    momentum_shifts = detect_momentum_shifts(
        momentum_results, chart_data, current_index, config, phases, volatility,
        structure_breaks, zones, context_cache
    )
    # Detect active range states (zones that remain unbroken)
    range_states = detect_active_range_states(zones, chart_data, current_index, config, phases, volatility, range_break_attempts, context_cache)
    
    # Normalize metadata to ensure base schema for all events
    # Note: structure_breaks is passed to normalization for structure_context, but we normalize structure_breaks first
    structure_breaks_normalized = [normalize_event_metadata(e, chart_data, swings, phases, structure_breaks) for e in structure_breaks]
    range_break_attempts = [normalize_event_metadata(e, chart_data, swings, phases, structure_breaks_normalized) for e in range_break_attempts]
    momentum_shifts = [normalize_event_metadata(e, chart_data, swings, phases, structure_breaks_normalized) for e in momentum_shifts]
    range_states = [normalize_event_metadata(e, chart_data, swings, phases, structure_breaks_normalized) for e in range_states]
    structure_breaks = structure_breaks_normalized
    
    # Cluster events to merge duplicates within clustering window
    structure_breaks = cluster_events(structure_breaks, config.event_clustering_window)
    range_break_attempts = cluster_events(range_break_attempts, config.event_clustering_window)
    momentum_shifts = cluster_events(momentum_shifts, config.event_clustering_window)
    range_states = cluster_events(range_states, config.event_clustering_window)
    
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
    
    has_range_state = any(
        event.index >= current_index - recent_threshold 
        for event in range_states
    )
    
    return {
        "events": {
            "structureBreak": has_structure_break,
            "rangeBreakAttempt": has_range_break_attempt,
            "momentumShift": has_momentum_shift,
            "rangeState": has_range_state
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
                    "type": "momentumShift",  # Explicit type field for output contract
                    "index": event.index,
                    "timestamp": event.timestamp,
                    "subtype": event.event_subtype,  # Format: "to_bullish", "to_bearish", "to_neutral"
                    "confidence": event.confidence,
                    "price": event.price,
                    "barsAgo": event.bars_ago,
                    "isRecent": event.is_recent,
                    "eventStrength": event.event_strength,
                    "metadata": event.metadata  # Contains "from_direction" and "to_direction"
                }
                for event in momentum_shifts
            ],
            "rangeStates": [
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
                for event in range_states
            ]
        }
    }
