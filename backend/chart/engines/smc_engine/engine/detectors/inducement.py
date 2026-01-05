"""Inducement Detector - detect minor liquidity traps.

Inducement is a minor swing high/low that creates a small liquidity
pool used to stop-hunt retail traders before the real move.
"""
from typing import List
from backend.chart.engines.price_action_engine.engine.schemas import Candle, SwingPoint
from backend.chart.engines.smc_engine.engine.schemas import Inducement


def detect_inducements(
    candles: List[Candle],
    swings: List[SwingPoint],
    timeframe: str
) -> List[Inducement]:
    """Detect Inducement levels from minor swings.
    
    Args:
        candles: List of Candle objects
        swings: List of SwingPoint objects (from price action engine)
        timeframe: Timeframe string
        
    Returns:
        List of detected Inducement objects
    """
    if not swings or len(swings) < 2:
        return []
    
    inducements: List[Inducement] = []
    
    # Filter to internal (minor) swings only
    minor_swings = [s for s in swings if s.degree == 'internal']
    
    for i, swing in enumerate(minor_swings):
        # Check if this minor swing was swept (liquidity taken)
        swept, swept_ts = _check_if_swept(candles, swing)
        
        inducement = Inducement(
            id=f"ind_{swing.id}",
            index=swing.index,
            timestamp=swing.timestamp,
            price=swing.price,
            direction='above' if swing.kind == 'high' else 'below',
            swept=swept,
            swept_timestamp=swept_ts,
            strength=swing.strength,
            timeframe=timeframe
        )
        
        inducements.append(inducement)
    
    return inducements


def _check_if_swept(candles: List[Candle], swing: SwingPoint) -> tuple:
    """Check if a swing point's liquidity was taken.
    
    Returns (swept: bool, swept_timestamp: int)
    """
    if swing.index >= len(candles) - 1:
        return (False, 0)
    
    for i in range(swing.index + 1, len(candles)):
        candle = candles[i]
        
        if swing.kind == 'high':
            # Check if high was taken out
            if candle.high > swing.price:
                return (True, candle.timestamp)
        else:
            # Check if low was taken out
            if candle.low < swing.price:
                return (True, candle.timestamp)
    
    return (False, 0)
