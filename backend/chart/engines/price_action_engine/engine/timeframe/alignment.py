"""HTF/LTF Alignment - rules for aligning timeframes."""
from typing import Tuple

from backend.chart.engines.price_action_engine.engine.schemas import MarketSnapshot, MultiTimeframeSnapshot


def determine_alignment(
    htf: MarketSnapshot,
    ltf: MarketSnapshot
) -> str:
    """Determine alignment between HTF and LTF.
    
    Args:
        htf: Higher timeframe snapshot
        ltf: Lower timeframe snapshot
        
    Returns:
        Alignment status: "aligned" | "divergent" | "neutral"
    
    NO BIAS - just factual alignment check.
    """
    # Get last structure break direction for each
    htf_direction = None
    ltf_direction = None
    
    if htf.structure_breaks:
        htf_direction = htf.structure_breaks[-1].direction
    
    if ltf.structure_breaks:
        ltf_direction = ltf.structure_breaks[-1].direction
    
    # Determine alignment
    if htf_direction is None or ltf_direction is None:
        return "neutral"
    
    if htf_direction == ltf_direction:
        return "aligned"
    else:
        return "divergent"


def build_mtf_snapshot(
    htf: MarketSnapshot,
    ltf: MarketSnapshot
) -> MultiTimeframeSnapshot:
    """Build multi-timeframe snapshot.
    
    Args:
        htf: Higher timeframe snapshot
        ltf: Lower timeframe snapshot
        
    Returns:
        Combined MTF snapshot
    """
    alignment = determine_alignment(htf, ltf)
    
    return MultiTimeframeSnapshot(
        htf=htf,
        ltf=ltf,
        alignment=alignment
    )
