"""LTF Liquidity - Lower Timeframe liquidity handling."""
from typing import List, Tuple

from backend.chart.engines.price_action_engine.engine.schemas import Candle, SwingPoint, LiquidityPool, LiquiditySweep
from backend.chart.engines.price_action_engine.engine.detectors.liquidity import detect_equal_levels, detect_liquidity_sweeps


def get_ltf_liquidity(
    candles: List[Candle],
    swings: List[SwingPoint],
    timeframe: str
) -> Tuple[List[LiquidityPool], List[LiquiditySweep]]:
    """Get LTF liquidity pools and sweeps.
    
    Args:
        candles: LTF candle data
        swings: LTF swing points
        timeframe: LTF timeframe string
        
    Returns:
        Tuple of (liquidity_pools, sweeps)
    """
    pools = detect_equal_levels(swings, timeframe)
    sweeps = detect_liquidity_sweeps(candles, pools, timeframe)
    
    return pools, sweeps
