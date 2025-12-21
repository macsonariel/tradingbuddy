"""
Impulse and Consolidation Phase Scanner
========================================

Detects market phases based on price action characteristics:
- IMPULSE: Strong directional movement with expanding range and volume
- CONSOLIDATION: Sideways movement with contracting range and lower volume

Detection Criteria:
- ATR-normalized price range (expanding = impulse, contracting = consolidation)
- Volume analysis (relative to moving average)
- Directional consistency (% of candles moving in same direction)
- Strength scoring (0-100 scale)
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Dict, List, Any, Optional

logger = logging.getLogger(__name__)


@dataclass
class ImpulseConsolidationPhase:
    """Represents an impulse or consolidation phase"""
    kind: str  # 'impulse' or 'consolidation'
    direction: str  # 'bullish', 'bearish', or 'neutral'
    start_idx: int
    end_idx: int
    start_time: Any
    end_time: Any
    start_price: float
    end_price: float
    high: float
    low: float
    strength: float  # 0-100 score
    avg_volume_ratio: float  # Volume vs MA
    atr_expansion: float  # ATR change percentage

    def to_dict(self) -> Dict:
        """Convert to dictionary"""
        return {
            'kind': self.kind,
            'direction': self.direction,
            'start_idx': self.start_idx,
            'end_idx': self.end_idx,
            'start_time': self.start_time,
            'end_time': self.end_time,
            'timestamp': self.start_time,
            'start_price': self.start_price,
            'end_price': self.end_price,
            'high': self.high,
            'low': self.low,
            'strength': self.strength,
            'avg_volume_ratio': self.avg_volume_ratio,
            'atr_expansion': self.atr_expansion,
        }


def calculate_atr(high: List[float], low: List[float], close: List[float], period: int = 14) -> List[float]:
    """
    Calculate Average True Range (ATR).

    Args:
        high: List of high prices
        low: List of low prices
        close: List of close prices
        period: ATR period (default 14)

    Returns:
        List of ATR values
    """
    if len(high) < period + 1:
        return [0.0] * len(high)

    # Calculate True Range
    tr = []
    for i in range(len(high)):
        if i == 0:
            tr.append(high[i] - low[i])
        else:
            hl = high[i] - low[i]
            hc = abs(high[i] - close[i-1])
            lc = abs(low[i] - close[i-1])
            tr.append(max(hl, hc, lc))

    # Calculate ATR using EMA
    atr = []
    for i in range(len(tr)):
        if i < period:
            atr.append(0.0)
        elif i == period:
            atr.append(sum(tr[i-period+1:i+1]) / period)
        else:
            atr.append((atr[i-1] * (period - 1) + tr[i]) / period)

    return atr


def detect_impulse_consolidation(
    chart_data: Dict,
    window_size: int = 20,
    min_phase_length: int = 5,
    atr_period: int = 14,
    volume_ma_period: int = 20,
) -> List[ImpulseConsolidationPhase]:
    """
    Detect impulse and consolidation phases in price data.

    Args:
        chart_data: Dict with 'open', 'high', 'low', 'close', 'volume', 'time'
        window_size: Rolling window for phase detection (default 20)
        min_phase_length: Minimum bars for a valid phase (default 5)
        atr_period: Period for ATR calculation (default 14)
        volume_ma_period: Period for volume moving average (default 20)

    Returns:
        List of ImpulseConsolidationPhase objects
    """
    try:
        # Extract data
        high = chart_data.get('high', [])
        low = chart_data.get('low', [])
        close = chart_data.get('close', [])
        open_prices = chart_data.get('open', [])
        volume = chart_data.get('volume', [])
        time = chart_data.get('time', [])

        if len(close) < window_size + atr_period:
            logger.warning(f"Insufficient data for impulse/consolidation detection: {len(close)} bars")
            return []

        # Calculate ATR
        atr = calculate_atr(high, low, close, atr_period)

        # Calculate volume MA
        volume_ma = []
        for i in range(len(volume)):
            if i < volume_ma_period:
                volume_ma.append(sum(volume[:i+1]) / (i+1) if i > 0 else volume[0])
            else:
                volume_ma.append(sum(volume[i-volume_ma_period:i]) / volume_ma_period)

        # Detect phases using sliding window
        phases = []
        i = atr_period + window_size

        while i < len(close):
            window_start = i - window_size
            window_end = i

            # Skip if we already classified this as part of a phase
            if phases and window_start < phases[-1].end_idx:
                i += 1
                continue

            # Analyze window
            phase = _analyze_window(
                high=high[window_start:window_end],
                low=low[window_start:window_end],
                close=close[window_start:window_end],
                open_prices=open_prices[window_start:window_end],
                volume=volume[window_start:window_end],
                atr=atr[window_start:window_end],
                volume_ma=volume_ma[window_start:window_end],
                time=time[window_start:window_end],
                start_idx=window_start,
            )

            if phase and (window_end - window_start) >= min_phase_length:
                # Try to extend phase
                extended_phase = _extend_phase(
                    phase=phase,
                    high=high,
                    low=low,
                    close=close,
                    open_prices=open_prices,
                    volume=volume,
                    atr=atr,
                    volume_ma=volume_ma,
                    time=time,
                    max_idx=len(close) - 1,
                    min_length=min_phase_length,
                )

                if extended_phase.end_idx - extended_phase.start_idx >= min_phase_length:
                    phases.append(extended_phase)
                    i = extended_phase.end_idx + 1
                else:
                    i += 1
            else:
                i += 1

        logger.info(f"Detected {len(phases)} impulse/consolidation phases")
        return phases

    except Exception as e:
        logger.error(f"Error detecting impulse/consolidation phases: {e}", exc_info=True)
        return []


def _analyze_window(
    high: List[float],
    low: List[float],
    close: List[float],
    open_prices: List[float],
    volume: List[float],
    atr: List[float],
    volume_ma: List[float],
    time: List[Any],
    start_idx: int,
) -> Optional[ImpulseConsolidationPhase]:
    """
    Analyze a window to determine if it's an impulse or consolidation.

    Returns:
        ImpulseConsolidationPhase object or None
    """
    if len(close) < 5 or not atr or not volume_ma:
        return None

    # Calculate metrics
    price_range = max(high) - min(low)
    avg_atr = sum(atr) / len(atr) if atr else 0
    atr_normalized_range = (price_range / avg_atr) if avg_atr > 0 else 0

    # Volume analysis
    valid_volume_ma = [v for v in volume_ma if v > 0]
    if valid_volume_ma and sum(valid_volume_ma) > 0:
        avg_volume_ratio = (sum(volume) / len(volume)) / (sum(valid_volume_ma) / len(valid_volume_ma))
    else:
        avg_volume_ratio = 1.0

    # ATR expansion/contraction
    if len(atr) >= 2:
        atr_start = sum(atr[:len(atr)//2]) / (len(atr)//2)
        atr_end = sum(atr[len(atr)//2:]) / (len(atr) - len(atr)//2)
        atr_expansion = ((atr_end - atr_start) / atr_start * 100) if atr_start > 0 else 0
    else:
        atr_expansion = 0

    # Directional consistency
    bullish_candles = sum(1 for i in range(len(close)) if close[i] > open_prices[i])
    bearish_candles = sum(1 for i in range(len(close)) if close[i] < open_prices[i])
    total_candles = len(close)

    bullish_pct = bullish_candles / total_candles
    bearish_pct = bearish_candles / total_candles
    directional_consistency = max(bullish_pct, bearish_pct)

    # Determine direction
    price_change = close[-1] - close[0]
    price_change_pct = (price_change / close[0] * 100) if close[0] > 0 else 0

    if price_change > 0:
        direction = 'bullish'
    elif price_change < 0:
        direction = 'bearish'
    else:
        direction = 'neutral'

    # IMPULSE SCORING (0-100)
    # Requirements: Large range, expanding ATR, high directional consistency, elevated volume
    impulse_score = 0

    # 1. Range factor (35 points)
    if atr_normalized_range >= 3.0:
        impulse_score += 35
    elif atr_normalized_range >= 2.5:
        impulse_score += 30
    elif atr_normalized_range >= 2.0:
        impulse_score += 25
    elif atr_normalized_range >= 1.5:
        impulse_score += 15

    # 2. ATR expansion factor (25 points)
    if atr_expansion >= 20:
        impulse_score += 25
    elif atr_expansion >= 15:
        impulse_score += 20
    elif atr_expansion >= 10:
        impulse_score += 15
    elif atr_expansion >= 5:
        impulse_score += 10

    # 3. Directional consistency factor (25 points)
    if directional_consistency >= 0.85:
        impulse_score += 25
    elif directional_consistency >= 0.75:
        impulse_score += 20
    elif directional_consistency >= 0.65:
        impulse_score += 15
    elif directional_consistency >= 0.55:
        impulse_score += 10

    # 4. Volume factor (15 points)
    if avg_volume_ratio >= 1.5:
        impulse_score += 15
    elif avg_volume_ratio >= 1.3:
        impulse_score += 12
    elif avg_volume_ratio >= 1.1:
        impulse_score += 8

    # CONSOLIDATION SCORING (0-100)
    # Requirements: Small range, contracting ATR, low directional consistency, normal/low volume
    consolidation_score = 0

    # 1. Range factor (35 points)
    if atr_normalized_range <= 0.5:
        consolidation_score += 35
    elif atr_normalized_range <= 0.7:
        consolidation_score += 30
    elif atr_normalized_range <= 0.9:
        consolidation_score += 25
    elif atr_normalized_range <= 1.1:
        consolidation_score += 15

    # 2. ATR contraction factor (25 points)
    if atr_expansion <= -15:
        consolidation_score += 25
    elif atr_expansion <= -10:
        consolidation_score += 20
    elif atr_expansion <= -5:
        consolidation_score += 15
    elif atr_expansion <= 0:
        consolidation_score += 10

    # 3. Directional consistency factor (25 points) - INVERSE
    if directional_consistency <= 0.55:
        consolidation_score += 25
    elif directional_consistency <= 0.60:
        consolidation_score += 20
    elif directional_consistency <= 0.65:
        consolidation_score += 15
    elif directional_consistency <= 0.70:
        consolidation_score += 10

    # 4. Volume factor (15 points) - INVERSE
    if avg_volume_ratio <= 0.8:
        consolidation_score += 15
    elif avg_volume_ratio <= 0.9:
        consolidation_score += 12
    elif avg_volume_ratio <= 1.0:
        consolidation_score += 8

    # Determine phase type
    # Require minimum score of 50 for classification
    if impulse_score >= 50 and impulse_score > consolidation_score:
        kind = 'impulse'
        strength = impulse_score
    elif consolidation_score >= 50 and consolidation_score > impulse_score:
        kind = 'consolidation'
        strength = consolidation_score
        direction = 'neutral'  # Consolidations are neutral
    else:
        return None  # Unclear phase

    return ImpulseConsolidationPhase(
        kind=kind,
        direction=direction,
        start_idx=start_idx,
        end_idx=start_idx + len(close) - 1,
        start_time=time[0] if time else None,
        end_time=time[-1] if time else None,
        start_price=close[0],
        end_price=close[-1],
        high=max(high),
        low=min(low),
        strength=strength,
        avg_volume_ratio=avg_volume_ratio,
        atr_expansion=atr_expansion,
    )


def _extend_phase(
    phase: ImpulseConsolidationPhase,
    high: List[float],
    low: List[float],
    close: List[float],
    open_prices: List[float],
    volume: List[float],
    atr: List[float],
    volume_ma: List[float],
    time: List[Any],
    max_idx: int,
    min_length: int,
) -> ImpulseConsolidationPhase:
    """
    Try to extend a detected phase forward while it maintains characteristics.

    Returns:
        Extended ImpulseConsolidationPhase object
    """
    current_end = phase.end_idx
    extended_end = current_end

    # Try to extend forward up to 30 bars
    for i in range(current_end + 1, min(current_end + 30, max_idx + 1)):
        window_start = phase.start_idx
        window_end = i

        # Don't create too small a test window
        if window_end - window_start < min_length:
            continue

        test_phase = _analyze_window(
            high=high[window_start:window_end],
            low=low[window_start:window_end],
            close=close[window_start:window_end],
            open_prices=open_prices[window_start:window_end],
            volume=volume[window_start:window_end],
            atr=atr[window_start:window_end],
            volume_ma=volume_ma[window_start:window_end],
            time=time[window_start:window_end],
            start_idx=window_start,
        )

        if test_phase and test_phase.kind == phase.kind:
            # Check if direction matches (for impulses)
            if phase.kind == 'impulse' and test_phase.direction != phase.direction:
                break  # Direction changed, stop extending
            extended_end = i
        else:
            break

    # Update phase with extended end
    phase.end_idx = extended_end
    phase.end_time = time[extended_end] if extended_end < len(time) else phase.end_time
    phase.end_price = close[extended_end] if extended_end < len(close) else phase.end_price
    phase.high = max(high[phase.start_idx:extended_end+1])
    phase.low = min(low[phase.start_idx:extended_end+1])

    return phase


def scan_impulse_consolidation(chart_data: Dict, **kwargs) -> Dict[str, Any]:
    """
    Main entry point for impulse/consolidation scanning.

    Args:
        chart_data: Chart data dict with OHLCV
        **kwargs: Additional parameters for detect_impulse_consolidation

    Returns:
        Dict with detected phases
    """
    phases = detect_impulse_consolidation(chart_data, **kwargs)

    return {
        'phases': [p.to_dict() for p in phases],
        'phase_count': len(phases),
        'impulse_count': sum(1 for p in phases if p.kind == 'impulse'),
        'consolidation_count': sum(1 for p in phases if p.kind == 'consolidation'),
        'bullish_impulse_count': sum(1 for p in phases if p.kind == 'impulse' and p.direction == 'bullish'),
        'bearish_impulse_count': sum(1 for p in phases if p.kind == 'impulse' and p.direction == 'bearish'),
    }


__all__ = ['ImpulseConsolidationPhase', 'detect_impulse_consolidation', 'scan_impulse_consolidation']
