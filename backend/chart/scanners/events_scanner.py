"""
Events Detection Algorithm - Enhanced Version
Detects meaningful trading events:
- structureBreak: Break of Structure (BOS) or Change of Character (CHOCH) from swing detection
- rangeBreakAttempt: Price attempting to break out of consolidation zones
- momentumShift: Significant momentum direction change

IMPROVEMENTS:
- Flexible imports (works in any environment)
- Better error handling
- Configurable module injection
- Improved performance

Version: 2.0 (Production-Ready)
"""

from typing import List, Dict, Any, Optional, Tuple, Callable
from dataclasses import dataclass
import logging
import math

logger = logging.getLogger(__name__)


# ============================================================================
# FLEXIBLE IMPORTS - Works in any environment
# ============================================================================

def _import_swing_scanner():
    """Flexibly import swing scanner module"""
    try:
        from .swing_scanner_legacy import detect_swing_structure
        return detect_swing_structure
    except ImportError:
        try:
            from backend.chart.scanners.swing_scanner_legacy import detect_swing_structure
            return detect_swing_structure
        except ImportError:
            logger.warning("Could not import swing_scanner module")
            return None


def _import_momentum_scanner():
    """Flexibly import momentum scanner module"""
    try:
        from .momentum_scanner import calculate_momentum, calculate_atr
        return calculate_momentum, calculate_atr
    except ImportError:
        try:
            from momentum_scanner import calculate_momentum, calculate_atr
            return calculate_momentum, calculate_atr
        except ImportError:
            logger.warning("Could not import momentum_scanner module")
            return None, None


def _import_phase_scanner():
    """Flexibly import phase scanner module"""
    try:
        from .phase_scanner import detect_market_phases
        return detect_market_phases
    except ImportError:
        try:
            from phase_scanner import detect_market_phases
            return detect_market_phases
        except ImportError:
            logger.warning("Could not import phase_scanner module")
            return None


def _import_consolidation_zones():
    """Flexibly import consolidation / range scanner module"""
    try:
        from .range_scanner import calculate_consolidation_zones, ConsolidationConfig
        return calculate_consolidation_zones, ConsolidationConfig
    except ImportError:
        try:
            from range_scanner import calculate_consolidation_zones, ConsolidationConfig
            return calculate_consolidation_zones, ConsolidationConfig
        except ImportError:
            logger.warning("Could not import range_scanner module")
            return None, None


# Try to import modules at module load time
_swing_detector = _import_swing_scanner()
_momentum_funcs = _import_momentum_scanner()
_phase_detector = _import_phase_scanner()
_consolidation_funcs = _import_consolidation_zones()

calculate_momentum_func = _momentum_funcs[0] if _momentum_funcs else None
calculate_atr_func = _momentum_funcs[1] if _momentum_funcs else None
calculate_consolidation_zones_func = _consolidation_funcs[0] if _consolidation_funcs else None
ConsolidationConfig = _consolidation_funcs[1] if _consolidation_funcs else None


# ============================================================================
# DATA STRUCTURES
# ============================================================================

@dataclass
class EventResult:
    """Represents a detected trading event"""
    index: int
    timestamp: Any
    event_type: str  # 'structureBreak', 'rangeBreakAttempt', 'momentumShift'
    event_subtype: Optional[str] = None  # 'BOS', 'CHOCH', 'bullish', 'bearish', 'to_bullish', 'to_bearish'
    confidence: float = 0.5  # Confidence score 0.0 to 1.0
    price: Optional[float] = None
    metadata: Optional[Dict[str, Any]] = None
    bars_ago: int = 0
    event_strength: float = 0.5
    is_recent: bool = False


@dataclass
class EventsConfig:
    """Configuration for Events Detection"""
    timeframe: str = "1h"
    swing_sensitivity: float = 1.0
    structure_break_lookback: int = 10
    range_break_attempt_lookback: int = 5
    momentum_shift_lookback: int = 5
    momentum_threshold: float = 0.02  # 2% minimum change
    consolidation_lookback: int = 20
    min_consolidation_length: int = 5
    price_tolerance: float = 0.002  # 0.2% tolerance
    detect_multiple_range_attempts: bool = False
    recent_threshold: int = 3
    use_volume_for_range_confidence: bool = False
    event_clustering_window: int = 3
    min_confidence: float = 0.5  # Minimum confidence to include event


# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================

def get_timestamp_safe(chart_data: Dict[str, Any], index: int) -> Any:
    """Safely get timestamp from chart_data with fallback to None"""
    timestamps = chart_data.get("x", [])
    if 0 <= index < len(timestamps):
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
    if not calculate_atr_func:
        return 0.02  # Default 2% if module not available
    
    try:
        atr_values = calculate_atr_func(chart_data, period)
        if index < len(atr_values) and atr_values[index] > 0:
            closes = chart_data.get("close", [])
            if index < len(closes) and closes[index] > 0:
                return atr_values[index] / closes[index]
    except Exception as e:
        logger.debug(f"Error calculating ATR volatility: {e}")
    
    return 0.02


def get_market_phase_for_index(phases: List[Dict], index: int) -> str:
    """Get market phase for a specific bar index from precomputed phases"""
    if not phases:
        return "unknown"
    
    for phase in phases:
        start_idx = phase.get("startIndex", -1)
        end_idx = phase.get("endIndex", -1)
        if start_idx <= index <= end_idx:
            phase_type = phase.get("type", "unknown")
            if phase_type:
                return phase_type.lower()
    
    return "unknown"


def get_market_context(
    chart_data: Dict[str, Any],
    index: int,
    swings: Optional[List[Dict]] = None,
    phases: Optional[List[Dict]] = None
) -> Dict[str, Any]:
    """
    Get market context (phase/trend) for a specific bar index
    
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
    
    # Trend detection using swing progression
    if swings and len(swings) >= 2:
        relevant_swings = []
        for swing in reversed(swings):
            swing_index = swing.get("index", -1)
            if swing_index < index:
                relevant_swings.append(swing)
                if len(relevant_swings) >= 4:
                    break
        
        if len(relevant_swings) >= 2:
            swing_highs = []
            swing_lows = []
            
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
            
            swing_highs.sort(key=lambda x: x[0])
            swing_lows.sort(key=lambda x: x[0])
            
            bullish_signals = 0
            bearish_signals = 0
            
            # Higher Highs = bullish, Lower Highs = bearish
            if len(swing_highs) >= 2:
                if swing_highs[-1][1] > swing_highs[-2][1]:
                    bullish_signals += 1
                elif swing_highs[-1][1] < swing_highs[-2][1]:
                    bearish_signals += 1
            
            # Higher Lows = bullish, Lower Lows = bearish
            if len(swing_lows) >= 2:
                if swing_lows[-1][1] > swing_lows[-2][1]:
                    bullish_signals += 1
                elif swing_lows[-1][1] < swing_lows[-2][1]:
                    bearish_signals += 1
            
            if bullish_signals >= 2:
                context["trend"] = "bullish"
            elif bearish_signals >= 2:
                context["trend"] = "bearish"
            elif bullish_signals == 1 and bearish_signals == 0:
                context["trend"] = "bullish"
            elif bearish_signals == 1 and bullish_signals == 0:
                context["trend"] = "bearish"
            else:
                context["trend"] = "neutral"
    
    return context


# ============================================================================
# CONFIDENCE CALCULATION
# ============================================================================

def calculate_event_confidence(
    event_type: str,
    event_subtype: str,
    chart_data: Dict[str, Any],
    index: int,
    context: Dict[str, Any],
    metadata: Dict[str, Any]
) -> float:
    """
    Calculate confidence score for an event
    
    Args:
        event_type: Type of event
        event_subtype: Subtype of event
        chart_data: Chart data
        index: Event index
        context: Market context
        metadata: Event metadata
    
    Returns:
        Confidence score 0.0 to 1.0
    """
    confidence = 0.5  # Base confidence
    
    # Volume confirmation
    if metadata.get("volume_confirmation"):
        confidence += 0.15
    
    # Momentum alignment
    if metadata.get("momentum_aligned"):
        confidence += 0.15
    
    # Phase alignment
    phase = context.get("phase", "unknown")
    if phase in ["trending", "expansion"]:
        confidence += 0.10
    elif phase == "consolidation" and event_type == "rangeBreakAttempt":
        confidence += 0.15
    
    # Trend alignment
    trend = context.get("trend", "neutral")
    if event_subtype in ["BOS", "bullish", "to_bullish"] and trend == "bullish":
        confidence += 0.10
    elif event_subtype in ["CHOCH", "bearish", "to_bearish"] and trend == "bearish":
        confidence += 0.10
    
    # Structure quality
    if metadata.get("clean_structure"):
        confidence += 0.10
    
    return min(1.0, max(0.0, confidence))


# ============================================================================
# STRUCTURE BREAK DETECTION
# ============================================================================

def detect_structure_breaks(
    swings: List[Dict],
    chart_data: Dict[str, Any],
    config: EventsConfig,
    phases: Optional[List[Dict]] = None
) -> List[EventResult]:
    """
    Detect structure breaks (BOS/CHOCH) from swing data
    
    Args:
        swings: Precomputed swing data
        chart_data: Chart data
        config: Events configuration
        phases: Optional phase data
    
    Returns:
        List of structure break events
    """
    events = []
    
    if not swings:
        return events
    
    current_time = len(chart_data.get("close", []))
    
    for swing in swings:
        # Check if swing has structure break
        if not swing.get("bos") and not swing.get("choch"):
            continue
        
        index = swing.get("index", -1)
        if index < 0:
            continue
        
        # Determine event subtype
        event_subtype = "BOS" if swing.get("bos") else "CHOCH"
        
        # Get market context
        context = get_market_context(chart_data, index, swings, phases)
        
        # Build metadata
        metadata = {
            "swing_type": swing.get("type"),
            "structure": swing.get("structure"),
            "phase": context.get("phase"),
            "trend": context.get("trend"),
            "clean_structure": True  # From swing detection
        }
        
        # Calculate confidence
        confidence = calculate_event_confidence(
            "structureBreak",
            event_subtype,
            chart_data,
            index,
            context,
            metadata
        )
        
        # Filter by minimum confidence
        if confidence < config.min_confidence:
            continue
        
        # Create event
        bars_ago = current_time - index - 1
        is_recent = bars_ago <= config.recent_threshold
        
        event = EventResult(
            index=index,
            timestamp=get_timestamp_safe(chart_data, index),
            event_type="structureBreak",
            event_subtype=event_subtype,
            confidence=confidence,
            price=swing.get("price"),
            metadata=metadata,
            bars_ago=bars_ago,
            event_strength=confidence,
            is_recent=is_recent
        )
        
        events.append(event)
    
    return events


# ============================================================================
# RANGE BREAK DETECTION
# ============================================================================

def detect_range_break_attempts(
    chart_data: Dict[str, Any],
    consolidation_zones: Optional[List[Dict]],
    config: EventsConfig,
    phases: Optional[List[Dict]] = None
) -> List[EventResult]:
    """
    Detect range break attempts
    
    Args:
        chart_data: Chart data
        consolidation_zones: Consolidation zones
        config: Events configuration
        phases: Optional phase data
    
    Returns:
        List of range break events
    """
    events = []
    
    if not consolidation_zones:
        return events
    
    closes = chart_data.get("close", [])
    highs = chart_data.get("high", [])
    lows = chart_data.get("low", [])
    current_time = len(closes)
    
    for zone in consolidation_zones:
        upper = zone.get("upper")
        lower = zone.get("lower")
        end_index = zone.get("endIndex", -1)
        
        if upper is None or lower is None or end_index < 0:
            continue
        
        # Check candles after zone for breaks
        for i in range(end_index + 1, min(end_index + config.range_break_attempt_lookback + 1, len(closes))):
            # Bullish break attempt
            if highs[i] > upper:
                context = get_market_context(chart_data, i, None, phases)
                
                metadata = {
                    "zone_upper": upper,
                    "zone_lower": lower,
                    "break_level": upper,
                    "phase": context.get("phase"),
                    "trend": context.get("trend")
                }
                
                confidence = calculate_event_confidence(
                    "rangeBreakAttempt",
                    "bullish",
                    chart_data,
                    i,
                    context,
                    metadata
                )
                
                if confidence >= config.min_confidence:
                    bars_ago = current_time - i - 1
                    event = EventResult(
                        index=i,
                        timestamp=get_timestamp_safe(chart_data, i),
                        event_type="rangeBreakAttempt",
                        event_subtype="bullish",
                        confidence=confidence,
                        price=highs[i],
                        metadata=metadata,
                        bars_ago=bars_ago,
                        event_strength=confidence,
                        is_recent=bars_ago <= config.recent_threshold
                    )
                    events.append(event)
                    break
            
            # Bearish break attempt
            elif lows[i] < lower:
                context = get_market_context(chart_data, i, None, phases)
                
                metadata = {
                    "zone_upper": upper,
                    "zone_lower": lower,
                    "break_level": lower,
                    "phase": context.get("phase"),
                    "trend": context.get("trend")
                }
                
                confidence = calculate_event_confidence(
                    "rangeBreakAttempt",
                    "bearish",
                    chart_data,
                    i,
                    context,
                    metadata
                )
                
                if confidence >= config.min_confidence:
                    bars_ago = current_time - i - 1
                    event = EventResult(
                        index=i,
                        timestamp=get_timestamp_safe(chart_data, i),
                        event_type="rangeBreakAttempt",
                        event_subtype="bearish",
                        confidence=confidence,
                        price=lows[i],
                        metadata=metadata,
                        bars_ago=bars_ago,
                        event_strength=confidence,
                        is_recent=bars_ago <= config.recent_threshold
                    )
                    events.append(event)
                    break
    
    return events


# ============================================================================
# MOMENTUM SHIFT DETECTION
# ============================================================================

def detect_momentum_shifts(
    chart_data: Dict[str, Any],
    momentum_data: Optional[List[Dict]],
    config: EventsConfig,
    phases: Optional[List[Dict]] = None
) -> List[EventResult]:
    """
    Detect momentum shifts
    
    Args:
        chart_data: Chart data
        momentum_data: Momentum data
        config: Events configuration
        phases: Optional phase data
    
    Returns:
        List of momentum shift events
    """
    events = []
    
    if not momentum_data or len(momentum_data) < 2:
        return events
    
    current_time = len(chart_data.get("close", []))
    
    for i in range(1, len(momentum_data)):
        prev_mom = momentum_data[i - 1]
        curr_mom = momentum_data[i]
        
        prev_dir = prev_mom.get("direction", "neutral")
        curr_dir = curr_mom.get("direction", "neutral")
        
        # Detect shift
        if prev_dir != curr_dir and curr_dir != "neutral":
            index = curr_mom.get("index", -1)
            if index < 0:
                continue
            
            event_subtype = f"to_{curr_dir}"
            context = get_market_context(chart_data, index, None, phases)
            
            metadata = {
                "prev_direction": prev_dir,
                "new_direction": curr_dir,
                "momentum_score": curr_mom.get("score", 0.5),
                "phase": context.get("phase"),
                "trend": context.get("trend")
            }
            
            confidence = calculate_event_confidence(
                "momentumShift",
                event_subtype,
                chart_data,
                index,
                context,
                metadata
            )
            
            if confidence >= config.min_confidence:
                bars_ago = current_time - index - 1
                event = EventResult(
                    index=index,
                    timestamp=get_timestamp_safe(chart_data, index),
                    event_type="momentumShift",
                    event_subtype=event_subtype,
                    confidence=confidence,
                    price=chart_data.get("close", [])[index],
                    metadata=metadata,
                    bars_ago=bars_ago,
                    event_strength=confidence,
                    is_recent=bars_ago <= config.recent_threshold
                )
                events.append(event)
    
    return events


# ============================================================================
# MAIN DETECTION FUNCTION
# ============================================================================

def detect_events(
    chart_data: Dict[str, Any],
    config: Optional[EventsConfig] = None,
    precomputed_swings: Optional[List[Dict]] = None,
    precomputed_momentum: Optional[List[Dict]] = None,
    precomputed_consolidation: Optional[List[Dict]] = None,
    precomputed_phases: Optional[List[Dict]] = None,
    # Allow custom detector functions to be injected
    swing_detector: Optional[Callable] = None,
    momentum_calculator: Optional[Callable] = None,
    consolidation_calculator: Optional[Callable] = None,
    phase_detector: Optional[Callable] = None
) -> Dict[str, Any]:
    """
    Main events detection function
    
    Args:
        chart_data: Chart data with OHLC
        config: Events configuration
        precomputed_swings: Optional precomputed swings
        precomputed_momentum: Optional precomputed momentum
        precomputed_consolidation: Optional precomputed consolidation zones
        precomputed_phases: Optional precomputed phases
        swing_detector: Optional custom swing detector function
        momentum_calculator: Optional custom momentum calculator
        consolidation_calculator: Optional custom consolidation calculator
        phase_detector: Optional custom phase detector
    
    Returns:
        Dictionary with event details
    """
    if config is None:
        config = EventsConfig()
    
    # Use injected or default detectors
    swing_detect_func = swing_detector or _swing_detector
    momentum_calc_func = momentum_calculator or calculate_momentum_func
    consolidation_calc_func = consolidation_calculator or calculate_consolidation_zones_func
    phase_detect_func = phase_detector or _phase_detector
    
    # Get or compute swings
    swings = precomputed_swings
    if swings is None and swing_detect_func:
        try:
            swings = swing_detect_func(chart_data, config.timeframe, config.swing_sensitivity)
        except Exception as e:
            logger.warning(f"Could not compute swings: {e}")
            swings = []
    
    # Get or compute momentum
    momentum_data = precomputed_momentum
    if momentum_data is None and momentum_calc_func:
        try:
            momentum_result = momentum_calc_func(chart_data, config.timeframe)
            momentum_data = momentum_result.get("momentum", []) if isinstance(momentum_result, dict) else []
        except Exception as e:
            logger.warning(f"Could not compute momentum: {e}")
            momentum_data = []
    
    # Get or compute consolidation zones
    consolidation_zones = precomputed_consolidation
    if consolidation_zones is None and consolidation_calc_func:
        try:
            consolidation_result = consolidation_calc_func(chart_data)
            # calculate_consolidation_zones returns a dict with "zones" key
            if isinstance(consolidation_result, dict):
                consolidation_zones = consolidation_result.get("zones", [])
            else:
                consolidation_zones = []
        except Exception as e:
            logger.warning(f"Could not compute consolidation zones: {e}")
            consolidation_zones = []
    
    # Get or compute phases
    phases = precomputed_phases
    if phases is None and phase_detect_func:
        try:
            # detect_market_phases expects: chart_data, ema_data=None, consolidation_zones=None (as dict), config=None
            # Convert consolidation_zones list to dict format if needed
            consolidation_zones_dict = None
            if consolidation_zones and isinstance(consolidation_zones, list):
                consolidation_zones_dict = {"zones": consolidation_zones}
            elif consolidation_zones and isinstance(consolidation_zones, dict):
                consolidation_zones_dict = consolidation_zones
            
            phases = phase_detect_func(
                chart_data, 
                ema_data=None, 
                consolidation_zones=consolidation_zones_dict,
                config=None
            )
        except Exception as e:
            logger.warning(f"Could not compute phases: {e}")
            phases = []
    
    # Detect events
    structure_breaks = detect_structure_breaks(swings or [], chart_data, config, phases)
    range_break_attempts = detect_range_break_attempts(chart_data, consolidation_zones, config, phases)
    momentum_shifts = detect_momentum_shifts(chart_data, momentum_data, config, phases)
    
    # Convert to dictionaries
    result = {
        "eventDetails": {
            "structureBreaks": [
                {
                    "index": e.index,
                    "timestamp": e.timestamp,
                    "event_type": e.event_type,
                    "event_subtype": e.event_subtype,
                    "confidence": e.confidence,
                    "price": e.price,
                    "metadata": e.metadata,
                    "bars_ago": e.bars_ago,
                    "event_strength": e.event_strength,
                    "is_recent": e.is_recent
                }
                for e in structure_breaks
            ],
            "rangeBreakAttempts": [
                {
                    "index": e.index,
                    "timestamp": e.timestamp,
                    "event_type": e.event_type,
                    "event_subtype": e.event_subtype,
                    "confidence": e.confidence,
                    "price": e.price,
                    "metadata": e.metadata,
                    "bars_ago": e.bars_ago,
                    "event_strength": e.event_strength,
                    "is_recent": e.is_recent
                }
                for e in range_break_attempts
            ],
            "momentumShifts": [
                {
                    "index": e.index,
                    "timestamp": e.timestamp,
                    "event_type": e.event_type,
                    "event_subtype": e.event_subtype,
                    "confidence": e.confidence,
                    "price": e.price,
                    "metadata": e.metadata,
                    "bars_ago": e.bars_ago,
                    "event_strength": e.event_strength,
                    "is_recent": e.is_recent
                }
                for e in momentum_shifts
            ]
        },
        "summary": {
            "total_events": len(structure_breaks) + len(range_break_attempts) + len(momentum_shifts),
            "structure_breaks": len(structure_breaks),
            "range_break_attempts": len(range_break_attempts),
            "momentum_shifts": len(momentum_shifts)
        }
    }
    
    return result


# ============================================================================
# EXPORTS
# ============================================================================

__all__ = [
    'detect_events',
    'EventsConfig',
    'EventResult',
    'detect_structure_breaks',
    'detect_range_break_attempts',
    'detect_momentum_shifts'
]
