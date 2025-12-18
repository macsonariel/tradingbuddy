"""
RSI (Relative Strength Index) Indicator
Simple momentum indicator for phase validation
"""

from typing import List, Dict, Any, Optional


def calculate_rsi(values: List[float], period: int = 14) -> List[Optional[float]]:
    """
    Calculate RSI (Relative Strength Index)
    
    Args:
        values: List of close prices
        period: RSI period (default: 14)
    
    Returns:
        List of RSI values (None for first period values)
    """
    if not values or len(values) < period + 1:
        return [None] * len(values)
    
    rsi_values = [None] * period
    
    # Calculate initial average gain and loss
    gains = []
    losses = []
    
    for i in range(1, period + 1):
        change = values[i] - values[i - 1]
        if change > 0:
            gains.append(change)
            losses.append(0.0)
        else:
            gains.append(0.0)
            losses.append(abs(change))
    
    avg_gain = sum(gains) / period
    avg_loss = sum(losses) / period
    
    # Calculate RSI for remaining values
    for i in range(period, len(values)):
        change = values[i] - values[i - 1]
        
        if change > 0:
            current_gain = change
            current_loss = 0.0
        else:
            current_gain = 0.0
            current_loss = abs(change)
        
        # Smoothed averages (Wilder's smoothing)
        avg_gain = (avg_gain * (period - 1) + current_gain) / period
        avg_loss = (avg_loss * (period - 1) + current_loss) / period
        
        # Calculate RSI
        if avg_loss == 0:
            rsi = 100.0
        else:
            rs = avg_gain / avg_loss
            rsi = 100.0 - (100.0 / (1.0 + rs))
        
        rsi_values.append(rsi)
    
    return rsi_values


def calculate_rsi_from_chart(chart_data: Dict[str, Any], period: int = 14) -> List[Optional[float]]:
    """
    Calculate RSI from chart data
    
    Args:
        chart_data: Dictionary with 'close' array
        period: RSI period (default: 14)
    
    Returns:
        List of RSI values
    """
    close_prices = chart_data.get("close", [])
    if not close_prices:
        return []
    
    return calculate_rsi(close_prices, period)


