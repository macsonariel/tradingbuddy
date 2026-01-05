"""Breaker Block Detector - detect failed Order Blocks.

A Breaker Block is an Order Block that price has broken through,
indicating the original institutional intent failed.
"""
from typing import List
from backend.chart.engines.price_action_engine.engine.schemas import Candle
from backend.chart.engines.smc_engine.engine.schemas import OrderBlock, BreakerBlock


def detect_breaker_blocks(
    candles: List[Candle],
    order_blocks: List[OrderBlock],
    timeframe: str
) -> List[BreakerBlock]:
    """Detect Breaker Blocks from broken Order Blocks.
    
    Args:
        candles: List of Candle objects
        order_blocks: List of detected OrderBlock objects  
        timeframe: Timeframe string
        
    Returns:
        List of detected BreakerBlock objects
    """
    if not candles or not order_blocks:
        return []
    
    breaker_blocks: List[BreakerBlock] = []
    
    for ob in order_blocks:
        if ob.status == 'broken':
            continue  # Already marked as broken
        
        # Find where this OB was broken
        broken_info = _find_break_point(candles, ob)
        
        if broken_info:
            broken_idx, broken_price, broken_ts = broken_info
            
            # Flip direction for breaker
            breaker_direction = 'bearish' if ob.direction == 'bullish' else 'bullish'
            
            breaker = BreakerBlock(
                id=f"bb_{ob.id}",
                original_ob=ob,
                broken_timestamp=broken_ts,
                broken_price=broken_price,
                broken_index=broken_idx,
                direction=breaker_direction
            )
            
            # Check if breaker has been retested
            retest_info = _find_retest(candles, breaker, broken_idx)
            if retest_info:
                breaker.retested = True
                breaker.retest_timestamp = retest_info
            
            breaker_blocks.append(breaker)
            
            # Update original OB status
            ob.status = 'broken'
    
    return breaker_blocks


def _find_break_point(
    candles: List[Candle],
    ob: OrderBlock
) -> tuple:
    """Find where an Order Block was broken.
    
    Returns (index, price, timestamp) or None
    """
    # Start checking from after the OB
    for i in range(ob.index + 1, len(candles)):
        candle = candles[i]
        
        if ob.direction == 'bullish':
            # Demand OB broken when price closes below OB low
            if candle.close < ob.low:
                return (i, candle.close, candle.timestamp)
        else:
            # Supply OB broken when price closes above OB high
            if candle.close > ob.high:
                return (i, candle.close, candle.timestamp)
    
    return None


def _find_retest(
    candles: List[Candle],
    breaker: BreakerBlock,
    from_index: int
) -> int:
    """Find if breaker has been retested.
    
    Returns retest timestamp or 0
    """
    for i in range(from_index + 1, len(candles)):
        candle = candles[i]
        
        if breaker.direction == 'bullish':
            # Bullish breaker (previous supply): retest when price dips to zone
            if candle.low <= breaker.high and candle.close > breaker.low:
                return candle.timestamp
        else:
            # Bearish breaker (previous demand): retest when price rallies to zone
            if candle.high >= breaker.low and candle.close < breaker.high:
                return candle.timestamp
    
    return 0
