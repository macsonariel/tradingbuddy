"""LTF Structure - Lower Timeframe structure handling."""
from typing import List, Tuple

from backend.chart.engines.price_action_engine.engine.schemas import Candle, SwingPoint, StructureBreak, ProtectedLevel
from backend.chart.engines.price_action_engine.engine.detectors.structure import detect_structure_breaks, track_protected_levels


def get_ltf_structure(
    candles: List[Candle],
    swings: List[SwingPoint],
    timeframe: str
) -> Tuple[List[StructureBreak], List[ProtectedLevel]]:
    """Get LTF structure breaks and protected levels.
    
    Args:
        candles: LTF candle data
        swings: LTF swing points
        timeframe: LTF timeframe string
        
    Returns:
        Tuple of (structure_breaks, protected_levels)
    """
    breaks = detect_structure_breaks(candles, swings, timeframe)
    levels = track_protected_levels(swings, breaks, candles, timeframe)
    
    return breaks, levels
