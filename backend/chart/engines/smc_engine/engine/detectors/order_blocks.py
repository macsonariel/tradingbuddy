"""Order Block Detector - detect supply/demand zones.

An Order Block is the last bullish (demand) or bearish (supply) candle
before a strong impulsive move in the opposite direction.

Detection criteria:
1. Find strong impulsive moves (3+ consecutive candles in direction)
2. Identify the last opposite-direction candle before the move
3. Score based on move strength and candle characteristics
"""
from dataclasses import dataclass
from typing import List, Optional
from backend.chart.engines.price_action_engine.engine.schemas import Candle
from backend.chart.engines.smc_engine.engine.schemas import OrderBlock


@dataclass
class OrderBlockConfig:
    """Configuration for Order Block detection."""
    min_impulse_candles: int = 3      # Minimum candles for impulsive move
    min_impulse_atr_mult: float = 1.5  # Minimum move size in ATR
    lookback: int = 50                 # How far back to look for OBs


def detect_order_blocks(
    candles: List[Candle],
    timeframe: str,
    config: Optional[OrderBlockConfig] = None
) -> List[OrderBlock]:
    """Detect Order Blocks in candle data.
    
    Args:
        candles: List of Candle objects
        timeframe: Timeframe string
        config: Detection configuration
        
    Returns:
        List of detected OrderBlock objects
    """
    if len(candles) < 10:
        return []
    
    cfg = config or OrderBlockConfig()
    order_blocks: List[OrderBlock] = []
    
    # Calculate ATR for move sizing
    atr = _calculate_atr(candles, 14)
    
    # Scan for impulsive moves and their preceding OBs
    i = cfg.min_impulse_candles
    while i < len(candles):
        # Check for bullish impulse (demand OB before it)
        bullish_impulse = _is_bullish_impulse(
            candles, i - cfg.min_impulse_candles, i, atr, cfg.min_impulse_atr_mult
        )
        
        if bullish_impulse:
            ob = _find_demand_ob(candles, i - cfg.min_impulse_candles, timeframe, atr)
            if ob and not _duplicate_ob(order_blocks, ob):
                order_blocks.append(ob)
                i += cfg.min_impulse_candles
                continue
        
        # Check for bearish impulse (supply OB before it)
        bearish_impulse = _is_bearish_impulse(
            candles, i - cfg.min_impulse_candles, i, atr, cfg.min_impulse_atr_mult
        )
        
        if bearish_impulse:
            ob = _find_supply_ob(candles, i - cfg.min_impulse_candles, timeframe, atr)
            if ob and not _duplicate_ob(order_blocks, ob):
                order_blocks.append(ob)
                i += cfg.min_impulse_candles
                continue
        
        i += 1
    
    return order_blocks


def _calculate_atr(candles: List[Candle], period: int = 14) -> float:
    """Calculate Average True Range."""
    if len(candles) < period + 1:
        return sum(c.spread for c in candles) / len(candles)
    
    tr_values = []
    for i in range(1, len(candles)):
        high = candles[i].high
        low = candles[i].low
        prev_close = candles[i-1].close
        
        tr = max(
            high - low,
            abs(high - prev_close),
            abs(low - prev_close)
        )
        tr_values.append(tr)
    
    return sum(tr_values[-period:]) / period


def _is_bullish_impulse(
    candles: List[Candle],
    start: int,
    end: int,
    atr: float,
    min_mult: float
) -> bool:
    """Check if range is a bullish impulsive move."""
    if start < 0 or end >= len(candles):
        return False
    
    move = candles[end].close - candles[start].open
    if move <= 0:
        return False
    
    # Check move size relative to ATR
    if move < atr * min_mult:
        return False
    
    # Check mostly bullish candles
    bullish_count = sum(
        1 for i in range(start, end + 1) 
        if candles[i].close > candles[i].open
    )
    
    return bullish_count >= (end - start) * 0.6


def _is_bearish_impulse(
    candles: List[Candle],
    start: int,
    end: int,
    atr: float,
    min_mult: float
) -> bool:
    """Check if range is a bearish impulsive move."""
    if start < 0 or end >= len(candles):
        return False
    
    move = candles[start].open - candles[end].close
    if move <= 0:
        return False
    
    if move < atr * min_mult:
        return False
    
    bearish_count = sum(
        1 for i in range(start, end + 1)
        if candles[i].close < candles[i].open
    )
    
    return bearish_count >= (end - start) * 0.6


def _find_demand_ob(
    candles: List[Candle],
    impulse_start: int,
    timeframe: str,
    atr: float
) -> Optional[OrderBlock]:
    """Find the last bearish candle before bullish impulse (demand OB)."""
    for i in range(impulse_start - 1, max(0, impulse_start - 10), -1):
        candle = candles[i]
        # Look for bearish candle (last down candle before up move)
        if candle.close < candle.open:
            strength = min(1.0, candle.spread / atr * 0.5)
            return OrderBlock(
                id=f"ob_d_{i}_{timeframe}",
                index=i,
                timestamp=candle.timestamp,
                high=candle.high,
                low=candle.low,
                open_price=candle.open,
                close_price=candle.close,
                direction='bullish',
                status='fresh',
                strength=strength,
                timeframe=timeframe
            )
    return None


def _find_supply_ob(
    candles: List[Candle],
    impulse_start: int,
    timeframe: str,
    atr: float
) -> Optional[OrderBlock]:
    """Find the last bullish candle before bearish impulse (supply OB)."""
    for i in range(impulse_start - 1, max(0, impulse_start - 10), -1):
        candle = candles[i]
        # Look for bullish candle (last up candle before down move)
        if candle.close > candle.open:
            strength = min(1.0, candle.spread / atr * 0.5)
            return OrderBlock(
                id=f"ob_s_{i}_{timeframe}",
                index=i,
                timestamp=candle.timestamp,
                high=candle.high,
                low=candle.low,
                open_price=candle.open,
                close_price=candle.close,
                direction='bearish',
                status='fresh',
                strength=strength,
                timeframe=timeframe
            )
    return None


def _duplicate_ob(existing: List[OrderBlock], new_ob: OrderBlock) -> bool:
    """Check if OB already exists at similar location."""
    for ob in existing:
        if abs(ob.index - new_ob.index) < 3 and ob.direction == new_ob.direction:
            return True
    return False
