"""
Confidence Scoring Module for Swing Points and Events

This module calculates confidence scores for swing points and market structure events
by analyzing multiple market factors:
- Price movement after the swing/event (follow-through strength)
- Momentum at the swing/event point
- Volatility context (rejection strength)
- Volume confirmation
- Price rejection strength from key levels

Confidence scores range from 0.0 to 1.0 where:
- 0.0-0.3: Weak/questionable
- 0.3-0.5: Moderate
- 0.5-0.7: Strong
- 0.7-0.9: Very strong
- 0.9-1.0: Exceptional

Version: 1.0
"""

from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
import logging
import math

logger = logging.getLogger(__name__)


# ============================================================================
# CONFIGURATION
# ============================================================================

@dataclass
class ConfidenceConfig:
    """Configuration for confidence scoring"""
    # Lookback/lookforward periods for analysis
    price_followthrough_candles: int = 10  # Candles to check for price follow-through
    volume_confirmation_candles: int = 3   # Candles to check for volume spike
    momentum_window: int = 5               # Window for momentum calculation

    # Weights for different factors (must sum to 1.0)
    price_movement_weight: float = 0.35    # Weight for price follow-through
    momentum_weight: float = 0.25          # Weight for momentum strength
    volatility_weight: float = 0.20        # Weight for volatility/rejection
    volume_weight: float = 0.20            # Weight for volume confirmation

    # Thresholds
    min_followthrough_pct: float = 0.5     # Minimum % move for strong follow-through
    high_volume_threshold: float = 1.5     # Volume > 1.5x average = high
    rejection_wick_ratio: float = 0.5      # Wick/body ratio for rejection

    verbose: bool = False


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def _get_chart_value(chart_data: Dict[str, Any], field: str, index: int) -> Optional[float]:
    """Safely extract a value from chart data at given index"""
    if not chart_data or field not in chart_data:
        return None
    arr = chart_data[field]
    if not arr or index < 0 or index >= len(arr):
        return None
    try:
        return float(arr[index])
    except (ValueError, TypeError):
        return None


def _find_swing_index(chart_data: Dict[str, Any], timestamp: int) -> Optional[int]:
    """Find the index in chart_data that corresponds to a timestamp"""
    if not chart_data or "x" not in chart_data:
        return None

    xs = chart_data["x"]
    if not xs:
        return None

    # Find closest timestamp
    min_diff = float('inf')
    best_idx = None

    for i, ts in enumerate(xs):
        try:
            ts_val = int(ts) if isinstance(ts, (int, float)) else int(ts.timestamp() * 1000)
            diff = abs(ts_val - timestamp)
            if diff < min_diff:
                min_diff = diff
                best_idx = i
        except:
            continue

    return best_idx


def _calculate_atr(chart_data: Dict[str, Any], start_idx: int, period: int = 14) -> Optional[float]:
    """Calculate Average True Range at a given point"""
    if start_idx < period:
        return None

    trs = []
    for i in range(start_idx - period + 1, start_idx + 1):
        high = _get_chart_value(chart_data, "high", i)
        low = _get_chart_value(chart_data, "low", i)
        prev_close = _get_chart_value(chart_data, "close", i - 1) if i > 0 else None

        if high is None or low is None:
            continue

        if prev_close is not None:
            tr = max(high - low, abs(high - prev_close), abs(low - prev_close))
        else:
            tr = high - low

        trs.append(tr)

    return sum(trs) / len(trs) if trs else None


# ============================================================================
# SWING POINT CONFIDENCE SCORING
# ============================================================================

def calculate_swing_confidence(
    swing: Dict[str, Any],
    chart_data: Dict[str, Any],
    config: Optional[ConfidenceConfig] = None
) -> float:
    """
    Calculate confidence score for a swing point.

    Args:
        swing: Swing point dict with id, type, price, timestamp
        chart_data: Chart data with x, open, high, low, close, volume
        config: Configuration for scoring

    Returns:
        Confidence score (0.0 to 1.0)
    """
    config = config or ConfidenceConfig()

    swing_type = swing.get("type")  # "high" or "low"
    swing_price = swing.get("price")
    swing_ts = swing.get("timestamp")

    if not swing_type or swing_price is None or swing_ts is None:
        return 0.5  # Default neutral score

    # Find swing index in chart data
    swing_idx = _find_swing_index(chart_data, swing_ts)
    if swing_idx is None:
        return 0.5

    # Calculate individual components
    price_score = _score_price_followthrough(swing, swing_idx, chart_data, config)
    momentum_score = _score_momentum(swing_idx, chart_data, config)
    volatility_score = _score_volatility_rejection(swing, swing_idx, chart_data, config)
    volume_score = _score_volume(swing_idx, chart_data, config)

    # Weighted combination
    confidence = (
        price_score * config.price_movement_weight +
        momentum_score * config.momentum_weight +
        volatility_score * config.volatility_weight +
        volume_score * config.volume_weight
    )

    # Clamp to [0, 1]
    confidence = max(0.0, min(1.0, confidence))

    if config.verbose:
        logger.info(f"Swing {swing.get('id')} confidence: {confidence:.3f} "
                   f"(price={price_score:.2f}, mom={momentum_score:.2f}, "
                   f"vol={volatility_score:.2f}, vol_conf={volume_score:.2f})")

    return confidence


def _score_price_followthrough(
    swing: Dict[str, Any],
    swing_idx: int,
    chart_data: Dict[str, Any],
    config: ConfidenceConfig
) -> float:
    """
    Score based on how much price moved in the expected direction after the swing.

    For swing highs: Look for downward movement after the high
    For swing lows: Look for upward movement after the low
    """
    swing_type = swing.get("type")
    swing_price = swing.get("price")

    max_candles = config.price_followthrough_candles
    end_idx = min(swing_idx + max_candles, len(chart_data.get("close", [])) - 1)

    if end_idx <= swing_idx:
        return 0.5  # No data to check

    # Find max/min in the followthrough period
    max_move = 0.0

    for i in range(swing_idx + 1, end_idx + 1):
        price = _get_chart_value(chart_data, "close", i)
        if price is None:
            continue

        move_pct = abs((price - swing_price) / swing_price) * 100

        # Check if move is in the expected direction
        if swing_type == "high" and price < swing_price:
            # Swing high should be followed by downward movement
            max_move = max(max_move, move_pct)
        elif swing_type == "low" and price > swing_price:
            # Swing low should be followed by upward movement
            max_move = max(max_move, move_pct)

    # Score based on magnitude of move
    if max_move >= config.min_followthrough_pct * 2:
        return 1.0
    elif max_move >= config.min_followthrough_pct:
        return 0.7 + 0.3 * ((max_move - config.min_followthrough_pct) / config.min_followthrough_pct)
    else:
        return 0.3 + 0.4 * (max_move / config.min_followthrough_pct)


def _score_momentum(
    swing_idx: int,
    chart_data: Dict[str, Any],
    config: ConfidenceConfig
) -> float:
    """Score based on momentum at the swing point"""
    window = config.momentum_window

    if swing_idx < window:
        return 0.5  # Not enough data

    # Calculate rate of change over window
    start_price = _get_chart_value(chart_data, "close", swing_idx - window)
    end_price = _get_chart_value(chart_data, "close", swing_idx)

    if start_price is None or end_price is None or start_price == 0:
        return 0.5

    roc = abs((end_price - start_price) / start_price) * 100

    # Higher ROC = stronger momentum = higher confidence
    # Normalize using sigmoid
    score = 1 / (1 + math.exp(-0.5 * (roc - 2)))  # Inflection at 2%

    return score


def _score_volatility_rejection(
    swing: Dict[str, Any],
    swing_idx: int,
    chart_data: Dict[str, Any],
    config: ConfidenceConfig
) -> float:
    """
    Score based on price rejection strength (wick analysis).

    Strong rejection = long wick in the direction of swing = higher confidence
    """
    swing_type = swing.get("type")

    open_val = _get_chart_value(chart_data, "open", swing_idx)
    high_val = _get_chart_value(chart_data, "high", swing_idx)
    low_val = _get_chart_value(chart_data, "low", swing_idx)
    close_val = _get_chart_value(chart_data, "close", swing_idx)

    if None in [open_val, high_val, low_val, close_val]:
        return 0.5

    # Calculate body and wick sizes
    body_size = abs(close_val - open_val)
    total_range = high_val - low_val

    if total_range == 0:
        return 0.5

    if swing_type == "high":
        # For swing high, check upper wick (rejection from top)
        upper_wick = high_val - max(open_val, close_val)
        rejection_ratio = upper_wick / total_range if total_range > 0 else 0
    else:
        # For swing low, check lower wick (rejection from bottom)
        lower_wick = min(open_val, close_val) - low_val
        rejection_ratio = lower_wick / total_range if total_range > 0 else 0

    # Higher rejection ratio = stronger rejection = higher confidence
    # Use threshold-based scoring
    if rejection_ratio >= config.rejection_wick_ratio * 1.5:
        return 1.0
    elif rejection_ratio >= config.rejection_wick_ratio:
        return 0.7 + 0.3 * ((rejection_ratio - config.rejection_wick_ratio) / config.rejection_wick_ratio)
    else:
        return 0.3 + 0.4 * (rejection_ratio / config.rejection_wick_ratio)


def _score_volume(
    swing_idx: int,
    chart_data: Dict[str, Any],
    config: ConfidenceConfig
) -> float:
    """Score based on volume confirmation at the swing point"""
    if "volume" not in chart_data:
        return 0.5  # No volume data

    swing_volume = _get_chart_value(chart_data, "volume", swing_idx)
    if swing_volume is None or swing_volume == 0:
        return 0.5

    # Calculate average volume over previous candles
    lookback = config.volume_confirmation_candles * 3
    if swing_idx < lookback:
        return 0.5

    avg_volume = 0
    count = 0
    for i in range(swing_idx - lookback, swing_idx):
        vol = _get_chart_value(chart_data, "volume", i)
        if vol is not None:
            avg_volume += vol
            count += 1

    if count == 0 or avg_volume == 0:
        return 0.5

    avg_volume /= count
    volume_ratio = swing_volume / avg_volume

    # Higher volume = higher confidence
    if volume_ratio >= config.high_volume_threshold * 1.5:
        return 1.0
    elif volume_ratio >= config.high_volume_threshold:
        return 0.7 + 0.3 * ((volume_ratio - config.high_volume_threshold) / config.high_volume_threshold)
    elif volume_ratio >= 1.0:
        return 0.5 + 0.2 * (volume_ratio - 1.0) / (config.high_volume_threshold - 1.0)
    else:
        return 0.3 + 0.2 * volume_ratio


# ============================================================================
# EVENT CONFIDENCE SCORING
# ============================================================================

def calculate_event_confidence(
    event: Dict[str, Any],
    trigger_swing: Optional[Dict[str, Any]],
    chart_data: Dict[str, Any],
    config: Optional[ConfidenceConfig] = None
) -> float:
    """
    Calculate confidence score for a market structure event.

    Args:
        event: Event dict with event_type, direction, timestamp, trigger_price
        trigger_swing: The swing that triggered this event (if available)
        chart_data: Chart data with x, open, high, low, close, volume
        config: Configuration for scoring

    Returns:
        Confidence score (0.0 to 1.0)
    """
    config = config or ConfidenceConfig()

    event_ts = event.get("timestamp")
    trigger_price = event.get("trigger_price") or event.get("price")
    event_direction = event.get("direction")  # "bullish" or "bearish"

    if event_ts is None or trigger_price is None:
        return 0.5

    # Find event index in chart data
    event_idx = _find_swing_index(chart_data, event_ts)
    if event_idx is None:
        return 0.5

    # Calculate individual components
    price_score = _score_event_followthrough(event, event_idx, chart_data, config)
    momentum_score = _score_event_momentum(event, event_idx, chart_data, config)
    volatility_score = _score_event_volatility(event_idx, chart_data, config)
    volume_score = _score_volume(event_idx, chart_data, config)

    # If we have the trigger swing, use its confidence as a bonus
    swing_bonus = 0.0
    if trigger_swing is not None:
        swing_conf = calculate_swing_confidence(trigger_swing, chart_data, config)
        swing_bonus = (swing_conf - 0.5) * 0.2  # Bonus/penalty up to ±0.1

    # Weighted combination
    confidence = (
        price_score * config.price_movement_weight +
        momentum_score * config.momentum_weight +
        volatility_score * config.volatility_weight +
        volume_score * config.volume_weight +
        swing_bonus
    )

    # Clamp to [0, 1]
    confidence = max(0.0, min(1.0, confidence))

    if config.verbose:
        logger.info(f"Event {event.get('event_type')} confidence: {confidence:.3f} "
                   f"(price={price_score:.2f}, mom={momentum_score:.2f}, "
                   f"vol={volatility_score:.2f}, vol_conf={volume_score:.2f}, "
                   f"swing_bonus={swing_bonus:.2f})")

    return confidence


def _score_event_followthrough(
    event: Dict[str, Any],
    event_idx: int,
    chart_data: Dict[str, Any],
    config: ConfidenceConfig
) -> float:
    """
    Score based on how much price moved in the event direction after the break.

    Bullish events should be followed by upward movement
    Bearish events should be followed by downward movement
    """
    event_direction = event.get("direction")
    trigger_price = event.get("trigger_price") or event.get("price")

    max_candles = config.price_followthrough_candles
    end_idx = min(event_idx + max_candles, len(chart_data.get("close", [])) - 1)

    if end_idx <= event_idx:
        return 0.5

    # Find max move in the direction of the event
    max_move = 0.0

    for i in range(event_idx + 1, end_idx + 1):
        price = _get_chart_value(chart_data, "close", i)
        if price is None:
            continue

        move_pct = ((price - trigger_price) / trigger_price) * 100

        # Check if move is in the expected direction
        if event_direction == "bullish" and move_pct > 0:
            max_move = max(max_move, move_pct)
        elif event_direction == "bearish" and move_pct < 0:
            max_move = max(max_move, abs(move_pct))

    # Score based on magnitude
    if max_move >= config.min_followthrough_pct * 2:
        return 1.0
    elif max_move >= config.min_followthrough_pct:
        return 0.7 + 0.3 * ((max_move - config.min_followthrough_pct) / config.min_followthrough_pct)
    else:
        return 0.3 + 0.4 * (max_move / config.min_followthrough_pct)


def _score_event_momentum(
    event: Dict[str, Any],
    event_idx: int,
    chart_data: Dict[str, Any],
    config: ConfidenceConfig
) -> float:
    """Score momentum at the event point, favoring alignment with event direction"""
    window = config.momentum_window

    if event_idx < window:
        return 0.5

    start_price = _get_chart_value(chart_data, "close", event_idx - window)
    end_price = _get_chart_value(chart_data, "close", event_idx)
    event_direction = event.get("direction")

    if start_price is None or end_price is None or start_price == 0:
        return 0.5

    roc = ((end_price - start_price) / start_price) * 100

    # Check alignment with event direction
    aligned = (event_direction == "bullish" and roc > 0) or (event_direction == "bearish" and roc < 0)

    if not aligned:
        # Penalty for momentum going against event direction
        return 0.3

    # Score based on magnitude of aligned momentum
    abs_roc = abs(roc)
    score = 1 / (1 + math.exp(-0.5 * (abs_roc - 2)))  # Sigmoid

    return score


def _score_event_volatility(
    event_idx: int,
    chart_data: Dict[str, Any],
    config: ConfidenceConfig
) -> float:
    """Score volatility context - higher volatility breakouts = higher confidence"""
    atr = _calculate_atr(chart_data, event_idx, period=14)
    if atr is None:
        return 0.5

    close_price = _get_chart_value(chart_data, "close", event_idx)
    if close_price is None or close_price == 0:
        return 0.5

    atr_pct = (atr / close_price) * 100

    # Higher ATR % = higher volatility = potentially stronger moves
    # But too high can mean unstable
    # Optimal range: 1-3% for most markets
    if 1.0 <= atr_pct <= 3.0:
        return 0.8 + 0.2 * ((3.0 - abs(atr_pct - 2.0)) / 1.0)
    elif atr_pct < 1.0:
        return 0.5 + 0.3 * atr_pct  # Low volatility
    else:
        # High volatility - diminishing returns above 3%
        return max(0.4, 0.8 - 0.1 * (atr_pct - 3.0))
