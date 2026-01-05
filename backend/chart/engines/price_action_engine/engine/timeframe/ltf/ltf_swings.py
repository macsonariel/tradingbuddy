"""LTF Swings - Lower Timeframe swing handling."""
from typing import List

from backend.chart.engines.price_action_engine.engine.schemas import Candle, SwingPoint
from backend.chart.engines.price_action_engine.engine.detectors.swings import (
    detect_swings, classify_swings, score_swings, SwingDetectorConfig
)


def get_lookback_for_timeframe(timeframe: str) -> int:
    """Get appropriate lookback for timeframe."""
    lookback_map = {
        "1m": 3,
        "5m": 3,
        "15m": 3,
        "30m": 4,
        "1h": 4,
        "4h": 5,
        "1d": 5,
        "1w": 7,
        "1M": 7
    }
    return lookback_map.get(timeframe, 3)


def get_ltf_swings(
    candles: List[Candle],
    timeframe: str
) -> List[SwingPoint]:
    """Get LTF (all) swings.
    
    Args:
        candles: LTF candle data
        timeframe: LTF timeframe string
        
    Returns:
        List of all swing points (internal + external)
    """
    # Use timeframe-appropriate lookback
    lookback = get_lookback_for_timeframe(timeframe)
    config = SwingDetectorConfig(lookback=lookback)
    
    swings = detect_swings(candles, timeframe, config)
    swings = score_swings(candles, swings)
    swings = classify_swings(swings)
    return swings
