"""
Volatility Detection Module - Enhanced Version
Advanced Volatility Regime Detection Engine

IMPROVEMENTS:
- Bollinger Band width calculation
- Keltner Channel width calculation  
- Historical volatility percentile
- Volatility clustering detection
- Better regime transitions
- Z-score normalization

Features:
- Realized volatility (log returns)
- ATR-based volatility
- Volatility compression & expansion
- Regime classification with transitions
- Bollinger/Keltner width metrics
- Historical percentile ranking

Version: 2.0 (Enhanced)
"""

from typing import List, Dict, Optional, Any, Tuple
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


# ============================================================================
# TYPE DEFINITIONS
# ============================================================================

class VolatilityResult(TypedDict, total=False):
    """Enhanced volatility analysis result structure"""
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
    bbWidth: Optional[float]  # Bollinger Band width
    kcWidth: Optional[float]  # Keltner Channel width
    squeeze: bool  # BB width < KC width (squeeze)
    volPercentile: Optional[float]  # Historical percentile (0-100)
    volZScore: Optional[float]  # Z-score of current volatility
    regimeTransition: bool  # True if regime just changed
    timestamp: Optional[Any]


@dataclass
class VolatilityConfig:
    """Configuration for volatility detection"""
    vol_window: int = 20  # Window for realized volatility calculation
    atr_window: int = 14  # Window for ATR calculation
    regime_window: int = 100  # Window for baseline volatility calculation
    compression_threshold: float = 0.6  # Threshold for compression detection
    expansion_threshold: float = 1.4  # Threshold for expansion detection
    annualization_factor: float = 252.0  # Trading days per year
    bb_period: int = 20  # Bollinger Band period
    bb_std: float = 2.0  # Bollinger Band standard deviations
    kc_period: int = 20  # Keltner Channel period
    kc_mult: float = 1.5  # Keltner Channel ATR multiplier
    percentile_window: int = 252  # Window for percentile calculation (1 year)
    verbose: bool = False


# ============================================================================
# CORE VOLATILITY CALCULATIONS
# ============================================================================

def compute_log_returns(close_prices: List[float]) -> List[Optional[float]]:
    """Compute log returns from close prices"""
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
    """Calculate realized volatility (rolling standard deviation)"""
    if len(log_returns) < window:
        return [None] * len(log_returns)
    
    volatilities = []
    
    for i in range(len(log_returns)):
        if i < window - 1:
            volatilities.append(None)
        else:
            window_returns = [r for r in log_returns[i - window + 1:i + 1] if r is not None]
            
            if len(window_returns) < 2:
                volatilities.append(None)
            else:
                mean = sum(window_returns) / len(window_returns)
                variance = sum((r - mean) ** 2 for r in window_returns) / len(window_returns)
                std_dev = math.sqrt(variance)
                annualized_vol = std_dev * math.sqrt(annualization_factor)
                volatilities.append(annualized_vol)
    
    return volatilities


def average_true_range(
    chart_data: Dict[str, Any],
    window: int
) -> List[Optional[float]]:
    """Calculate Average True Range (ATR)"""
    highs = chart_data.get("high", [])
    lows = chart_data.get("low", [])
    closes = chart_data.get("close", [])
    
    if not highs or not lows or not closes or len(highs) < 2:
        return [None] * len(highs) if highs else []
    
    true_ranges = []
    for i in range(len(highs)):
        if i == 0:
            true_ranges.append(None)
        else:
            tr1 = highs[i] - lows[i]
            tr2 = abs(highs[i] - closes[i - 1])
            tr3 = abs(lows[i] - closes[i - 1])
            true_ranges.append(max(tr1, tr2, tr3))
    
    atr_values = []
    for i in range(len(true_ranges)):
        if i < window - 1:
            atr_values.append(None)
        else:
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
    """Calculate volatility ratio (current / baseline)"""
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


# ============================================================================
# BOLLINGER BANDS & KELTNER CHANNELS
# ============================================================================

def calculate_bollinger_bandwidth(
    close_prices: List[float],
    period: int = 20,
    num_std: float = 2.0
) -> List[Optional[float]]:
    """
    Calculate Bollinger Band Width
    
    Width = (Upper Band - Lower Band) / Middle Band
    Useful for detecting volatility compression
    
    Returns:
        List of BB width values (0-1 typically, higher = more volatile)
    """
    if len(close_prices) < period:
        return [None] * len(close_prices)
    
    widths = []
    
    for i in range(len(close_prices)):
        if i < period - 1:
            widths.append(None)
        else:
            window = close_prices[i - period + 1:i + 1]
            
            # Calculate SMA and standard deviation
            sma = sum(window) / len(window)
            variance = sum((p - sma) ** 2 for p in window) / len(window)
            std_dev = math.sqrt(variance)
            
            # Calculate bands
            upper_band = sma + (num_std * std_dev)
            lower_band = sma - (num_std * std_dev)
            
            # Calculate width (normalized)
            if sma > 0:
                width = (upper_band - lower_band) / sma
                widths.append(width)
            else:
                widths.append(None)
    
    return widths


def calculate_keltner_width(
    chart_data: Dict[str, Any],
    period: int = 20,
    atr_mult: float = 1.5
) -> List[Optional[float]]:
    """
    Calculate Keltner Channel Width
    
    Width = (Upper Channel - Lower Channel) / EMA
    Uses ATR instead of standard deviation
    
    Returns:
        List of KC width values
    """
    closes = chart_data.get("close", [])
    if len(closes) < period:
        return [None] * len(closes)
    
    # Calculate ATR
    atr_values = average_true_range(chart_data, period)
    
    widths = []
    
    for i in range(len(closes)):
        if i < period - 1 or atr_values[i] is None:
            widths.append(None)
        else:
            # Calculate EMA (using SMA for simplicity)
            window = closes[i - period + 1:i + 1]
            ema = sum(window) / len(window)
            
            # Calculate channels
            upper_channel = ema + (atr_mult * atr_values[i])
            lower_channel = ema - (atr_mult * atr_values[i])
            
            # Calculate width
            if ema > 0:
                width = (upper_channel - lower_channel) / ema
                widths.append(width)
            else:
                widths.append(None)
    
    return widths


def detect_squeeze(bb_width: Optional[float], kc_width: Optional[float]) -> bool:
    """
    Detect TTM Squeeze (Bollinger Bands inside Keltner Channels)
    
    Squeeze = BB width < KC width
    Indicates extreme compression before potential breakout
    """
    if bb_width is None or kc_width is None:
        return False
    return bb_width < kc_width


# ============================================================================
# PERCENTILE & Z-SCORE
# ============================================================================

def calculate_percentile(
    values: List[Optional[float]],
    window: int
) -> List[Optional[float]]:
    """
    Calculate percentile rank of current value within window
    
    Returns:
        List of percentile values (0-100)
    """
    if len(values) < window:
        return [None] * len(values)
    
    percentiles = []
    
    for i in range(len(values)):
        if i < window - 1 or values[i] is None:
            percentiles.append(None)
        else:
            current_val = values[i]
            window_vals = [v for v in values[i - window + 1:i + 1] if v is not None]
            
            if len(window_vals) < 2:
                percentiles.append(None)
            else:
                # Count how many values are below current
                below_count = sum(1 for v in window_vals if v < current_val)
                percentile = (below_count / len(window_vals)) * 100
                percentiles.append(percentile)
    
    return percentiles


def calculate_zscore(
    values: List[Optional[float]],
    window: int
) -> List[Optional[float]]:
    """
    Calculate Z-score (standard deviations from mean)
    
    Returns:
        List of Z-score values (typically -3 to +3)
    """
    if len(values) < window:
        return [None] * len(values)
    
    zscores = []
    
    for i in range(len(values)):
        if i < window - 1 or values[i] is None:
            zscores.append(None)
        else:
            current_val = values[i]
            window_vals = [v for v in values[i - window + 1:i + 1] if v is not None]
            
            if len(window_vals) < 2:
                zscores.append(None)
            else:
                mean = sum(window_vals) / len(window_vals)
                variance = sum((v - mean) ** 2 for v in window_vals) / len(window_vals)
                std_dev = math.sqrt(variance)
                
                if std_dev > 0:
                    zscore = (current_val - mean) / std_dev
                    zscores.append(zscore)
                else:
                    zscores.append(0.0)
    
    return zscores


# ============================================================================
# REGIME CLASSIFICATION
# ============================================================================

def classify_regime(vol_ratio: Optional[float]) -> str:
    """Classify volatility regime"""
    if vol_ratio is None:
        return "UNKNOWN"
    
    if vol_ratio < 0.8:
        return "LOW_VOL"
    elif vol_ratio <= 1.2:
        return "NORMAL_VOL"
    else:
        return "HIGH_VOL"


def detect_compression(vol_ratio: Optional[float], threshold: float = 0.6) -> bool:
    """Detect volatility compression"""
    if vol_ratio is None:
        return False
    return vol_ratio < threshold


def detect_expansion(vol_ratio: Optional[float], threshold: float = 1.4) -> bool:
    """Detect volatility expansion"""
    if vol_ratio is None:
        return False
    return vol_ratio > threshold


# ============================================================================
# MAIN ANALYSIS FUNCTION
# ============================================================================

def calculate_volatility_analysis(
    chart_data: Dict[str, Any],
    config: Optional[VolatilityConfig] = None
) -> List[VolatilityResult]:
    """
    Calculate comprehensive volatility analysis
    
    Args:
        chart_data: Dictionary with OHLC data
        config: VolatilityConfig object
    
    Returns:
        List of VolatilityResult objects
    """
    if config is None:
        config = VolatilityConfig()
    
    close_prices = chart_data.get("close", [])
    timestamps = chart_data.get("x", [])
    
    if not close_prices or len(close_prices) == 0:
        if config.verbose:
            logger.warning("No close prices provided")
        return []
    
    n = len(close_prices)
    
    # Core volatility calculations
    log_returns = compute_log_returns(close_prices)
    realized_vols = realized_volatility(log_returns, config.vol_window, config.annualization_factor)
    atr_values = average_true_range(chart_data, config.atr_window)
    
    # ATR percentage
    atr_pct = []
    for i in range(n):
        if atr_values[i] is not None and close_prices[i] > 0:
            atr_pct.append(atr_values[i] / close_prices[i])
        else:
            atr_pct.append(None)
    
    # Volatility ratio
    vol_ratios = volatility_ratio(realized_vols, config.regime_window)
    
    # Bollinger & Keltner widths
    bb_widths = calculate_bollinger_bandwidth(close_prices, config.bb_period, config.bb_std)
    kc_widths = calculate_keltner_width(chart_data, config.kc_period, config.kc_mult)
    
    # Percentile & Z-score
    vol_percentiles = calculate_percentile(realized_vols, config.percentile_window)
    vol_zscores = calculate_zscore(realized_vols, config.percentile_window)
    
    # Build results
    results = []
    prev_compression = False
    prev_regime = None
    
    for i in range(n):
        vol_ratio = vol_ratios[i] if i < len(vol_ratios) else None
        
        # Classify regime
        regime = classify_regime(vol_ratio)
        
        # Detect compression and expansion
        compression = detect_compression(vol_ratio, config.compression_threshold)
        expansion = detect_expansion(vol_ratio, config.expansion_threshold)
        
        # Detect breakout
        breakout = expansion and prev_compression
        
        # Detect squeeze
        bb_w = bb_widths[i] if i < len(bb_widths) else None
        kc_w = kc_widths[i] if i < len(kc_widths) else None
        squeeze = detect_squeeze(bb_w, kc_w)
        
        # Detect regime transition
        regime_transition = (prev_regime is not None and 
                            prev_regime != regime and 
                            regime != "UNKNOWN")
        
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
            "volatilityBreakout": breakout,
            "bbWidth": bb_w,
            "kcWidth": kc_w,
            "squeeze": squeeze,
            "volPercentile": vol_percentiles[i] if i < len(vol_percentiles) else None,
            "volZScore": vol_zscores[i] if i < len(vol_zscores) else None,
            "regimeTransition": regime_transition,
            "timestamp": timestamps[i] if i < len(timestamps) else None
        }
        
        results.append(result)
        
        # Update state
        prev_compression = compression
        prev_regime = regime
    
    if config.verbose:
        regime_counts = {}
        squeeze_count = 0
        breakout_count = 0
        
        for result in results:
            regime = result.get("volRegime", "UNKNOWN")
            regime_counts[regime] = regime_counts.get(regime, 0) + 1
            if result.get("squeeze"):
                squeeze_count += 1
            if result.get("volatilityBreakout"):
                breakout_count += 1
        
        logger.info(f"Volatility analysis complete: {len(results)} results")
        for regime, count in regime_counts.items():
            logger.info(f"  {regime}: {count} candles")
        logger.info(f"  Squeezes: {squeeze_count}")
        logger.info(f"  Breakouts: {breakout_count}")
    
    return results


# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================

def get_current_regime(results: List[VolatilityResult]) -> str:
    """Get most recent volatility regime"""
    if not results:
        return "UNKNOWN"
    return results[-1].get("volRegime", "UNKNOWN")


def count_consecutive_regime(results: List[VolatilityResult], regime: str) -> int:
    """Count consecutive candles in given regime from end"""
    count = 0
    for result in reversed(results):
        if result.get("volRegime") == regime:
            count += 1
        else:
            break
    return count


def is_in_squeeze(results: List[VolatilityResult], lookback: int = 5) -> bool:
    """Check if currently in squeeze (last N candles)"""
    if len(results) < lookback:
        return False
    
    recent = results[-lookback:]
    squeeze_count = sum(1 for r in recent if r.get("squeeze", False))
    return squeeze_count >= lookback // 2  # At least half


# ============================================================================
# EXPORTS
# ============================================================================

__all__ = [
    'calculate_volatility_analysis',
    'VolatilityConfig',
    'VolatilityResult',
    'get_current_regime',
    'count_consecutive_regime',
    'is_in_squeeze',
]
