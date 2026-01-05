"""HTF Ranges - Higher Timeframe range handling."""
from typing import List

from backend.chart.engines.price_action_engine.engine.schemas import Candle, PriceRange
from backend.chart.engines.price_action_engine.engine.detectors.ranges import detect_ranges


def get_htf_ranges(
    candles: List[Candle],
    timeframe: str
) -> List[PriceRange]:
    """Get HTF consolidation ranges.
    
    Args:
        candles: HTF candle data
        timeframe: HTF timeframe string
        
    Returns:
        List of price ranges
    """
    return detect_ranges(candles, timeframe)
