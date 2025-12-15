"""
Volatility Detection Module
Advanced Volatility Regime Detection Engine

Measures:
- Realized volatility (log returns)
- ATR-based volatility
- Volatility compression & expansion
- Regime classification
"""

from typing import List, Dict, Optional, Any
from dataclasses import dataclass
from typing import TypedDict
import math
import logging

try:
    import numpy as np
    NUMPY_AVAILABLE = True
except ImportError:
    NUMPY_AVAILABLE = False

logger = logging.getLogger(__name__)


# TypedDict for volatility results
class VolatilityResult(TypedDict, total=False):
    """Volatility analysis result structure"""
    index: int
    logReturn: float
    realizedVol: float  # Annualized realized volatility
    atr: float  # Average True Range
    atrPct: float  # ATR as percentage of close price
    volRatio: float  # Volatility ratio to baseline
    volRegime: str  # 'LOW_VOL', 'NORMAL_VOL', 'HIGH_VOL'
    volCompression: bool
    volExpansion: bool
    volatilityBreakout: bool  # Expansion after compression
    timestamp: Optional[Any]


@dataclass
class VolatilityConfig:
    """Configuration for volatility detection"""
    vol_window: int = 20  # Window for realized volatility calculation
    atr_window: int = 14  # Window for ATR calculation
    regime_window: int = 100  # Window for baseline volatility calculation
    compression_threshold: float = 0.6  # Threshold for compression detection
    expansion_threshold: float = 1.4  # Threshold for expansion detection
    annualization_factor: float = 252.0  # Trading days per year (adjust for timeframe)
    verbose: bool = False


def compute_log_returns(close_prices: List[float]) -> List[Optional[float]]:
    """
    Compute log returns from close prices
    
    Args:
        close_prices: List of close prices
    
    Returns:
        List of log returns (None for first value)
    """
    if len(close_prices) < 2:
        return [None] * len(close_prices)
    
    log_returns = [None]
    for i in range(1, len(close_prices)):
        if close_prices[i] > 0 and close_prices[i - 1] > 0:
            log_return = math.log(close_prices[i] / close_prices[i - 1])
            log_returns.append(log_return)
        else:
            log_returns.append(None)
    
    return log_returns


def realized_volatility(
    log_returns: List[Optional[float]],
    window: int,
    annualization_factor: float = 252.0
) -> List[Optional[float]]:
    """
    Calculate realized volatility (rolling standard deviation of log returns)
    
    Args:
        log_returns: List of log returns
        window: Rolling window size
        annualization_factor: Factor to annualize volatility (default 252 for daily)
    
    Returns:
        List of annualized realized volatility values
    """
    if len(log_returns) < window:
        return [None] * len(log_returns)
    
    volatilities = []
    
    for i in range(len(log_returns)):
        if i < window - 1:
            volatilities.append(None)
        else:
            # Get window of valid returns
            window_returns = [r for r in log_returns[i - window + 1:i + 1] if r is not None]
            
            if len(window_returns) < 2:
                volatilities.append(None)
            else:
                # Calculate standard deviation
                mean = sum(window_returns) / len(window_returns)
                variance = sum((r - mean) ** 2 for r in window_returns) / len(window_returns)
                std_dev = math.sqrt(variance)
                
                # Annualize (multiply by sqrt of annualization factor)
                annualized_vol = std_dev * math.sqrt(annualization_factor)
                volatilities.append(annualized_vol)
    
    return volatilities


def average_true_range(
    chart_data: Dict[str, Any],
    window: int
) -> List[Optional[float]]:
    """
    Calculate Average True Range (ATR)
    
    Args:
        chart_data: Dictionary with 'high', 'low', 'close' arrays
        window: Rolling window size for ATR
    
    Returns:
        List of ATR values
    """
    highs = chart_data.get("high", [])
    lows = chart_data.get("low", [])
    closes = chart_data.get("close", [])
    
    if not highs or not lows or not closes or len(highs) < 2:
        return [None] * len(highs) if highs else []
    
    # Calculate True Range for each bar
    true_ranges = []
    for i in range(len(highs)):
        if i == 0:
            true_ranges.append(None)
        else:
            tr1 = highs[i] - lows[i]
            tr2 = abs(highs[i] - closes[i - 1])
            tr3 = abs(lows[i] - closes[i - 1])
            true_ranges.append(max(tr1, tr2, tr3))
    
    # Calculate rolling average of True Range
    atr_values = []
    for i in range(len(true_ranges)):
        if i < window - 1:
            atr_values.append(None)
        else:
            # Get window of valid TR values
            window_tr = [tr for tr in true_ranges[i - window + 1:i + 1] if tr is not None]
            if window_tr:
                atr = sum(window_tr) / len(window_tr)
                atr_values.append(atr)
            else:
                atr_values.append(None)
    
    return atr_values


def volatility_ratio(
    volatilities: List[Optional[float]],
    baseline_window: int
) -> List[Optional[float]]:
    """
    Calculate volatility ratio (current volatility / baseline volatility)
    
    Args:
        volatilities: List of volatility values
        baseline_window: Window size for baseline calculation
    
    Returns:
        List of volatility ratios
    """
    if len(volatilities) < baseline_window:
        return [None] * len(volatilities)
    
    ratios = []
    
    for i in range(len(volatilities)):
        if i < baseline_window - 1:
            ratios.append(None)
        else:
            current_vol = volatilities[i]
            if current_vol is None:
                ratios.append(None)
            else:
                # Calculate baseline (average of volatilities in window)
                baseline_vols = [v for v in volatilities[i - baseline_window + 1:i + 1] if v is not None]
                if baseline_vols:
                    baseline = sum(baseline_vols) / len(baseline_vols)
                    if baseline > 0:
                        ratio = current_vol / baseline
                        ratios.append(ratio)
                    else:
                        ratios.append(None)
                else:
                    ratios.append(None)
    
    return ratios


def classify_regime(vol_ratio: Optional[float]) -> str:
    """
    Classify volatility regime based on volatility ratio
    
    Args:
        vol_ratio: Volatility ratio value
    
    Returns:
        Regime classification: 'LOW_VOL', 'NORMAL_VOL', 'HIGH_VOL', or 'UNKNOWN'
    """
    if vol_ratio is None:
        return "UNKNOWN"
    
    if vol_ratio < 0.8:
        return "LOW_VOL"
    elif vol_ratio <= 1.2:
        return "NORMAL_VOL"
    else:
        return "HIGH_VOL"


def detect_compression(vol_ratio: Optional[float], threshold: float = 0.6) -> bool:
    """
    Detect volatility compression (low volatility)
    
    Args:
        vol_ratio: Volatility ratio value
        threshold: Compression threshold
    
    Returns:
        True if volatility is compressed
    """
    if vol_ratio is None:
        return False
    return vol_ratio < threshold


def detect_expansion(vol_ratio: Optional[float], threshold: float = 1.4) -> bool:
    """
    Detect volatility expansion (high volatility)
    
    Args:
        vol_ratio: Volatility ratio value
        threshold: Expansion threshold
    
    Returns:
        True if volatility is expanded
    """
    if vol_ratio is None:
        return False
    return vol_ratio > threshold


def calculate_volatility_analysis(
    chart_data: Dict[str, Any],
    config: Optional[VolatilityConfig] = None
) -> List[VolatilityResult]:
    """
    Calculate comprehensive volatility analysis
    
    Args:
        chart_data: Dictionary with 'open', 'high', 'low', 'close' arrays
        config: VolatilityConfig object (optional, uses defaults if not provided)
    
    Returns:
        List of VolatilityResult objects with volatility metrics for each candle
    """
    if config is None:
        config = VolatilityConfig()
    
    close_prices = chart_data.get("close", [])
    highs = chart_data.get("high", [])
    lows = chart_data.get("low", [])
    timestamps = chart_data.get("x", [])
    
    if not close_prices or len(close_prices) == 0:
        if config.verbose:
            logger.warning("No close prices provided for volatility analysis")
        return []
    
    n = len(close_prices)
    
    # Calculate log returns
    log_returns = compute_log_returns(close_prices)
    
    # Calculate realized volatility
    realized_vols = realized_volatility(
        log_returns,
        config.vol_window,
        config.annualization_factor
    )
    
    # Calculate ATR
    atr_values = average_true_range(chart_data, config.atr_window)
    
    # Calculate ATR as percentage of close
    atr_pct = []
    for i in range(n):
        if atr_values[i] is not None and close_prices[i] is not None and close_prices[i] > 0:
            atr_pct.append(atr_values[i] / close_prices[i])
        else:
            atr_pct.append(None)
    
    # Calculate volatility ratio
    vol_ratios = volatility_ratio(realized_vols, config.regime_window)
    
    # Classify regimes and detect compression/expansion
    results = []
    prev_compression = False
    
    for i in range(n):
        vol_ratio = vol_ratios[i] if i < len(vol_ratios) else None
        
        # Classify regime
        regime = classify_regime(vol_ratio)
        
        # Detect compression and expansion
        compression = detect_compression(vol_ratio, config.compression_threshold)
        expansion = detect_expansion(vol_ratio, config.expansion_threshold)
        
        # Detect volatility breakout (expansion after compression)
        breakout = expansion and prev_compression
        
        result: VolatilityResult = {
            "index": i,
            "logReturn": log_returns[i] if i < len(log_returns) else None,
            "realizedVol": realized_vols[i] if i < len(realized_vols) else None,
            "atr": atr_values[i] if i < len(atr_values) else None,
            "atrPct": atr_pct[i] if i < len(atr_pct) else None,
            "volRatio": vol_ratio,
            "volRegime": regime,
            "volCompression": compression,
            "volExpansion": expansion,
            "volatilityBreakout": breakout
        }
        
        if i < len(timestamps):
            result["timestamp"] = timestamps[i]
        
        results.append(result)
        
        # Update previous compression state
        prev_compression = compression
    
    if config.verbose:
        regime_counts = {}
        for result in results:
            regime = result.get("volRegime", "UNKNOWN")
            regime_counts[regime] = regime_counts.get(regime, 0) + 1
        
        logger.info(f"Volatility analysis complete: {len(results)} results")
        for regime, count in regime_counts.items():
            logger.info(f"  {regime}: {count} candles")
    
    return results

