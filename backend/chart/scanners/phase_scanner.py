"""
Market Phase Detection Module
Detects market phases using consolidation zones and EMA indicators

Phase Types:
- Uptrend: Price is above both EMA A and EMA B (strong trend)
- Downtrend: Price is below both EMA A and EMA B (strong trend)
- Range: Market is in a consolidation zone (structured range)
- Pre-Uptrend: Price is above EMA A but below EMA B
- Pre-Downtrend: Price is below EMA A but above EMA B
- Indecision: Fallback state for bars not in trends or ranges
"""

from typing import List, Dict, Optional, Any
from dataclasses import dataclass
from typing import TypedDict
import logging

logger = logging.getLogger(__name__)

# Flexible RSI import (supports multiple locations)
def _import_rsi_calculator():
    # New preferred location in backend/chart/indicators
    try:
        from backend.chart.indicators.rsi_indicator import calculate_rsi_from_chart
        return calculate_rsi_from_chart
    except Exception:
        pass

    # Fallback to local or root-level modules for backward compatibility
    try:
        from .rsi_indicator import calculate_rsi_from_chart
        return calculate_rsi_from_chart
    except Exception:
        try:
            from rsi_indicator import calculate_rsi_from_chart
            return calculate_rsi_from_chart
        except Exception:
            pass

    logger.warning("RSI not found - using fallback")
    return None

_rsi_calculator = _import_rsi_calculator()


# TypedDict for phase results
class PhaseResult(TypedDict, total=False):
    """Phase detection result structure"""
    type: str  # 'Uptrend', 'Downtrend', 'Range', 'Pre-Uptrend', 'Pre-Downtrend', 'Indecision'
    startIndex: int  # Candle index where phase starts
    endIndex: int  # Candle index where phase ends
    confidence: float  # 0.0-1.0
    strength: float  # 0.0-1.0
    supportingSignals: Dict[str, Any]
    layer: str  # Always 'candle' since we're using candle-based detection
    startPrice: float  # Price at phase start
    endPrice: float  # Price at phase end
    high: float  # Highest price during phase
    low: float  # Lowest price during phase


@dataclass
class PhaseConfig:
    """Configuration for phase detection"""
    verbose: bool = False
    smoothing_period: int = 5  # Number of candles to average for smoothing
    min_phase_length: int = 3  # Minimum candles for a valid phase
    confidence_stabilization_bars: int = 3  # Number of bars to wait before confirming phase change


def detect_market_phases(
    chart_data: Dict[str, Any],
    ema_data: Optional[Dict[str, Any]] = None,
    consolidation_zones: Optional[Dict[str, Any]] = None,
    config: Optional[PhaseConfig] = None,
    **kwargs
) -> List[PhaseResult]:
    """
    Detect market phases from chart data using consolidation zones and EMAs
    
    Args:
        chart_data: Dictionary with 'open', 'high', 'low', 'close' arrays
        ema_data: Dictionary with 'ema1' (EMA A) and 'ema2' (EMA B) arrays
        consolidation_zones: Dictionary with 'zones' array (each zone has startIndex, endIndex, high, low)
        config: PhaseConfig object
        **kwargs: Configuration overrides
    
    Returns:
        List of PhaseResult objects with detected phases
    """
    if config is None:
        config = PhaseConfig()
    
    # Override config with kwargs
    for key, value in kwargs.items():
        if hasattr(config, key):
            setattr(config, key, value)
    
    if not chart_data or not chart_data.get("close"):
        if config.verbose:
            logger.warning("No chart data provided for phase detection")
        return []
    
    close_prices = chart_data.get("close", [])
    high_prices = chart_data.get("high", [])
    low_prices = chart_data.get("low", [])
    timestamps = chart_data.get("x", [])
    n_candles = len(close_prices)
    
    if n_candles < config.smoothing_period:
        if config.verbose:
            logger.warning(f"Not enough candles for phase detection: {n_candles} < {config.smoothing_period}")
        return []
    
    # Get EMA data
    ema_a = ema_data.get("ema1", []) if ema_data else []
    ema_b = ema_data.get("ema2", []) if ema_data else []
    
    # Get consolidation zones
    zones = consolidation_zones.get("zones", []) if consolidation_zones else []
    
    # Calculate RSI for momentum validation
    if _rsi_calculator:
        try:
            rsi_values = _rsi_calculator(chart_data, period=14)
        except Exception as e:
            logger.warning(f"RSI failed: {e}")
            rsi_values = []
    else:
        rsi_values = []
    
    # Create a map of candle indices to consolidation zones
    zone_map = {}  # candle_index -> zone
    for zone in zones:
        start_idx = zone.get("startIndex", 0)
        end_idx = zone.get("endIndex", 0)
        for idx in range(start_idx, min(end_idx + 1, n_candles)):
            zone_map[idx] = zone
    
    # Helper function to validate phase with RSI momentum check
    def validate_phase_with_rsi(phase_type: str, rsi_value: Optional[float]) -> bool:
        """
        Validate phase using RSI momentum sanity check
        
        Rules:
        - Uptrend invalid if RSI < 45
        - Downtrend invalid if RSI > 55
        - Range/Indecision valid if RSI is flat (45-55)
        """
        if rsi_value is None:
            return True  # No RSI data, allow phase
        
        if phase_type == "Uptrend":
            return rsi_value >= 45  # Uptrend invalid if RSI < 45
        elif phase_type == "Downtrend":
            return rsi_value <= 55  # Downtrend invalid if RSI > 55
        elif phase_type in ["Range", "Indecision"]:
            return 45 <= rsi_value <= 55  # Range/Indecision valid if RSI is flat (45-55)
        else:
            # Pre-Uptrend and Pre-Downtrend: more lenient validation
            return True
    
    # Helper function to calculate EMA alignment score (0.0-1.0)
    def calculate_ema_alignment(price: float, ema_a_val: float, ema_b_val: float, phase_type: str) -> float:
        """Calculate how well price aligns with EMAs for the given phase"""
        if ema_a_val is None or ema_b_val is None:
            return 0.5
        
        if phase_type == "Uptrend":
            # Both EMAs should be below price, and EMA A should be above EMA B
            if price > ema_a_val and price > ema_b_val and ema_a_val > ema_b_val:
                # Calculate alignment strength
                distance_above_a = (price - ema_a_val) / ema_a_val if ema_a_val > 0 else 0
                distance_above_b = (price - ema_b_val) / ema_b_val if ema_b_val > 0 else 0
                ema_separation = (ema_a_val - ema_b_val) / ema_b_val if ema_b_val > 0 else 0
                return min(1.0, 0.5 + distance_above_a * 0.3 + distance_above_b * 0.1 + ema_separation * 0.1)
            return 0.3
        elif phase_type == "Downtrend":
            # Both EMAs should be above price, and EMA A should be below EMA B
            if price < ema_a_val and price < ema_b_val and ema_a_val < ema_b_val:
                distance_below_a = (ema_a_val - price) / ema_a_val if ema_a_val > 0 else 0
                distance_below_b = (ema_b_val - price) / ema_b_val if ema_b_val > 0 else 0
                ema_separation = (ema_b_val - ema_a_val) / ema_a_val if ema_a_val > 0 else 0
                return min(1.0, 0.5 + distance_below_a * 0.3 + distance_below_b * 0.1 + ema_separation * 0.1)
            return 0.3
        elif phase_type == "Pre-Uptrend":
            # Price should be between EMAs, closer to EMA A
            if ema_b_val > ema_a_val and price > ema_a_val and price < ema_b_val:
                position = (price - ema_a_val) / (ema_b_val - ema_a_val) if ema_b_val != ema_a_val else 0.5
                return 0.4 + position * 0.3
            return 0.3
        elif phase_type == "Pre-Downtrend":
            # Price should be between EMAs, closer to EMA A
            if ema_a_val > ema_b_val and price < ema_a_val and price > ema_b_val:
                position = (ema_a_val - price) / (ema_a_val - ema_b_val) if ema_a_val != ema_b_val else 0.5
                return 0.4 + position * 0.3
            return 0.3
        return 0.5
    
    # Helper function to calculate EMA slope strength (0.0-1.0)
    def calculate_ema_slope_strength(i: int, ema_a: List, ema_b: List, phase_type: str, lookback: int = 5) -> float:
        """Calculate the strength of EMA slopes"""
        if i < lookback:
            return 0.5
        
        # Get EMA values for slope calculation
        ema_a_vals = [ema_a[j] for j in range(i - lookback + 1, i + 1) if j < len(ema_a) and ema_a[j] is not None]
        ema_b_vals = [ema_b[j] for j in range(i - lookback + 1, i + 1) if j < len(ema_b) and ema_b[j] is not None]
        
        if len(ema_a_vals) < 2 or len(ema_b_vals) < 2:
            return 0.5
        
        # Calculate slopes
        ema_a_slope = (ema_a_vals[-1] - ema_a_vals[0]) / ema_a_vals[0] if ema_a_vals[0] > 0 else 0
        ema_b_slope = (ema_b_vals[-1] - ema_b_vals[0]) / ema_b_vals[0] if ema_b_vals[0] > 0 else 0
        
        if phase_type == "Uptrend":
            # Both slopes should be positive
            strength = min(1.0, 0.5 + abs(ema_a_slope) * 10 + abs(ema_b_slope) * 10)
            if ema_a_slope > 0 and ema_b_slope > 0:
                return strength
            return max(0.2, strength * 0.5)
        elif phase_type == "Downtrend":
            # Both slopes should be negative
            strength = min(1.0, 0.5 + abs(ema_a_slope) * 10 + abs(ema_b_slope) * 10)
            if ema_a_slope < 0 and ema_b_slope < 0:
                return strength
            return max(0.2, strength * 0.5)
        elif phase_type in ["Pre-Uptrend", "Pre-Downtrend"]:
            # Mixed or weak slopes
            return 0.4 + (abs(ema_a_slope) + abs(ema_b_slope)) * 5
        return 0.5
    
    # Helper function to calculate consolidation quality (0.0-1.0)
    def calculate_consolidation_quality(i: int, zone_map: Dict, zones: List) -> float:
        """Calculate quality of consolidation zone"""
        if i not in zone_map:
            return 0.0  # Not in consolidation
        
        zone = zone_map[i]
        zone_length = zone.get("endIndex", 0) - zone.get("startIndex", 0) + 1
        zone_range = zone.get("high", 0) - zone.get("low", 0)
        
        # Quality based on length and tightness
        length_score = min(1.0, zone_length / 20.0)  # Prefer longer consolidations
        tightness_score = 1.0  # Could be improved with price range analysis
        
        return (length_score * 0.6 + tightness_score * 0.4)
    
    # Helper function to calculate breakout quality (0.0-1.0)
    def calculate_breakout_quality(i: int, zone_map: Dict, close_prices: List, phase_type: str) -> float:
        """Calculate quality of breakout from consolidation"""
        if i not in zone_map:
            # Check if we recently broke out
            for j in range(max(0, i - 5), i):
                if j in zone_map:
                    zone = zone_map[j]
                    breakout_up = zone.get("breakoutUp", False)
                    breakout_down = zone.get("breakoutDown", False)
                    
                    if phase_type == "Uptrend" and breakout_up:
                        return 0.8
                    elif phase_type == "Downtrend" and breakout_down:
                        return 0.8
            return 0.5  # No recent breakout
        
        # Currently in consolidation, no breakout quality
        return 0.3
    
    # Detect phases for each candle with confidence calculation and stabilization
    phases = []
    current_phase = None
    current_phase_start = None
    phase_candidates = []  # Track recent phase candidates for stabilization
    phase_confidences = []  # Track confidences for current phase
    
    for i in range(config.smoothing_period - 1, n_candles):
        # Get smoothed price (average of last smoothing_period candles)
        smoothed_price = sum(close_prices[i - config.smoothing_period + 1:i + 1]) / config.smoothing_period
        
        # Get EMA values at current candle
        ema_a_val = ema_a[i] if i < len(ema_a) and ema_a[i] is not None else None
        ema_b_val = ema_b[i] if i < len(ema_b) and ema_b[i] is not None else None
        
        # Check if current candle is in a consolidation zone
        # NOTE: We skip consolidation zones during trend detection - they'll be processed as Range phases later
        in_consolidation = i in zone_map
        
        # Determine phase for current candle (TREND PHASES ONLY - skip consolidation zones)
        phase_type = None
        
        # Skip consolidation zones during trend detection - they'll be Range phases
        if in_consolidation:
            # Skip this candle for trend detection - will be handled as Range later
            continue
        elif ema_a_val is not None and ema_b_val is not None:
            # Both EMAs are available
            if smoothed_price > ema_a_val and smoothed_price > ema_b_val:
                phase_type = "Uptrend"
            elif smoothed_price < ema_a_val and smoothed_price < ema_b_val:
                phase_type = "Downtrend"
            elif smoothed_price > ema_a_val and smoothed_price < ema_b_val:
                phase_type = "Pre-Uptrend"
            elif smoothed_price < ema_a_val and smoothed_price > ema_b_val:
                phase_type = "Pre-Downtrend"
        elif ema_a_val is not None:
            # Only EMA A is available
            if smoothed_price > ema_a_val:
                phase_type = "Pre-Uptrend"
            else:
                phase_type = "Pre-Downtrend"
        else:
            # No EMA data available
            continue
        
        # Calculate confidence components
        ema_alignment = calculate_ema_alignment(smoothed_price, ema_a_val, ema_b_val, phase_type) if ema_a_val and ema_b_val else 0.5
        ema_slope_strength_val = calculate_ema_slope_strength(i, ema_a, ema_b, phase_type) if ema_a_val and ema_b_val else 0.5
        consolidation_quality = calculate_consolidation_quality(i, zone_map, zones) if in_consolidation else 0.0
        breakout_quality = calculate_breakout_quality(i, zone_map, close_prices, phase_type) if not in_consolidation else 0.0
        
        # Calculate final confidence using weighted formula
        if phase_type == "Indecision":
            confidence = 0.3 * ema_alignment + 0.3 * ema_slope_strength_val + 0.4 * consolidation_quality
        else:
            confidence = (
                0.3 * ema_alignment +
                0.3 * ema_slope_strength_val +
                0.2 * consolidation_quality +
                0.2 * breakout_quality
            )
        
        # Clamp confidence to 0.0-1.0
        confidence = max(0.0, min(1.0, confidence))
        
        # Apply RSI momentum validation
        rsi_value = rsi_values[i] if i < len(rsi_values) else None
        if not validate_phase_with_rsi(phase_type, rsi_value):
            # Phase fails RSI validation - reduce confidence significantly or skip
            if config.verbose:
                logger.debug(f"Candle {i}: Phase {phase_type} failed RSI validation (RSI={rsi_value:.2f})")
            # Reduce confidence by 50% for invalid phases
            confidence = confidence * 0.5
            # For strict validation, you could skip this phase entirely:
            # continue
        
        # Add to phase candidates for stabilization
        phase_candidates.append(phase_type)
        phase_confidences.append(confidence)
        
        # Keep only recent candidates (sliding window)
        if len(phase_candidates) > config.confidence_stabilization_bars:
            phase_candidates.pop(0)
            phase_confidences.pop(0)
        
        # Check if we have enough candidates for stabilization
        if len(phase_candidates) >= config.confidence_stabilization_bars:
            # Check if phase is consistent across stabilization period
            if len(set(phase_candidates)) == 1:  # All same phase
                # Phase is stable
                stable_phase = phase_candidates[0]
                
                # Check if phase has changed
                if current_phase != stable_phase:
                    # Save previous phase if it was long enough
                    if current_phase is not None and current_phase_start is not None:
                        phase_length = i - config.confidence_stabilization_bars - current_phase_start
                        if phase_length >= config.min_phase_length:
                            # Validate phase with RSI (check middle of phase)
                            phase_mid_index = current_phase_start + (phase_length // 2)
                            phase_rsi = rsi_values[phase_mid_index] if phase_mid_index < len(rsi_values) else None
                            
                            # Only add phase if it passes RSI validation
                            if validate_phase_with_rsi(current_phase, phase_rsi):
                                # Calculate price information for the phase
                                phase_end_idx = i - config.confidence_stabilization_bars - 1
                                phase_start_price = close_prices[current_phase_start] if current_phase_start < len(close_prices) else None
                                phase_end_price = close_prices[phase_end_idx] if phase_end_idx < len(close_prices) else None
                                
                                # Calculate high and low during phase
                                phase_highs = [high_prices[j] for j in range(current_phase_start, phase_end_idx + 1) if j < len(high_prices) and high_prices[j] is not None]
                                phase_lows = [low_prices[j] for j in range(current_phase_start, phase_end_idx + 1) if j < len(low_prices) and low_prices[j] is not None]
                                phase_high = max(phase_highs) if phase_highs else (phase_start_price if phase_start_price else 0.0)
                                phase_low = min(phase_lows) if phase_lows else (phase_start_price if phase_start_price else 0.0)
                                
                                # Use stored confidences for the phase (before stabilization period)
                                phase_obj = {
                                    "type": current_phase,
                                    "startIndex": current_phase_start,
                                    "endIndex": phase_end_idx,
                                    "confidence": sum(phase_confidences) / len(phase_confidences) if phase_confidences else 0.8,
                                    "strength": sum(phase_confidences) / len(phase_confidences) if phase_confidences else 0.8,
                                    "supportingSignals": {
                                        "reason": f"{current_phase} phase detected",
                                        "rsi": phase_rsi
                                    },
                                    "layer": "candle",
                                    "startPrice": phase_start_price if phase_start_price else 0.0,
                                    "endPrice": phase_end_price if phase_end_price else 0.0,
                                    "high": phase_high,
                                    "low": phase_low
                                }

                                # Attach timestamp using chart_data x at start index if available
                                timestamps = chart_data.get("x", [])
                                si = current_phase_start
                                phase_obj["timestamp"] = timestamps[si] if si is not None and si < len(timestamps) else None

                                phases.append(phase_obj)
                            elif config.verbose:
                                logger.debug(f"Skipping {current_phase} phase (candles {current_phase_start}-{i - config.confidence_stabilization_bars - 1}) - failed RSI validation (RSI={phase_rsi:.2f if phase_rsi else None})")
                    
                    # Start new phase
                    current_phase = stable_phase
                    current_phase_start = i - config.confidence_stabilization_bars + 1
                    # Reset confidences for new phase
                    phase_confidences = phase_confidences[-config.confidence_stabilization_bars:]
            # else: phase not stable yet, continue waiting
        else:
            # Not enough bars yet, continue current phase or start new one
            if current_phase is None:
                current_phase = phase_type
                current_phase_start = i
    
    # Save the last phase if it exists
    if current_phase is not None and current_phase_start is not None:
        phase_length = n_candles - current_phase_start
        if phase_length >= config.min_phase_length:
            # Validate phase with RSI (check middle of phase)
            phase_mid_index = current_phase_start + (phase_length // 2)
            phase_rsi = rsi_values[phase_mid_index] if phase_mid_index < len(rsi_values) else None
            
            # Only add phase if it passes RSI validation
            if validate_phase_with_rsi(current_phase, phase_rsi):
                # Calculate average confidence for the remaining phase
                # Use confidences from the current phase period
                avg_phase_confidence = sum(phase_confidences) / len(phase_confidences) if phase_confidences else 0.8
                
                # Calculate price information for the phase
                phase_end_idx = n_candles - 1
                phase_start_price = close_prices[current_phase_start] if current_phase_start < len(close_prices) else None
                phase_end_price = close_prices[phase_end_idx] if phase_end_idx < len(close_prices) else None
                
                # Calculate high and low during phase
                phase_highs = [high_prices[j] for j in range(current_phase_start, phase_end_idx + 1) if j < len(high_prices) and high_prices[j] is not None]
                phase_lows = [low_prices[j] for j in range(current_phase_start, phase_end_idx + 1) if j < len(low_prices) and low_prices[j] is not None]
                phase_high = max(phase_highs) if phase_highs else (phase_start_price if phase_start_price else 0.0)
                phase_low = min(phase_lows) if phase_lows else (phase_start_price if phase_start_price else 0.0)
                
                phases.append({
                    "type": current_phase,
                    "startIndex": current_phase_start,
                    "endIndex": phase_end_idx,
                    "confidence": avg_phase_confidence,
                    "strength": avg_phase_confidence,
                    "supportingSignals": {
                        "reason": f"{current_phase} phase detected",
                        "rsi": phase_rsi
                    },
                    "layer": "candle",
                    "startPrice": phase_start_price if phase_start_price else 0.0,
                    "endPrice": phase_end_price if phase_end_price else 0.0,
                    "high": phase_high,
                    "low": phase_low
                    ,"timestamp": timestamps[current_phase_start] if current_phase_start is not None and current_phase_start < len(timestamps) else None
                })
            elif config.verbose:
                logger.debug(f"Skipping final {current_phase} phase (candles {current_phase_start}-{n_candles - 1}) - failed RSI validation (RSI={phase_rsi:.2f if phase_rsi else None})")
    
    # STEP 2: Convert consolidation zones to Range phases (checking for overlaps with trend phases)
    # Helper function to check if two phases overlap
    def phases_overlap(phase1_start: int, phase1_end: int, phase2_start: int, phase2_end: int) -> bool:
        """Check if two phase ranges overlap"""
        return not (phase1_end < phase2_start or phase2_end < phase1_start)
    
    # Get confirmed trend phases (Uptrend, Downtrend only - not Pre-Uptrend/Pre-Downtrend)
    trend_phases = [p for p in phases if p["type"] in ["Uptrend", "Downtrend"]]
    
    # Convert consolidation zones to Range phases
    range_phases = []
    for zone in zones:
        zone_start = zone.get("startIndex", 0)
        zone_end = zone.get("endIndex", 0)
        
        # Check if this zone overlaps with any confirmed trend phase
        overlaps_trend = False
        for trend_phase in trend_phases:
            if phases_overlap(zone_start, zone_end, trend_phase["startIndex"], trend_phase["endIndex"]):
                overlaps_trend = True
                break
        
        # Only add Range phase if it doesn't overlap with a confirmed trend
        if not overlaps_trend:
            # Calculate baseline confidence (0.5-0.7)
            zone_length = zone_end - zone_start + 1
            zone_range = zone.get("high", 0) - zone.get("low", 0)
            # Confidence based on zone length and tightness
            length_score = min(1.0, zone_length / 20.0)
            confidence = 0.5 + (length_score * 0.2)  # Range: 0.5-0.7
            
            # Calculate price information for Range phase
            zone_start_price = close_prices[zone_start] if zone_start < len(close_prices) else zone.get("low", 0)
            zone_end_price = close_prices[zone_end] if zone_end < len(close_prices) else zone.get("high", 0)
            zone_high = zone.get("high", 0)
            zone_low = zone.get("low", 0)
            
            range_phases.append({
                "type": "Range",
                "startIndex": zone_start,
                "endIndex": zone_end,
                "confidence": confidence,
                "strength": confidence,
                "supportingSignals": {
                    "reason": "Consolidation zone detected",
                    "zone_high": zone.get("high"),
                    "zone_low": zone.get("low")
                },
                "layer": "candle",
                "startPrice": zone_start_price,
                "endPrice": zone_end_price,
                "high": zone_high,
                "low": zone_low
                ,"timestamp": timestamps[zone_start] if zone_start is not None and zone_start < len(timestamps) else None
            })
    
    # Add Range phases to the phases list
    phases.extend(range_phases)
    
    # STEP 3: Fill remaining gaps with Indecision phases
    # Sort all phases by startIndex
    all_phases = sorted(phases, key=lambda p: p["startIndex"])
    
    # Find gaps and fill with Indecision
    indecision_phases = []
    covered_indices = set()
    
    # Mark all covered indices
    for phase in all_phases:
        for idx in range(phase["startIndex"], phase["endIndex"] + 1):
            covered_indices.add(idx)
    
    # Find gaps and create Indecision phases
    current_gap_start = None
    for i in range(config.smoothing_period - 1, n_candles):
        if i not in covered_indices:
            if current_gap_start is None:
                current_gap_start = i
        else:
            # End of gap
            if current_gap_start is not None:
                gap_length = i - current_gap_start
                if gap_length >= config.min_phase_length:
                    # Calculate price information for Indecision phase
                    indecision_start_price = close_prices[current_gap_start] if current_gap_start < len(close_prices) else None
                    indecision_end_price = close_prices[i - 1] if (i - 1) < len(close_prices) else None
                    indecision_highs = [high_prices[j] for j in range(current_gap_start, i) if j < len(high_prices) and high_prices[j] is not None]
                    indecision_lows = [low_prices[j] for j in range(current_gap_start, i) if j < len(low_prices) and low_prices[j] is not None]
                    indecision_high = max(indecision_highs) if indecision_highs else (indecision_start_price if indecision_start_price else 0.0)
                    indecision_low = min(indecision_lows) if indecision_lows else (indecision_start_price if indecision_start_price else 0.0)
                    
                    indecision_phases.append({
                        "type": "Indecision",
                        "startIndex": current_gap_start,
                        "endIndex": i - 1,
                        "confidence": 0.5,  # Baseline confidence for indecision
                        "strength": 0.5,
                        "supportingSignals": {
                            "reason": "Fallback state - not in trend or range"
                        },
                        "layer": "candle",
                        "startPrice": indecision_start_price if indecision_start_price else 0.0,
                        "endPrice": indecision_end_price if indecision_end_price else 0.0,
                        "high": indecision_high,
                        "low": indecision_low
                        ,"timestamp": timestamps[current_gap_start] if current_gap_start is not None and current_gap_start < len(timestamps) else None
                    })
                current_gap_start = None
    
    # Handle gap at the end
    if current_gap_start is not None:
        gap_length = n_candles - current_gap_start
        if gap_length >= config.min_phase_length:
            # Calculate price information for Indecision phase
            indecision_start_price = close_prices[current_gap_start] if current_gap_start < len(close_prices) else None
            indecision_end_price = close_prices[n_candles - 1] if (n_candles - 1) < len(close_prices) else None
            indecision_highs = [high_prices[j] for j in range(current_gap_start, n_candles) if j < len(high_prices) and high_prices[j] is not None]
            indecision_lows = [low_prices[j] for j in range(current_gap_start, n_candles) if j < len(low_prices) and low_prices[j] is not None]
            indecision_high = max(indecision_highs) if indecision_highs else (indecision_start_price if indecision_start_price else 0.0)
            indecision_low = min(indecision_lows) if indecision_lows else (indecision_start_price if indecision_start_price else 0.0)
            
            indecision_phases.append({
                "type": "Indecision",
                "startIndex": current_gap_start,
                "endIndex": n_candles - 1,
                "confidence": 0.5,
                "strength": 0.5,
                "supportingSignals": {
                    "reason": "Fallback state - not in trend or range"
                },
                "layer": "candle",
                "startPrice": indecision_start_price if indecision_start_price else 0.0,
                "endPrice": indecision_end_price if indecision_end_price else 0.0,
                "high": indecision_high,
                "low": indecision_low
                ,"timestamp": timestamps[current_gap_start] if current_gap_start is not None and current_gap_start < len(timestamps) else None
            })
    
    # Add Indecision phases
    phases.extend(indecision_phases)
    
    # Sort all phases by startIndex for final output
    phases = sorted(phases, key=lambda p: p["startIndex"])
    
    if config.verbose:
        logger.info(f"Detected {len(phases)} phases:")
        trend_count = len([p for p in phases if p["type"] in ["Uptrend", "Downtrend"]])
        range_count = len([p for p in phases if p["type"] == "Range"])
        indecision_count = len([p for p in phases if p["type"] == "Indecision"])
        logger.info(f"  Trends: {trend_count}, Ranges: {range_count}, Indecision: {indecision_count}")
        for phase in phases:
            logger.info(f"  {phase['type']}: candles {phase['startIndex']}-{phase['endIndex']}")
    
    return phases
