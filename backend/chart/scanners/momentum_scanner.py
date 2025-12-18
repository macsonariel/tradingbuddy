"""
Momentum Detection Module - Enhanced Version
Calculates momentum with ATR normalization and advanced features

IMPROVEMENTS:
- ATR-normalized momentum (context-aware)
- Adaptive lookback periods by timeframe
- Momentum divergence detection
- Swing momentum confirmation
- Better threshold calculation
- Performance optimized

Version: 2.0 (Complete Rewrite)
"""

from typing import List, Dict, Optional, Union, Any, Tuple
import math
import statistics
import logging

logger = logging.getLogger(__name__)

# ============================================================================
# CONSTANTS
# ============================================================================

# Adaptive lookback by timeframe
TIMEFRAME_LOOKBACK_MAP = {
    "1m": 5,
    "5m": 6,
    "15m": 8,
    "30m": 9,
    "1h": 10,
    "2h": 11,
    "4h": 12,
    "6h": 13,
    "12h": 14,
    "1d": 15,
    "1w": 18,
    "1M": 20
}

# Adaptive thresholds by timeframe (as percentage)
TIMEFRAME_THRESHOLD_MAP = {
    "1m": 0.002,   # 0.2%
    "5m": 0.003,   # 0.3%
    "15m": 0.005,  # 0.5%
    "30m": 0.006,  # 0.6%
    "1h": 0.008,   # 0.8%
    "2h": 0.010,   # 1.0%
    "4h": 0.012,   # 1.2%
    "6h": 0.015,   # 1.5%
    "12h": 0.018,  # 1.8%
    "1d": 0.020,   # 2.0%
    "1w": 0.030,   # 3.0%
    "1M": 0.040    # 4.0%
}

DEFAULT_ATR_PERIOD = 14
DEFAULT_SIGMOID_STEEPNESS = 3.0  # Reduced from 10.0 for better differentiation

# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================

def validate_chart_data(chart_data: Dict[str, Any], min_length: int = 5) -> bool:
    """Validate chart data has required fields"""
    if not chart_data or not isinstance(chart_data, dict):
        return False
    
    required = ["high", "low", "close"]
    for field in required:
        if field not in chart_data or not chart_data[field]:
            return False
        if len(chart_data[field]) < min_length:
            return False
    
    return True


def get_timeframe_lookback(timeframe: str, sensitivity_factor: float = 1.0) -> int:
    """
    Get adaptive lookback period based on timeframe
    
    Args:
        timeframe: Timeframe string (1m, 5m, 1h, etc.)
        sensitivity_factor: Multiplier (< 1 = more sensitive, > 1 = less sensitive)
    
    Returns:
        Lookback period
    """
    base_lookback = TIMEFRAME_LOOKBACK_MAP.get(timeframe, 10)
    adjusted = int(base_lookback / sensitivity_factor)
    return max(2, adjusted)


def get_timeframe_threshold(timeframe: str) -> float:
    """Get adaptive threshold based on timeframe"""
    return TIMEFRAME_THRESHOLD_MAP.get(timeframe, 0.01)


# ============================================================================
# ATR CALCULATION
# ============================================================================

def calculate_atr(
    chart_data: Dict[str, Any],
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
    if not validate_chart_data(chart_data, period + 1):
        return []
    
    highs = chart_data["high"]
    lows = chart_data["low"]
    closes = chart_data["close"]
    
    # Calculate True Range
    true_ranges = [0.0]  # First candle has no previous close
    
    for i in range(1, len(highs)):
        tr1 = highs[i] - lows[i]
        tr2 = abs(highs[i] - closes[i - 1])
        tr3 = abs(lows[i] - closes[i - 1])
        true_ranges.append(max(tr1, tr2, tr3))
    
    # Calculate ATR using smoothed moving average
    atr_values = []
    
    for i in range(len(true_ranges)):
        if i < period:
            # Not enough data yet
            atr_values.append(0.0)
        else:
            # Simple moving average of true ranges
            atr = sum(true_ranges[i - period + 1:i + 1]) / period
            atr_values.append(atr)
    
    return atr_values


def safe_get_atr(
    chart_data: Dict[str, Any],
    index: int,
    atr_values: Optional[List[float]] = None,
    period: int = DEFAULT_ATR_PERIOD
) -> float:
    """
    Safely get ATR at index with fallbacks
    
    Args:
        chart_data: Chart data
        index: Index to get ATR for
        atr_values: Pre-calculated ATR values (optional)
        period: ATR period
    
    Returns:
        ATR value or fallback
    """
    # Use pre-calculated if available
    if atr_values and 0 <= index < len(atr_values):
        if atr_values[index] > 0:
            return atr_values[index]
    
    # Calculate on demand
    if not atr_values:
        atr_values = calculate_atr(chart_data, period)
        if atr_values and 0 <= index < len(atr_values):
            if atr_values[index] > 0:
                return atr_values[index]
    
    # Fallback: 1% of current price
    if "close" in chart_data and index < len(chart_data["close"]):
        return chart_data["close"][index] * 0.01
    
    return 1.0  # Last resort


# ============================================================================
# SIGMOID SCALING
# ============================================================================

def sigmoid_scale(
    value: float,
    midpoint: float = 0.0,
    steepness: float = DEFAULT_SIGMOID_STEEPNESS
) -> float:
    """
    Apply sigmoid scaling to a value for smooth score calculation
    
    Args:
        value: Input value to scale
        midpoint: Midpoint of sigmoid curve
        steepness: Steepness of sigmoid curve
    
    Returns:
        Scaled value between 0 and 1
    """
    try:
        return 1.0 / (1.0 + math.exp(-steepness * (value - midpoint)))
    except OverflowError:
        # Handle extreme values
        return 1.0 if value > midpoint else 0.0


def adaptive_sigmoid_scale(
    value: float,
    volatility: float,
    base_steepness: float = DEFAULT_SIGMOID_STEEPNESS
) -> float:
    """
    Sigmoid scaling with adaptive steepness based on volatility
    
    Higher volatility → lower steepness (more gradual)
    Lower volatility → higher steepness (more sensitive)
    """
    # Adjust steepness inversely with volatility
    adjusted_steepness = base_steepness / max(0.5, min(2.0, volatility))
    return sigmoid_scale(value, midpoint=0.0, steepness=adjusted_steepness)


# ============================================================================
# ATR-NORMALIZED MOMENTUM CALCULATION
# ============================================================================

def calculate_atr_normalized_momentum(
    chart_data: Dict[str, Any],
    timeframe: str = "1h",
    lookback: Optional[int] = None,
    atr_period: int = DEFAULT_ATR_PERIOD,
    use_sigmoid: bool = True
) -> List[Dict[str, Any]]:
    """
    Calculate momentum normalized by ATR
    
    This is the MAIN improvement - momentum is now context-aware!
    
    Args:
        chart_data: Chart data with OHLC
        timeframe: Timeframe for adaptive parameters
        lookback: Override lookback period (None = use adaptive)
        atr_period: ATR calculation period
        use_sigmoid: Use sigmoid scaling for scores
    
    Returns:
        List of momentum objects with:
        - index: Candle index
        - price: Current price
        - rawMomentum: Price change in dollars
        - normalizedMomentum: Price change in ATRs (key metric!)
        - direction: 'bullish', 'bearish', 'neutral'
        - score: 0-1 normalized score
        - timestamp: Timestamp
    """
    if not validate_chart_data(chart_data):
        logger.error("Invalid chart data for momentum calculation")
        return []
    
    closes = chart_data["close"]
    timestamps = chart_data.get("x", [])
    
    # Get adaptive lookback if not provided
    if lookback is None:
        lookback = get_timeframe_lookback(timeframe)
    
    # Get threshold for direction
    threshold = get_timeframe_threshold(timeframe)
    
    # Calculate ATR once
    atr_values = calculate_atr(chart_data, atr_period)
    
    if not atr_values:
        logger.warning("Failed to calculate ATR values")
        return []
    
    momentum_data = []
    
    for i in range(lookback, len(closes)):
        prev_price = closes[i - lookback]
        curr_price = closes[i]
        
        if prev_price <= 0 or curr_price <= 0:
            continue
        
        # Raw price change
        price_change = curr_price - prev_price
        
        # Get ATR at current index
        atr = safe_get_atr(chart_data, i, atr_values, atr_period)
        
        # Normalize by ATR (this is the key improvement!)
        if atr > 0:
            normalized_momentum = price_change / atr
        else:
            # Fallback to percentage
            normalized_momentum = price_change / prev_price
        
        # Determine direction based on ATR multiples
        # > 0.5 ATR = significant bullish
        # < -0.5 ATR = significant bearish
        atr_threshold = 0.5
        
        if normalized_momentum > atr_threshold:
            direction = "bullish"
        elif normalized_momentum < -atr_threshold:
            direction = "bearish"
        else:
            direction = "neutral"
        
        # Calculate score
        if use_sigmoid:
            # Sigmoid scaled around 0
            # Input in ATRs, output 0-1
            score = sigmoid_scale(normalized_momentum, midpoint=0.0, steepness=2.0)
        else:
            # Linear scaling
            # Clamp to reasonable range (-3 to +3 ATRs)
            clamped = max(-3.0, min(3.0, normalized_momentum))
            score = (clamped + 3.0) / 6.0  # Map to 0-1
        
        momentum_obj = {
            "index": i,
            "price": curr_price,
            "rawMomentum": price_change,
            "normalizedMomentum": normalized_momentum,  # In ATRs!
            "percentMomentum": price_change / prev_price,  # For reference
            "direction": direction,
            "score": score,
            "atr": atr,
            "timestamp": timestamps[i] if i < len(timestamps) else None
        }
        
        momentum_data.append(momentum_obj)
    
    logger.info(f"Calculated {len(momentum_data)} momentum points (ATR-normalized)")
    return momentum_data


# ============================================================================
# SWING MOMENTUM CALCULATION
# ============================================================================

def calculate_swing_momentum(
    swings: List[Dict[str, Any]],
    chart_data: Dict[str, Any],
    timeframe: str = "1h",
    lookback: Optional[int] = None
) -> List[Dict[str, Any]]:
    """
    Calculate momentum for swing points
    
    Args:
        swings: List of swing objects
        chart_data: Chart data for ATR
        timeframe: Timeframe
        lookback: Lookback period (None = adaptive)
    
    Returns:
        List of momentum objects at swing points
    """
    if not swings or not validate_chart_data(chart_data):
        return []
    
    # Get lookback
    if lookback is None:
        lookback = get_timeframe_lookback(timeframe)
    
    # Calculate ATR
    atr_values = calculate_atr(chart_data)
    
    momentum_data = []
    
    for i, swing in enumerate(swings):
        if i < lookback:
            continue  # Need history
        
        current_price = swing.get("price")
        current_index = swing.get("index")
        
        if current_price is None or current_index is None:
            continue
        
        # Find previous swing of same type
        prev_swing = None
        for j in range(i - 1, max(0, i - lookback - 1), -1):
            if swings[j].get("type") == swing.get("type"):
                prev_swing = swings[j]
                break
        
        if not prev_swing:
            continue
        
        prev_price = prev_swing.get("price")
        if prev_price is None or prev_price <= 0:
            continue
        
        # Calculate momentum
        price_change = current_price - prev_price
        
        # Get ATR
        atr = safe_get_atr(chart_data, current_index, atr_values)
        
        # Normalize by ATR
        if atr > 0:
            normalized_momentum = price_change / atr
        else:
            normalized_momentum = price_change / prev_price
        
        # Direction
        if normalized_momentum > 0.5:
            direction = "bullish"
        elif normalized_momentum < -0.5:
            direction = "bearish"
        else:
            direction = "neutral"
        
        # Score
        score = sigmoid_scale(normalized_momentum, midpoint=0.0, steepness=2.0)
        
        momentum_obj = {
            "swingIndex": i,
            "index": current_index,
            "price": current_price,
            "rawMomentum": price_change,
            "normalizedMomentum": normalized_momentum,
            "direction": direction,
            "score": score,
            "swingType": swing.get("type"),
            "timestamp": swing.get("timestamp")
        }
        
        momentum_data.append(momentum_obj)
    
    return momentum_data


# ============================================================================
# MOMENTUM DIVERGENCE DETECTION
# ============================================================================

def detect_momentum_divergences(
    swings: List[Dict[str, Any]],
    momentum_data: List[Dict[str, Any]]
) -> List[Dict[str, Any]]:
    """
    Detect bullish and bearish momentum divergences
    
    Bullish Divergence: Price LL, Momentum HL (getting stronger)
    Bearish Divergence: Price HH, Momentum LH (getting weaker)
    
    Args:
        swings: List of swing objects with structure labels
        momentum_data: List of momentum objects
    
    Returns:
        List of divergence objects
    """
    if not swings or not momentum_data:
        return []
    
    divergences = []
    
    # Create momentum lookup by index
    momentum_map = {m["index"]: m for m in momentum_data if "index" in m}
    
    # Separate highs and lows
    highs = [s for s in swings if s.get("type") == "high"]
    lows = [s for s in swings if s.get("type") == "low"]
    
    # ========================================
    # BEARISH DIVERGENCE (HH price, LH momentum)
    # ========================================
    for i in range(1, len(highs)):
        curr_high = highs[i]
        prev_high = highs[i - 1]
        
        # Price making higher high
        if curr_high.get("price", 0) > prev_high.get("price", 0):
            curr_idx = curr_high.get("index")
            prev_idx = prev_high.get("index")
            
            if curr_idx in momentum_map and prev_idx in momentum_map:
                curr_mom = momentum_map[curr_idx]
                prev_mom = momentum_map[prev_idx]
                
                # Momentum making lower high (weakening)
                if curr_mom.get("score", 0) < prev_mom.get("score", 0):
                    strength = prev_mom["score"] - curr_mom["score"]
                    
                    divergences.append({
                        "type": "bearish_divergence",
                        "swing1": prev_high,
                        "swing2": curr_high,
                        "momentum1": prev_mom,
                        "momentum2": curr_mom,
                        "strength": strength,
                        "priceChange": curr_high["price"] - prev_high["price"],
                        "momentumChange": curr_mom["score"] - prev_mom["score"]
                    })
    
    # ========================================
    # BULLISH DIVERGENCE (LL price, HL momentum)
    # ========================================
    for i in range(1, len(lows)):
        curr_low = lows[i]
        prev_low = lows[i - 1]
        
        # Price making lower low
        if curr_low.get("price", 0) < prev_low.get("price", 0):
            curr_idx = curr_low.get("index")
            prev_idx = prev_low.get("index")
            
            if curr_idx in momentum_map and prev_idx in momentum_map:
                curr_mom = momentum_map[curr_idx]
                prev_mom = momentum_map[prev_idx]
                
                # Momentum making higher low (strengthening)
                if curr_mom.get("score", 0) > prev_mom.get("score", 0):
                    strength = curr_mom["score"] - prev_mom["score"]
                    
                    divergences.append({
                        "type": "bullish_divergence",
                        "swing1": prev_low,
                        "swing2": curr_low,
                        "momentum1": prev_mom,
                        "momentum2": curr_mom,
                        "strength": strength,
                        "priceChange": curr_low["price"] - prev_low["price"],
                        "momentumChange": curr_mom["score"] - prev_mom["score"]
                    })
    
    logger.info(f"Detected {len(divergences)} momentum divergences")
    return divergences


# ============================================================================
# MOMENTUM QUALITY FOR SWINGS
# ============================================================================

def score_swing_momentum_quality(
    swing: Dict[str, Any],
    momentum_data: List[Dict[str, Any]],
    lookback: int = 3
) -> float:
    """
    Score how good the momentum is at swing formation
    
    Args:
        swing: Swing object
        momentum_data: List of momentum objects
        lookback: Bars to look back for momentum confirmation
    
    Returns:
        0.0-1.0 quality score
    """
    if not swing or not momentum_data:
        return 0.0
    
    swing_index = swing.get("index")
    swing_type = swing.get("type")
    
    if swing_index is None:
        return 0.0
    
    # Find momentum around swing formation
    relevant_momentum = [
        m for m in momentum_data
        if m.get("index") is not None and
        swing_index - lookback <= m["index"] <= swing_index
    ]
    
    if not relevant_momentum:
        return 0.0
    
    # Check if momentum aligns with swing type
    avg_score = sum(m.get("score", 0.5) for m in relevant_momentum) / len(relevant_momentum)
    
    # For highs, want bullish momentum (score > 0.5)
    # For lows, want bearish momentum (score < 0.5)
    if swing_type == "high":
        # Score above 0.5 = bullish = good
        quality = avg_score
    elif swing_type == "low":
        # Score below 0.5 = bearish = good
        quality = 1.0 - avg_score
    else:
        quality = 0.5
    
    return quality


# ============================================================================
# MAIN INTERFACE FUNCTION
# ============================================================================

def calculate_momentum(
    data: Union[List[Dict], Dict[str, Any]],
    timeframe: str = "1h",
    lookback: Optional[int] = None,
    use_swings: bool = False,
    chart_data: Optional[Dict] = None,
    detect_divergences: bool = False
) -> Dict[str, Any]:
    """
    Main interface for momentum calculation
    
    Args:
        data: Chart data dict or swings list
        timeframe: Timeframe string
        lookback: Override lookback (None = adaptive)
        use_swings: If True, calculate for swings; else for candles
        chart_data: Chart data (required for swings mode)
        detect_divergences: If True, detect momentum divergences
    
    Returns:
        Dictionary with:
        - momentum: List of momentum objects
        - divergences: List of divergences (if detect_divergences=True)
        - metadata: Calculation metadata
    """
    result = {
        "momentum": [],
        "divergences": [],
        "metadata": {
            "timeframe": timeframe,
            "lookback": lookback or get_timeframe_lookback(timeframe),
            "use_swings": use_swings,
            "atr_normalized": True
        }
    }
    
    try:
        if use_swings:
            # Swing momentum
            if not isinstance(data, list):
                raise ValueError("Swing mode requires list of swings")
            if not chart_data:
                raise ValueError("Swing mode requires chart_data")
            
            result["momentum"] = calculate_swing_momentum(
                data, chart_data, timeframe, lookback
            )
            
            if detect_divergences:
                result["divergences"] = detect_momentum_divergences(
                    data, result["momentum"]
                )
        else:
            # Candle momentum
            if not isinstance(data, dict):
                raise ValueError("Candle mode requires chart data dict")
            
            result["momentum"] = calculate_atr_normalized_momentum(
                data, timeframe, lookback
            )
    
    except Exception as e:
        logger.error(f"Momentum calculation failed: {e}")
    
    return result


# ============================================================================
# EXPORTS
# ============================================================================

__all__ = [
    'calculate_momentum',
    'calculate_atr_normalized_momentum',
    'calculate_swing_momentum',
    'detect_momentum_divergences',
    'score_swing_momentum_quality',
    'calculate_atr',
    'get_timeframe_lookback',
    'get_timeframe_threshold',
]
