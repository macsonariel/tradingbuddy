"""
EMA (Exponential Moving Average) Indicator
Calculates double EMA: EMA(25) and EMA(30) of EMA(25)
"""

from typing import List, Dict, Any, Optional
from dataclasses import dataclass


@dataclass
class EMAConfig:
    """Configuration for EMA indicator"""
    length1: int = 25  # First EMA length
    length2: int = 30  # Second EMA length (applied to first EMA)
    source: str = "close"  # Source for first EMA (close, open, high, low)
    offset1: int = 0  # Offset for first EMA
    offset2: int = 0  # Offset for second EMA


def calculate_ema(values: List[float], length: int) -> List[Optional[float]]:
    """
    Calculate Exponential Moving Average
    
    Args:
        values: List of values to calculate EMA from
        length: EMA period length
    
    Returns:
        List of EMA values (None for first length-1 values)
    """
    if not values or length <= 0:
        return []
    
    if length > len(values):
        return [None] * len(values)
    
    ema_values = []
    multiplier = 2.0 / (length + 1)
    
    # First EMA value is SMA of first 'length' values
    sma = sum(values[:length]) / length
    ema_values.extend([None] * (length - 1))
    ema_values.append(sma)
    
    # Calculate subsequent EMA values
    for i in range(length, len(values)):
        ema = (values[i] - ema_values[i - 1]) * multiplier + ema_values[i - 1]
        ema_values.append(ema)
    
    return ema_values


def calculate_double_ema(
    chart_data: Dict[str, Any],
    config: Optional[EMAConfig] = None
) -> Dict[str, Any]:
    """
    Calculate double EMA indicator
    
    Args:
        chart_data: Dictionary with 'open', 'high', 'low', 'close' arrays
        config: EMAConfig object (optional, uses defaults if not provided)
    
    Returns:
        Dictionary with 'ema1' and 'ema2' arrays, plus metadata
    """
    if config is None:
        config = EMAConfig()
    
    # Get source data based on config
    source_map = {
        "close": chart_data.get("close", []),
        "open": chart_data.get("open", []),
        "high": chart_data.get("high", []),
        "low": chart_data.get("low", [])
    }
    
    source_data = source_map.get(config.source.lower(), chart_data.get("close", []))
    
    if not source_data or len(source_data) == 0:
        return {
            "ema1": [],
            "ema2": [],
            "config": {
                "length1": config.length1,
                "length2": config.length2,
                "source": config.source,
                "offset1": config.offset1,
                "offset2": config.offset2
            }
        }
    
    # Calculate first EMA
    ema1 = calculate_ema(source_data, config.length1)
    
    # Apply offset to first EMA (shift values)
    if config.offset1 != 0:
        if config.offset1 > 0:
            # Shift forward (prepend None values)
            ema1 = [None] * config.offset1 + ema1[:-config.offset1] if config.offset1 < len(ema1) else [None] * len(ema1)
        else:
            # Shift backward (append None values)
            ema1 = ema1[-config.offset1:] + [None] * (-config.offset1)
    
    # Calculate second EMA from first EMA values (use all values, including None handling)
    # We need to track which indices in ema1 are valid for second EMA calculation
    ema2 = [None] * len(ema1)
    
    # Find the first valid EMA1 value index
    first_valid_idx = None
    for i, val in enumerate(ema1):
        if val is not None:
            first_valid_idx = i
            break
    
    if first_valid_idx is None or len(ema1) - first_valid_idx < config.length2:
        # Not enough valid data for second EMA
        return {
            "ema1": ema1,
            "ema2": ema2,
            "config": {
                "length1": config.length1,
                "length2": config.length2,
                "source": config.source,
                "offset1": config.offset1,
                "offset2": config.offset2
            }
        }
    
    # Extract valid EMA1 values starting from first_valid_idx
    ema1_valid = ema1[first_valid_idx:]
    
    # Calculate second EMA from valid EMA1 values
    ema2_valid = calculate_ema(ema1_valid, config.length2)
    
    # Map second EMA back to original indices
    # The second EMA starts at first_valid_idx + (config.length2 - 1)
    ema2_start_idx = first_valid_idx + (config.length2 - 1)
    for i, val in enumerate(ema2_valid):
        if val is not None and ema2_start_idx + i < len(ema2):
            ema2[ema2_start_idx + i] = val
    
    # Apply offset to second EMA
    if config.offset2 != 0:
        if config.offset2 > 0:
            ema2 = [None] * config.offset2 + ema2[:-config.offset2] if config.offset2 < len(ema2) else [None] * len(ema2)
        else:
            ema2 = ema2[-config.offset2:] + [None] * (-config.offset2)
    
    # Ensure both arrays have the same length
    max_len = max(len(ema1), len(ema2))
    ema1 = ema1 + [None] * (max_len - len(ema1))
    ema2 = ema2 + [None] * (max_len - len(ema2))
    
    return {
        "ema1": ema1,
        "ema2": ema2,
        "config": {
            "length1": config.length1,
            "length2": config.length2,
            "source": config.source,
            "offset1": config.offset1,
            "offset2": config.offset2
        }
    }

