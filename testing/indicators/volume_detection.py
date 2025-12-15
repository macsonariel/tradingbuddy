"""
Standalone Volume Detection Module
Analyzes volume patterns for swings or candlestick data with enhanced features

Features:
- Configurable lookback period for volume analysis
- Normalized volume relative to average or previous volumes
- Volume direction detection (increasing, decreasing, neutral)
- Volume strength score (0-1) for volume intensity
- Adaptive volatility-based and percentile-based thresholds
- Standalone volume divergence detection
- Multi-timeframe volume aggregation
- Performance optimized with cumulative sums
- Fully standalone (no external dependencies except numpy)
"""

from typing import List, Dict, Optional, Union, Any, Tuple
from dataclasses import dataclass
from typing import TypedDict
import math
import logging

try:
    import numpy as np
    NUMPY_AVAILABLE = True
except ImportError:
    NUMPY_AVAILABLE = False
    import statistics


# Configure logging
logger = logging.getLogger(__name__)


# Default configuration constants
DEFAULT_LOOKBACK = 5  # Default lookback period for volume calculation
DEFAULT_VOLUME_THRESHOLD = 0.2  # Default threshold (20%) for direction detection
DEFAULT_NEUTRAL_THRESHOLD = 0.1  # Default threshold (10%) for neutral zone
DEFAULT_AVERAGE_PERIOD = 20  # Default period for calculating average volume
DEFAULT_VOLATILITY_PERIOD = 20  # Default period for volume volatility calculation
DEFAULT_VOLUME_CHANGE_WEIGHT = 0.6  # Default weight for volume change in score (60%)
DEFAULT_VOLUME_RATIO_WEIGHT = 0.4  # Default weight for volume ratio in score (40%)
DEFAULT_SIGMOID_MIDPOINT = 0.5  # Default sigmoid midpoint
DEFAULT_SIGMOID_STEEPNESS = 5.0  # Default sigmoid steepness
MIN_VOLUME_THRESHOLD = 1e-10  # Minimum volume to avoid division by zero
MIN_DATASET_SIZE_FOR_PERCENTILE = 5  # Minimum dataset size for percentile calculation


# TypedDict definitions for type safety
class VolumeResult(TypedDict, total=False):
    """Volume analysis result structure"""
    index: int
    type: str  # 'high', 'low', or 'close'
    volume: float
    rawVolumeChange: float
    normalizedVolumeChange: float
    volumeRatio: float
    direction: str  # 'increasing', 'decreasing', or 'neutral'
    score: float  # 0-1
    timestamp: Optional[Any]
    previousVolume: Optional[float]
    previousIndex: Optional[int]
    averageVolume: float


@dataclass
class VolumeConfig:
    """Configuration for volume analysis"""
    lookback: int = DEFAULT_LOOKBACK
    volume_threshold: Optional[float] = None
    neutral_threshold: Optional[float] = None
    average_period: int = DEFAULT_AVERAGE_PERIOD
    use_adaptive_thresholds: bool = True
    use_percentile_thresholds: bool = False
    percentile_high: float = 80.0
    percentile_low: float = 20.0
    use_smooth_scaling: bool = True
    sigmoid_midpoint: float = DEFAULT_SIGMOID_MIDPOINT
    sigmoid_steepness: float = DEFAULT_SIGMOID_STEEPNESS
    volume_change_weight: float = DEFAULT_VOLUME_CHANGE_WEIGHT
    volume_ratio_weight: float = DEFAULT_VOLUME_RATIO_WEIGHT
    verbose: bool = False


def _safe_divide(numerator: float, denominator: float, default: float = 0.0) -> float:
    """
    Safely divide two numbers, handling division by zero
    
    Args:
        numerator: Numerator
        denominator: Denominator
        default: Default value if division is invalid
    
    Returns:
        Result of division or default value
    """
    if denominator is None or abs(denominator) < MIN_VOLUME_THRESHOLD:
        return default
    return numerator / denominator


def _get_valid_volumes(volumes: List[Optional[float]]) -> Tuple[List[float], List[int]]:
    """
    Extract valid volumes and their indices
    
    Args:
        volumes: List of volume values (may contain None or zero)
    
    Returns:
        Tuple of (valid_volumes, valid_indices)
    """
    valid_volumes = []
    valid_indices = []
    for i, vol in enumerate(volumes):
        if vol is not None and vol > MIN_VOLUME_THRESHOLD:
            valid_volumes.append(float(vol))
            valid_indices.append(i)
    return valid_volumes, valid_indices


def calculate_volume_volatility(
    volumes: List[float],
    period: int = DEFAULT_VOLATILITY_PERIOD,
    verbose: bool = False
) -> List[float]:
    """
    Calculate standard deviation-based volatility for volumes using numpy if available
    
    Args:
        volumes: List of volume values
        period: Period for volatility calculation
        verbose: If True, log debug information
    
    Returns:
        List of volatility values (standard deviations)
    """
    if len(volumes) < period:
        if verbose:
            logger.debug(f"Insufficient data for volatility calculation: {len(volumes)} < {period}")
        return []
    
    volatilities = []
    
    if NUMPY_AVAILABLE:
        volumes_array = np.array(volumes)
        for i in range(len(volumes)):
            if i < period - 1:
                volatilities.append(0.0)
            else:
                window = volumes_array[i - period + 1:i + 1]
                valid_window = window[window > MIN_VOLUME_THRESHOLD]
                if len(valid_window) > 1:
                    std_dev = float(np.std(valid_window))
                    volatilities.append(std_dev)
                else:
                    volatilities.append(0.0)
    else:
        # Fallback to manual calculation
        for i in range(len(volumes)):
            if i < period - 1:
                volatilities.append(0.0)
            else:
                window = volumes[i - period + 1:i + 1]
                valid_volumes = [v for v in window if v > MIN_VOLUME_THRESHOLD]
                if len(valid_volumes) > 1:
                    mean = sum(valid_volumes) / len(valid_volumes)
                    variance = sum((v - mean) ** 2 for v in valid_volumes) / len(valid_volumes)
                    volatility = math.sqrt(variance)
                    volatilities.append(volatility)
                else:
                    volatilities.append(0.0)
    
    return volatilities


def calculate_percentile_thresholds(
    volumes: List[float],
    high_percentile: float = 80.0,
    low_percentile: float = 20.0,
    verbose: bool = False
) -> Tuple[float, float]:
    """
    Calculate percentile-based thresholds for volume with fallback to defaults
    
    Args:
        volumes: List of volume values
        high_percentile: High percentile for threshold (default: 80th)
        low_percentile: Low percentile for threshold (default: 20th)
        verbose: If True, log debug information
    
    Returns:
        Tuple of (high_threshold, low_threshold) as percentages
    """
    valid_volumes = [v for v in volumes if v is not None and v > MIN_VOLUME_THRESHOLD]
    
    # Ensure minimum dataset size to prevent percentile collapse
    if len(valid_volumes) < MIN_DATASET_SIZE_FOR_PERCENTILE:
        if verbose:
            logger.debug(f"Dataset too small for percentile ({len(valid_volumes)} < {MIN_DATASET_SIZE_FOR_PERCENTILE}), using defaults")
        return DEFAULT_VOLUME_THRESHOLD, DEFAULT_NEUTRAL_THRESHOLD
    
    try:
        if NUMPY_AVAILABLE:
            volumes_array = np.array(valid_volumes)
            median_volume = float(np.median(volumes_array))
            high_threshold_value = float(np.percentile(volumes_array, high_percentile))
            low_threshold_value = float(np.percentile(volumes_array, low_percentile))
        else:
            sorted_volumes = sorted(valid_volumes)
            median_volume = statistics.median(valid_volumes)
            high_idx = int(len(sorted_volumes) * high_percentile / 100.0)
            low_idx = int(len(sorted_volumes) * low_percentile / 100.0)
            high_threshold_value = sorted_volumes[min(high_idx, len(sorted_volumes) - 1)]
            low_threshold_value = sorted_volumes[max(low_idx, 0)]
        
        # Normalize to percentage of median
        if median_volume > MIN_VOLUME_THRESHOLD:
            high_pct = _safe_divide(high_threshold_value - median_volume, median_volume, DEFAULT_VOLUME_THRESHOLD)
            low_pct = _safe_divide(median_volume - low_threshold_value, median_volume, DEFAULT_NEUTRAL_THRESHOLD)
            high_pct = max(high_pct, DEFAULT_VOLUME_THRESHOLD)
            low_pct = max(low_pct, DEFAULT_NEUTRAL_THRESHOLD)
            
            if verbose:
                logger.debug(f"Percentile thresholds: high={high_pct:.4f}, low={low_pct:.4f}")
            
            return high_pct, low_pct
        else:
            if verbose:
                logger.debug("Median volume too low, using defaults")
            return DEFAULT_VOLUME_THRESHOLD, DEFAULT_NEUTRAL_THRESHOLD
    
    except Exception as e:
        if verbose:
            logger.warning(f"Error calculating percentiles: {e}, falling back to defaults")
        return DEFAULT_VOLUME_THRESHOLD, DEFAULT_NEUTRAL_THRESHOLD


def calculate_adaptive_volume_thresholds(
    volumes: List[float],
    base_threshold: float = DEFAULT_VOLUME_THRESHOLD,
    base_neutral: float = DEFAULT_NEUTRAL_THRESHOLD,
    use_percentile: bool = False,
    percentile_high: float = 80.0,
    percentile_low: float = 20.0,
    verbose: bool = False
) -> Tuple[List[float], List[float]]:
    """
    Calculate adaptive thresholds based on volume volatility or percentiles with fallback
    
    Args:
        volumes: List of volume values
        base_threshold: Base volume threshold
        base_neutral: Base neutral threshold
        use_percentile: If True, use percentile-based thresholds
        percentile_high: High percentile for threshold
        percentile_low: Low percentile for threshold
        verbose: If True, log debug information
    
    Returns:
        Tuple of (volume_thresholds, neutral_thresholds) lists
    """
    if use_percentile:
        high_threshold, low_threshold = calculate_percentile_thresholds(
            volumes, percentile_high, percentile_low, verbose
        )
        # If percentile calculation failed, fall back to volatility
        if high_threshold == DEFAULT_VOLUME_THRESHOLD and low_threshold == DEFAULT_NEUTRAL_THRESHOLD:
            if verbose:
                logger.debug("Percentile thresholds invalid, falling back to volatility-based")
            use_percentile = False
    
    if not use_percentile:
        # Use volatility-based thresholds
        volatilities = calculate_volume_volatility(volumes, verbose=verbose)
        if volatilities and len(volatilities) == len(volumes):
            thresholds = []
            neutral_thresholds = []
            
            valid_volumes = [v for v in volumes if v > MIN_VOLUME_THRESHOLD]
            if valid_volumes:
                if NUMPY_AVAILABLE:
                    median_volume = float(np.median(valid_volumes))
                else:
                    median_volume = statistics.median(valid_volumes)
            else:
                median_volume = 0.0
            
            for i, vol in enumerate(volumes):
                if i < len(volatilities) and vol is not None and vol > MIN_VOLUME_THRESHOLD:
                    if median_volume > MIN_VOLUME_THRESHOLD:
                        vol_pct = _safe_divide(volatilities[i], median_volume, base_threshold)
                        thresholds.append(max(base_threshold, vol_pct * 0.5))
                        neutral_thresholds.append(max(base_neutral, vol_pct * 0.25))
                    else:
                        thresholds.append(base_threshold)
                        neutral_thresholds.append(base_neutral)
                else:
                    thresholds.append(base_threshold)
                    neutral_thresholds.append(base_neutral)
            
            if verbose:
                logger.debug(f"Volatility-based thresholds: avg={sum(thresholds)/len(thresholds):.4f}")
            
            return thresholds, neutral_thresholds
    
    # Default: return constant thresholds
    return [base_threshold] * len(volumes), [base_neutral] * len(volumes)


def sigmoid_scale(
    value: float,
    midpoint: float = DEFAULT_SIGMOID_MIDPOINT,
    steepness: float = DEFAULT_SIGMOID_STEEPNESS
) -> float:
    """
    Apply sigmoid scaling to a value for smooth score calculation
    
    Args:
        value: Input value to scale (0-1 range)
        midpoint: Midpoint of sigmoid curve
        steepness: Steepness of sigmoid curve (higher = steeper)
    
    Returns:
        Scaled value between 0 and 1
    """
    # Clamp value to 0-1 range
    value = max(0.0, min(1.0, value))
    return 1.0 / (1.0 + math.exp(-steepness * (value - midpoint)))


def calculate_cumulative_averages(
    volumes: List[float],
    period: int
) -> List[float]:
    """
    Calculate cumulative averages using cumulative sum for performance
    
    Args:
        volumes: List of volume values
        period: Period for average calculation
    
    Returns:
        List of average volumes
    """
    if not volumes:
        return []
    
    if NUMPY_AVAILABLE:
        volumes_array = np.array(volumes)
        cumsum = np.cumsum(volumes_array)
        counts = np.arange(1, len(volumes) + 1)
        
        # Calculate running average
        averages = []
        for i in range(len(volumes)):
            start_idx = max(0, i - period + 1)
            if start_idx == 0:
                avg = cumsum[i] / (i + 1)
            else:
                avg = (cumsum[i] - cumsum[start_idx - 1]) / (i - start_idx + 1)
            averages.append(float(avg))
        return averages
    else:
        # Fallback to manual calculation
        averages = []
        for i in range(len(volumes)):
            start_idx = max(0, i - period + 1)
            window = volumes[start_idx:i + 1]
            if window:
                averages.append(sum(window) / len(window))
            else:
                averages.append(volumes[i] if i < len(volumes) else 0.0)
        return averages


def calculate_volume_score(
    normalized_change: float,
    volume_ratio: float,
    threshold: float,
    neutral: float,
    use_smooth_scaling: bool,
    sigmoid_midpoint: float,
    sigmoid_steepness: float,
    volume_change_weight: float,
    volume_ratio_weight: float
) -> float:
    """
    Calculate normalized volume strength score (0-1)
    
    Args:
        normalized_change: Normalized volume change
        volume_ratio: Volume ratio to average
        threshold: Volume threshold
        neutral: Neutral threshold
        use_smooth_scaling: Use sigmoid scaling
        sigmoid_midpoint: Sigmoid midpoint
        sigmoid_steepness: Sigmoid steepness
        volume_change_weight: Weight for volume change
        volume_ratio_weight: Weight for volume ratio
    
    Returns:
        Score between 0 and 1
    """
    abs_normalized_change = abs(normalized_change)
    
    # Change-based score
    if use_smooth_scaling:
        if abs_normalized_change <= neutral:
            change_score = 0.0
        else:
            if threshold > neutral:
                normalized_range = min(1.0, (abs_normalized_change - neutral) / (threshold - neutral))
            else:
                normalized_range = 1.0
            change_score = sigmoid_scale(normalized_range, sigmoid_midpoint, sigmoid_steepness)
    else:
        if abs_normalized_change <= neutral:
            change_score = 0.0
        elif abs_normalized_change >= threshold:
            change_score = 1.0
        else:
            if threshold > neutral:
                change_score = (abs_normalized_change - neutral) / (threshold - neutral)
            else:
                change_score = 1.0
    
    # Ratio-based score (how much above/below average)
    # Volume ratio > 1.5 = high volume, < 0.5 = low volume
    if use_smooth_scaling:
        if volume_ratio >= 1.5:
            ratio_score = 1.0
        elif volume_ratio <= 0.5:
            ratio_score = 0.0
        else:
            normalized_ratio = (volume_ratio - 0.5) / (1.5 - 0.5)
            ratio_score = sigmoid_scale(normalized_ratio, sigmoid_midpoint, sigmoid_steepness * 0.6)
    else:
        if volume_ratio >= 1.5:
            ratio_score = 1.0
        elif volume_ratio <= 0.5:
            ratio_score = 0.0
        else:
            ratio_score = (volume_ratio - 0.5) / (1.5 - 0.5)
    
    # Combined score (weighted average)
    score = (change_score * volume_change_weight) + (ratio_score * volume_ratio_weight)
    return min(1.0, max(0.0, score))  # Clamp to 0-1


def determine_volume_direction(
    normalized_change: float,
    threshold: float,
    neutral: float
) -> str:
    """
    Determine volume direction based on normalized change
    
    Args:
        normalized_change: Normalized volume change
        threshold: Volume threshold
        neutral: Neutral threshold
    
    Returns:
        'increasing', 'decreasing', or 'neutral'
    """
    if normalized_change > threshold:
        return "increasing"
    elif normalized_change < -threshold:
        return "decreasing"
    elif abs(normalized_change) <= neutral:
        return "neutral"
    else:
        # Between neutral and threshold, assign based on sign
        return "increasing" if normalized_change > 0 else "decreasing"


def calculate_volume_analysis(
    data: Union[List[Dict], Dict],
    config: Optional[VolumeConfig] = None,
    **kwargs
) -> List[VolumeResult]:
    """
    Calculate volume analysis for swings or candlestick data
    
    Args:
        data: Either:
            - List of swing objects with 'volume', 'price', 'type' (high/low), 'index', 'timestamp'
            - Dictionary with 'x' (timestamps), 'volume' (volumes), 'close' (prices) for candlestick data
        config: VolumeConfig object (optional, can use kwargs instead)
        **kwargs: Configuration parameters (overrides config if provided)
    
    Returns:
        List of volume objects with analysis results
    """
    if not data:
        return []
    
    # Merge config and kwargs
    if config is None:
        config = VolumeConfig()
    
    # Override config with kwargs
    for key, value in kwargs.items():
        if hasattr(config, key):
            setattr(config, key, value)
    
    # Normalize weights
    total_weight = config.volume_change_weight + config.volume_ratio_weight
    if total_weight > 0:
        config.volume_change_weight = config.volume_change_weight / total_weight
        config.volume_ratio_weight = config.volume_ratio_weight / total_weight
    else:
        config.volume_change_weight = DEFAULT_VOLUME_CHANGE_WEIGHT
        config.volume_ratio_weight = DEFAULT_VOLUME_RATIO_WEIGHT
    
    # Use defaults if thresholds not provided
    if config.volume_threshold is None:
        config.volume_threshold = DEFAULT_VOLUME_THRESHOLD
    if config.neutral_threshold is None:
        config.neutral_threshold = DEFAULT_NEUTRAL_THRESHOLD
    
    # Determine if input is swings or candlestick data
    if isinstance(data, list):
        return _calculate_swing_volume_optimized(data, config)
    elif isinstance(data, dict):
        return _calculate_candle_volume_optimized(data, config)
    else:
        raise ValueError("Input must be either a list of swing objects or a dictionary with 'x', 'volume', and 'close' keys")


def _calculate_swing_volume_optimized(
    swings: List[Dict],
    config: VolumeConfig
) -> List[VolumeResult]:
    """
    Calculate volume analysis for swing data (optimized with cumulative sums)
    
    Args:
        swings: List of swing objects
        config: VolumeConfig object
    
    Returns:
        List of volume objects
    """
    if len(swings) < 2:
        return []
    
    # Sort swings by index if not already sorted
    sorted_swings = sorted(swings, key=lambda s: s.get("index", 0))
    
    # Extract volumes and validate
    volumes_list = [s.get("volume", 0) for s in sorted_swings]
    valid_volumes, valid_indices = _get_valid_volumes(volumes_list)
    
    if len(valid_volumes) < 2:
        if config.verbose:
            logger.debug("Insufficient valid volumes for analysis")
        return []
    
    # Calculate adaptive thresholds if requested
    volume_thresholds = [config.volume_threshold] * len(valid_volumes)
    neutral_thresholds = [config.neutral_threshold] * len(valid_volumes)
    
    if config.use_adaptive_thresholds:
        adaptive_volume, adaptive_neutral = calculate_adaptive_volume_thresholds(
            valid_volumes,
            config.volume_threshold,
            config.neutral_threshold,
            config.use_percentile_thresholds,
            config.percentile_high,
            config.percentile_low,
            config.verbose
        )
        if len(adaptive_volume) == len(valid_volumes):
            volume_thresholds = adaptive_volume
            neutral_thresholds = adaptive_neutral
    
    # Calculate average volume using cumulative sums (optimized)
    avg_volumes = calculate_cumulative_averages(valid_volumes, config.average_period)
    
    volume_results = []
    
    # Process each valid volume
    for idx, valid_idx in enumerate(valid_indices):
        swing = sorted_swings[valid_idx]
        current_volume = valid_volumes[idx]
        current_type = swing.get("type", "close")
        current_index = swing.get("index", valid_idx)
        current_timestamp = swing.get("timestamp")
        avg_volume = avg_volumes[idx] if idx < len(avg_volumes) else current_volume
        
        # Find previous volume within lookback
        previous_volume = None
        previous_index = None
        
        for back_idx in range(idx - 1, max(-1, idx - config.lookback - 1), -1):
            if back_idx >= 0 and back_idx < len(valid_indices):
                prev_valid_idx = valid_indices[back_idx]
                prev_swing = sorted_swings[prev_valid_idx]
                prev_volume = prev_swing.get("volume", 0)
                if prev_volume is not None and prev_volume > MIN_VOLUME_THRESHOLD:
                    previous_volume = prev_volume
                    previous_index = prev_swing.get("index", prev_valid_idx)
                    break
        
        if previous_volume is None or previous_volume < MIN_VOLUME_THRESHOLD:
            # First valid swing or invalid previous volume
            volume_ratio = _safe_divide(current_volume, avg_volume, 0.0)
            volume_results.append({
                "index": current_index,
                "type": current_type,
                "volume": current_volume,
                "rawVolumeChange": 0.0,
                "normalizedVolumeChange": 0.0,
                "volumeRatio": volume_ratio,
                "direction": "neutral",
                "score": 0.0,
                "timestamp": current_timestamp
            })
            continue
        
        # Get adaptive thresholds for this index
        threshold = volume_thresholds[idx] if idx < len(volume_thresholds) else config.volume_threshold
        neutral = neutral_thresholds[idx] if idx < len(neutral_thresholds) else config.neutral_threshold
        
        # Calculate raw volume change
        raw_volume_change = current_volume - previous_volume
        
        # Calculate normalized volume change - prevent division by zero
        normalized_volume_change = _safe_divide(raw_volume_change, previous_volume, 0.0)
        
        # Calculate volume ratio to average - prevent division by zero
        volume_ratio = _safe_divide(current_volume, avg_volume, 0.0)
        
        # Determine direction
        direction = determine_volume_direction(normalized_volume_change, threshold, neutral)
        
        # Calculate normalized score
        score = calculate_volume_score(
            normalized_volume_change,
            volume_ratio,
            threshold,
            neutral,
            config.use_smooth_scaling,
            config.sigmoid_midpoint,
            config.sigmoid_steepness,
            config.volume_change_weight,
            config.volume_ratio_weight
        )
        
        volume_results.append({
            "index": current_index,
            "type": current_type,
            "volume": current_volume,
            "rawVolumeChange": raw_volume_change,
            "normalizedVolumeChange": normalized_volume_change,
            "volumeRatio": volume_ratio,
            "direction": direction,
            "score": score,
            "timestamp": current_timestamp,
            "previousVolume": previous_volume,
            "previousIndex": previous_index,
            "averageVolume": avg_volume
        })
    
    if config.verbose:
        logger.debug(f"Processed {len(volume_results)} volume results from {len(swings)} swings")
    
    return volume_results


def _calculate_candle_volume_optimized(
    chart_data: Dict,
    config: VolumeConfig
) -> List[VolumeResult]:
    """
    Calculate volume analysis for candlestick data (optimized with cumulative sums)
    
    Args:
        chart_data: Dictionary with 'x' (timestamps), 'volume' (volumes), 'close' (prices)
        config: VolumeConfig object
    
    Returns:
        List of volume objects
    """
    if not chart_data.get("volume") or len(chart_data["volume"]) < 2:
        return []
    
    volumes = chart_data["volume"]
    timestamps = chart_data.get("x", [None] * len(volumes))
    
    # Filter out None and zero volumes, track valid indices
    valid_volumes, valid_indices = _get_valid_volumes(volumes)
    
    if len(valid_volumes) < 2:
        if config.verbose:
            logger.debug("Insufficient valid volumes for analysis")
        return []
    
    # Calculate adaptive thresholds if requested
    volume_thresholds = [config.volume_threshold] * len(valid_volumes)
    neutral_thresholds = [config.neutral_threshold] * len(valid_volumes)
    
    if config.use_adaptive_thresholds:
        adaptive_volume, adaptive_neutral = calculate_adaptive_volume_thresholds(
            valid_volumes,
            config.volume_threshold,
            config.neutral_threshold,
            config.use_percentile_thresholds,
            config.percentile_high,
            config.percentile_low,
            config.verbose
        )
        if len(adaptive_volume) == len(valid_volumes):
            volume_thresholds = adaptive_volume
            neutral_thresholds = adaptive_neutral
    
    # Calculate average volume using cumulative sums (optimized)
    avg_volumes = calculate_cumulative_averages(valid_volumes, config.average_period)
    
    volume_results = []
    
    # Process each valid volume
    for idx in range(len(valid_volumes)):
        original_idx = valid_indices[idx]
        current_volume = valid_volumes[idx]
        current_timestamp = timestamps[original_idx] if original_idx < len(timestamps) else None
        avg_volume = avg_volumes[idx] if idx < len(avg_volumes) else current_volume
        
        # Find previous volume within lookback
        previous_volume = None
        previous_index = None
        
        for back_idx in range(idx - 1, max(-1, idx - config.lookback - 1), -1):
            if back_idx >= 0:
                prev_original_idx = valid_indices[back_idx]
                candidate_volume = valid_volumes[back_idx]
                if candidate_volume is not None and candidate_volume > MIN_VOLUME_THRESHOLD:
                    previous_volume = candidate_volume
                    previous_index = prev_original_idx
                    break
        
        if previous_volume is None or previous_volume < MIN_VOLUME_THRESHOLD:
            # First valid candle or invalid previous volume
            volume_ratio = _safe_divide(current_volume, avg_volume, 0.0)
            volume_results.append({
                "index": original_idx,
                "type": "close",
                "volume": current_volume,
                "rawVolumeChange": 0.0,
                "normalizedVolumeChange": 0.0,
                "volumeRatio": volume_ratio,
                "direction": "neutral",
                "score": 0.0,
                "timestamp": current_timestamp
            })
            continue
        
        # Get adaptive thresholds
        threshold = volume_thresholds[idx] if idx < len(volume_thresholds) else config.volume_threshold
        neutral = neutral_thresholds[idx] if idx < len(neutral_thresholds) else config.neutral_threshold
        
        # Calculate raw volume change
        raw_volume_change = current_volume - previous_volume
        
        # Calculate normalized volume change - prevent division by zero
        normalized_volume_change = _safe_divide(raw_volume_change, previous_volume, 0.0)
        
        # Calculate volume ratio - prevent division by zero
        volume_ratio = _safe_divide(current_volume, avg_volume, 0.0)
        
        # Determine direction
        direction = determine_volume_direction(normalized_volume_change, threshold, neutral)
        
        # Calculate normalized score
        score = calculate_volume_score(
            normalized_volume_change,
            volume_ratio,
            threshold,
            neutral,
            config.use_smooth_scaling,
            config.sigmoid_midpoint,
            config.sigmoid_steepness,
            config.volume_change_weight,
            config.volume_ratio_weight
        )
        
        volume_results.append({
            "index": original_idx,
            "type": "close",
            "volume": current_volume,
            "rawVolumeChange": raw_volume_change,
            "normalizedVolumeChange": normalized_volume_change,
            "volumeRatio": volume_ratio,
            "direction": direction,
            "score": score,
            "timestamp": current_timestamp,
            "previousVolume": previous_volume,
            "previousIndex": previous_index,
            "averageVolume": avg_volume
        })
    
    if config.verbose:
        logger.debug(f"Processed {len(volume_results)} volume results from {len(volumes)} candles")
    
    return volume_results


def aggregate_candles_to_timeframe(
    chart_data: Dict,
    base_timeframe_minutes: int,
    target_timeframe_minutes: int
) -> Dict:
    """
    Aggregate candles to a higher timeframe (standalone implementation)
    
    Args:
        chart_data: Dictionary with 'x', 'open', 'high', 'low', 'close', 'volume'
        base_timeframe_minutes: Base timeframe in minutes
        target_timeframe_minutes: Target timeframe in minutes
    
    Returns:
        Aggregated chart data dictionary
    """
    if target_timeframe_minutes <= base_timeframe_minutes:
        return chart_data
    
    ratio = target_timeframe_minutes // base_timeframe_minutes
    if ratio < 2:
        return chart_data
    
    volumes = chart_data.get("volume", [])
    closes = chart_data.get("close", [])
    opens = chart_data.get("open", closes)
    highs = chart_data.get("high", closes)
    lows = chart_data.get("low", closes)
    timestamps = chart_data.get("x", [])
    
    aggregated = {
        "x": [],
        "open": [],
        "high": [],
        "low": [],
        "close": [],
        "volume": []
    }
    
    for i in range(0, len(volumes), ratio):
        chunk_end = min(i + ratio, len(volumes))
        chunk_volumes = volumes[i:chunk_end]
        chunk_highs = highs[i:chunk_end]
        chunk_lows = lows[i:chunk_end]
        chunk_opens = opens[i:chunk_end]
        chunk_closes = closes[i:chunk_end]
        chunk_timestamps = timestamps[i:chunk_end] if timestamps else []
        
        if chunk_volumes:
            aggregated["x"].append(chunk_timestamps[0] if chunk_timestamps else None)
            aggregated["open"].append(chunk_opens[0])
            aggregated["high"].append(max(chunk_highs))
            aggregated["low"].append(min(chunk_lows))
            aggregated["close"].append(chunk_closes[-1])
            aggregated["volume"].append(sum(chunk_volumes))
    
    return aggregated


def calculate_multi_timeframe_volume(
    base_data: Dict,
    timeframes: List[str],
    base_timeframe: str,
    config: Optional[VolumeConfig] = None,
    **kwargs
) -> Dict[str, List[VolumeResult]]:
    """
    Calculate volume analysis across multiple timeframes (standalone)
    
    Args:
        base_data: Base timeframe candlestick data dictionary
        timeframes: List of timeframes to calculate volume for (e.g., ['1h', '4h', '1d'])
        base_timeframe: Base timeframe of the input data (e.g., '1h')
        config: VolumeConfig object (optional)
        **kwargs: Configuration parameters
    
    Returns:
        Dictionary with timeframe keys and volume arrays as values
    """
    # Timeframe to minutes mapping (standalone)
    TIMEFRAME_TO_MINUTES = {
        '1m': 1, '3m': 3, '5m': 5, '15m': 15, '30m': 30,
        '1h': 60, '2h': 120, '4h': 240, '6h': 360, '8h': 480, '12h': 720,
        '1d': 1440, '3d': 4320, '1w': 10080
    }
    
    if config is None:
        config = VolumeConfig()
    
    for key, value in kwargs.items():
        if hasattr(config, key):
            setattr(config, key, value)
    
    result = {}
    
    # Calculate volume for base timeframe
    result[base_timeframe] = calculate_volume_analysis(base_data, config)
    
    base_minutes = TIMEFRAME_TO_MINUTES.get(base_timeframe, 60)
    
    # Calculate volume for higher timeframes
    for tf in timeframes:
        target_minutes = TIMEFRAME_TO_MINUTES.get(tf, 60)
        if target_minutes > base_minutes:
            # Aggregate to higher timeframe
            aggregated = aggregate_candles_to_timeframe(base_data, base_minutes, target_minutes)
            volume = calculate_volume_analysis(aggregated, config)
            result[tf] = volume
    
    return result


def propagate_higher_timeframe_volume(
    lower_tf_volume: List[VolumeResult],
    higher_tf_volume: List[VolumeResult],
    lower_tf_swings: Optional[List[Dict]] = None
) -> List[VolumeResult]:
    """
    Propagate higher timeframe volume signals to lower timeframe data
    
    Args:
        lower_tf_volume: Lower timeframe volume data
        higher_tf_volume: Higher timeframe volume data
        lower_tf_swings: Lower timeframe swings with timestamps (optional)
    
    Returns:
        Lower timeframe volume enriched with higher TF volume
    """
    # Create timestamp map for higher TF volume
    htf_map = {v.get("timestamp"): v for v in higher_tf_volume if v.get("timestamp")}
    
    enriched = []
    for volume in lower_tf_volume:
        volume_copy = dict(volume)
        timestamp = volume.get("timestamp")
        
        # Find matching higher TF volume
        if timestamp in htf_map:
            htf_volume = htf_map[timestamp]
            volume_copy["higherTFVolume"] = {
                "direction": htf_volume.get("direction"),
                "score": htf_volume.get("score"),
                "normalizedVolumeChange": htf_volume.get("normalizedVolumeChange"),
                "volumeRatio": htf_volume.get("volumeRatio")
            }
        
        enriched.append(volume_copy)
    
    return enriched


def detect_volume_divergence_standalone(
    volume_data: List[VolumeResult],
    price_data: Optional[List[Dict]] = None,
    lookback: int = 5,
    min_strength: float = 0.3,
    use_dynamic_weighting: bool = True,
    verbose: bool = False
) -> List[Dict]:
    """
    Detect volume divergence standalone (can work with or without price data)
    
    If price_data is provided, detects price-volume divergence.
    If not provided, detects volume pattern divergences (e.g., rising volume vs falling price trend).
    
    Args:
        volume_data: List of volume objects
        price_data: Optional list of price data with 'close' or 'price' and 'index'
        lookback: Lookback period for divergence detection
        min_strength: Minimum strength threshold for divergence (0-1)
        use_dynamic_weighting: If True, weight strength dynamically
        verbose: If True, log debug information
    
    Returns:
        List of divergence objects
    """
    if len(volume_data) < lookback:
        return []
    
    divergences = []
    
    if price_data:
        # Price-volume divergence detection
        if len(price_data) != len(volume_data):
            if verbose:
                logger.warning(f"Price data length ({len(price_data)}) != volume data length ({len(volume_data)})")
            return []
        
        # Create price direction map
        price_directions = {}
        for i in range(1, len(price_data)):
            current_price = price_data[i].get("close") or price_data[i].get("price")
            prev_price = price_data[i-1].get("close") or price_data[i-1].get("price")
            
            if current_price is not None and prev_price is not None:
                if current_price > prev_price:
                    price_directions[i] = "bullish"
                elif current_price < prev_price:
                    price_directions[i] = "bearish"
                else:
                    price_directions[i] = "neutral"
        
        # Check for divergence
        for i in range(lookback, len(volume_data)):
            current_volume = volume_data[i]
            price_dir = price_directions.get(i, "neutral")
            volume_dir = current_volume.get("direction")
            
            # Bullish divergence: price decreasing but volume increasing
            is_bullish_div = price_dir == "bearish" and volume_dir == "increasing"
            # Bearish divergence: price increasing but volume decreasing
            is_bearish_div = price_dir == "bullish" and volume_dir == "decreasing"
            
            if is_bullish_div or is_bearish_div:
                volume_score = current_volume.get("score", 0)
                
                # Calculate price momentum score (simple)
                price_change = 0.0
                if i > 0:
                    current_price = price_data[i].get("close") or price_data[i].get("price")
                    prev_price = price_data[i-1].get("close") or price_data[i-1].get("price")
                    if current_price is not None and prev_price is not None and prev_price > 0:
                        price_change = abs((current_price - prev_price) / prev_price)
                
                price_score = min(1.0, price_change * 10)  # Normalize to 0-1
                
                if use_dynamic_weighting:
                    total_score = price_score + volume_score
                    if total_score > 0:
                        price_weight = price_score / total_score
                        volume_weight = volume_score / total_score
                    else:
                        price_weight = 0.5
                        volume_weight = 0.5
                    strength = (price_score * price_weight) + (volume_score * volume_weight)
                else:
                    strength = (price_score + volume_score) / 2.0
                
                if strength >= min_strength:
                    divergence_type = "bullish_divergence" if is_bullish_div else "bearish_divergence"
                    
                    # Check for multi-period divergence
                    actual_lookback = 1
                    for back_idx in range(i - 1, max(i - lookback, -1), -1):
                        if back_idx >= 0:
                            prev_price_dir = price_directions.get(back_idx, "neutral")
                            prev_volume_dir = volume_data[back_idx].get("direction")
                            
                            if (is_bullish_div and prev_price_dir == "bearish" and prev_volume_dir == "increasing") or \
                               (is_bearish_div and prev_price_dir == "bullish" and prev_volume_dir == "decreasing"):
                                actual_lookback += 1
                            else:
                                break
                    
                    divergences.append({
                        "index": i,
                        "type": divergence_type,
                        "priceDirection": price_dir,
                        "volumeDirection": volume_dir,
                        "strength": strength,
                        "priceScore": price_score,
                        "volumeScore": volume_score,
                        "lookbackPeriod": actual_lookback,
                        "timestamp": current_volume.get("timestamp")
                    })
    else:
        # Volume pattern divergence (volume vs recent volume trend)
        for i in range(lookback, len(volume_data)):
            current_volume = volume_data[i]
            current_dir = current_volume.get("direction")
            
            # Calculate recent volume trend
            recent_volumes = [v.get("volume", 0) for v in volume_data[max(0, i - lookback):i]]
            if len(recent_volumes) > 1:
                recent_trend = "increasing" if recent_volumes[-1] > recent_volumes[0] else "decreasing"
                
                # Divergence: current direction opposite to recent trend
                is_divergence = (current_dir == "increasing" and recent_trend == "decreasing") or \
                               (current_dir == "decreasing" and recent_trend == "increasing")
                
                if is_divergence:
                    volume_score = current_volume.get("score", 0)
                    trend_strength = abs(current_volume.get("normalizedVolumeChange", 0))
                    
                    strength = (volume_score + min(1.0, trend_strength)) / 2.0
                    
                    if strength >= min_strength:
                        divergences.append({
                            "index": i,
                            "type": "volume_pattern_divergence",
                            "volumeDirection": current_dir,
                            "recentTrend": recent_trend,
                            "strength": strength,
                            "volumeScore": volume_score,
                            "lookbackPeriod": lookback,
                            "timestamp": current_volume.get("timestamp")
                        })
    
    if verbose:
        logger.debug(f"Detected {len(divergences)} volume divergences")
    
    return divergences


def get_volume_summary(volume_data: List[VolumeResult]) -> Dict[str, Any]:
    """
    Get summary statistics for volume data
    
    Args:
        volume_data: List of volume objects
    
    Returns:
        Dictionary with summary statistics
    """
    if not volume_data:
        return {
            "total": 0,
            "increasing": 0,
            "decreasing": 0,
            "neutral": 0,
            "avgScore": 0.0,
            "avgVolumeRatio": 0.0,
            "maxVolumeRatio": 0.0,
            "minVolumeRatio": 0.0,
            "avgNormalizedChange": 0.0
        }
    
    increasing_count = sum(1 for v in volume_data if v.get("direction") == "increasing")
    decreasing_count = sum(1 for v in volume_data if v.get("direction") == "decreasing")
    neutral_count = sum(1 for v in volume_data if v.get("direction") == "neutral")
    
    scores = [v.get("score", 0.0) for v in volume_data]
    volume_ratios = [v.get("volumeRatio", 0.0) for v in volume_data]
    normalized_changes = [v.get("normalizedVolumeChange", 0.0) for v in volume_data]
    
    return {
        "total": len(volume_data),
        "increasing": increasing_count,
        "decreasing": decreasing_count,
        "neutral": neutral_count,
        "avgScore": sum(scores) / len(scores) if scores else 0.0,
        "avgVolumeRatio": sum(volume_ratios) / len(volume_ratios) if volume_ratios else 0.0,
        "maxVolumeRatio": max(volume_ratios) if volume_ratios else 0.0,
        "minVolumeRatio": min(volume_ratios) if volume_ratios else 0.0,
        "avgNormalizedChange": sum(normalized_changes) / len(normalized_changes) if normalized_changes else 0.0
    }


# Unit tests
if __name__ == "__main__":
    import unittest
    
    class TestVolumeDetection(unittest.TestCase):
        """Unit tests for volume detection"""
        
        def test_missing_volumes(self):
            """Test handling of missing or zero volumes"""
            swings = [
                {"index": 0, "type": "low", "price": 100.0, "volume": 1000},
                {"index": 1, "type": "high", "price": 105.0, "volume": None},
                {"index": 2, "type": "low", "price": 103.0, "volume": 0.0},
                {"index": 3, "type": "high", "price": 108.0, "volume": 2000},
            ]
            result = calculate_volume_analysis(swings)
            self.assertGreater(len(result), 0)
            self.assertTrue(all(r["volume"] > MIN_VOLUME_THRESHOLD for r in result))
        
        def test_very_low_volumes(self):
            """Test handling of extremely low volumes"""
            swings = [
                {"index": 0, "type": "low", "price": 100.0, "volume": MIN_VOLUME_THRESHOLD * 0.5},
                {"index": 1, "type": "high", "price": 105.0, "volume": MIN_VOLUME_THRESHOLD * 2},
            ]
            result = calculate_volume_analysis(swings)
            self.assertIsInstance(result, list)
        
        def test_candle_data_varying_lengths(self):
            """Test candlestick data of varying lengths"""
            # Very small dataset
            small_data = {
                "x": ["2025-01-01", "2025-01-02"],
                "close": [100.0, 105.0],
                "volume": [1000, 1500]
            }
            result = calculate_volume_analysis(small_data)
            self.assertEqual(len(result), 2)
            
            # Long dataset
            long_data = {
                "x": [f"2025-01-{i:02d}" for i in range(1, 101)],
                "close": [100.0 + i * 0.1 for i in range(100)],
                "volume": [1000 + i * 10 for i in range(100)]
            }
            result = calculate_volume_analysis(long_data)
            self.assertEqual(len(result), 100)
        
        def test_adaptive_thresholds(self):
            """Test adaptive threshold calculation"""
            volumes = [1000, 1500, 800, 2000, 1200, 1800, 900, 1600]
            thresholds, neutrals = calculate_adaptive_volume_thresholds(volumes)
            self.assertEqual(len(thresholds), len(volumes))
            self.assertTrue(all(t > 0 for t in thresholds))
        
        def test_percentile_thresholds_small_dataset(self):
            """Test percentile thresholds with small dataset (should fallback)"""
            volumes = [1000, 1500]  # Too small for percentile
            high_thresh, low_thresh = calculate_percentile_thresholds(volumes)
            self.assertEqual(high_thresh, DEFAULT_VOLUME_THRESHOLD)
            self.assertEqual(low_thresh, DEFAULT_NEUTRAL_THRESHOLD)
        
        def test_percentile_thresholds_large_dataset(self):
            """Test percentile-based thresholds with sufficient data"""
            volumes = [1000, 1500, 800, 2000, 1200, 1800, 900, 1600, 1100, 1700]
            thresholds, neutrals = calculate_adaptive_volume_thresholds(
                volumes, use_percentile=True, percentile_high=80.0, percentile_low=20.0
            )
            self.assertEqual(len(thresholds), len(volumes))
        
        def test_smooth_scaling(self):
            """Test sigmoid scaling"""
            swings = [
                {"index": 0, "type": "low", "price": 100.0, "volume": 1000},
                {"index": 1, "type": "high", "price": 105.0, "volume": 1500},
            ]
            result_linear = calculate_volume_analysis(swings, use_smooth_scaling=False)
            result_sigmoid = calculate_volume_analysis(swings, use_smooth_scaling=True)
            self.assertEqual(len(result_linear), len(result_sigmoid))
        
        def test_volume_divergence_standalone(self):
            """Test standalone volume divergence detection"""
            volume_data = [
                {"index": 0, "direction": "increasing", "score": 0.5, "volume": 1000, "normalizedVolumeChange": 0.1},
                {"index": 1, "direction": "increasing", "score": 0.6, "volume": 1200, "normalizedVolumeChange": 0.2},
                {"index": 2, "direction": "decreasing", "score": 0.4, "volume": 800, "normalizedVolumeChange": -0.2},
            ]
            price_data = [
                {"index": 0, "close": 100.0},
                {"index": 1, "close": 105.0},
                {"index": 2, "close": 103.0},
            ]
            divergences = detect_volume_divergence_standalone(volume_data, price_data, lookback=3)
            self.assertIsInstance(divergences, list)
        
        def test_volume_divergence_without_price(self):
            """Test volume divergence detection without price data"""
            volume_data = [
                {"index": 0, "direction": "increasing", "score": 0.5, "volume": 1000, "normalizedVolumeChange": 0.1},
                {"index": 1, "direction": "increasing", "score": 0.6, "volume": 1200, "normalizedVolumeChange": 0.2},
                {"index": 2, "direction": "decreasing", "score": 0.4, "volume": 800, "normalizedVolumeChange": -0.2},
            ]
            divergences = detect_volume_divergence_standalone(volume_data, price_data=None, lookback=3)
            self.assertIsInstance(divergences, list)
        
        def test_multi_timeframe_volume(self):
            """Test multi-timeframe volume calculation"""
            base_data = {
                "x": [f"2025-01-{i:02d}" for i in range(1, 25)],
                "open": [100.0] * 24,
                "high": [105.0] * 24,
                "low": [95.0] * 24,
                "close": [102.0 + i * 0.1 for i in range(24)],
                "volume": [1000 + i * 10 for i in range(24)]
            }
            result = calculate_multi_timeframe_volume(
                base_data, ["1h", "4h"], "1h"
            )
            self.assertIn("1h", result)
            self.assertIn("4h", result)
        
        def test_division_by_zero_safety(self):
            """Test division by zero safety"""
            swings = [
                {"index": 0, "type": "low", "price": 100.0, "volume": 0.0},
                {"index": 1, "type": "high", "price": 105.0, "volume": 0.0},
            ]
            result = calculate_volume_analysis(swings)
            # Should handle gracefully without errors
            self.assertIsInstance(result, list)
        
        def test_config_parameters(self):
            """Test configurable parameters"""
            swings = [
                {"index": 0, "type": "low", "price": 100.0, "volume": 1000},
                {"index": 1, "type": "high", "price": 105.0, "volume": 1500},
            ]
            config = VolumeConfig(
                sigmoid_midpoint=0.6,
                sigmoid_steepness=7.0,
                volume_change_weight=0.7,
                volume_ratio_weight=0.3
            )
            result = calculate_volume_analysis(swings, config=config)
            self.assertEqual(len(result), 2)
    
    # Run tests
    unittest.main(argv=[''], exit=False, verbosity=2)
