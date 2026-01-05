"""HTF Swings - Higher Timeframe swing handling."""
from typing import List, Optional

from backend.chart.engines.price_action_engine.engine.schemas import Candle, SwingPoint
from backend.chart.engines.price_action_engine.engine.detectors.swings import (
    detect_swings, classify_swings, score_swings, SwingDetectorConfig
)


def get_lookback_for_timeframe(timeframe: str) -> int:
    """Get appropriate lookback for timeframe.
    
    Higher timeframes need larger lookback to filter noise.
    """
    lookback_map = {
        "1m": 3,
        "5m": 3,
        "15m": 3,
        "30m": 4,
        "1h": 4,
        "4h": 5,  # Reduced from 7 to detect more swings
        "1d": 5,  # Reduced from 10 to detect more swings
        "1w": 7,
        "1M": 7
    }
    return lookback_map.get(timeframe, 3)


def get_htf_swings(
    candles: List[Candle],
    timeframe: str
) -> List[SwingPoint]:
    """Get HTF swings (all alternating swings, not just external).
    
    Args:
        candles: HTF candle data
        timeframe: HTF timeframe string
        
    Returns:
        List of classified swing points
    """
    # Use timeframe-appropriate lookback
    lookback = get_lookback_for_timeframe(timeframe)
    config = SwingDetectorConfig(lookback=lookback)
    
    # Detect all swings with appropriate lookback
    swings = detect_swings(candles, timeframe, config)
    
    # Score and classify
    swings = score_swings(candles, swings)
    swings = classify_swings(swings)
    
    # Return all swings (not just external)
    # The classifier already enforces proper alternation
    return swings
