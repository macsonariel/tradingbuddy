"""LTF Snapshot Builder - build LTF market snapshot."""
from typing import List

from backend.chart.engines.price_action_engine.engine.schemas import (
    Candle, MarketSnapshot,
    SwingPoint, StructureBreak, ProtectedLevel,
    LiquidityPool, LiquiditySweep, PriceRange
)
from backend.chart.engines.price_action_engine.engine.detectors.ranges import detect_ranges, detect_compression
from backend.chart.engines.price_action_engine.engine.detectors.imbalance import detect_fvgs


def build_ltf_snapshot(
    symbol: str,
    timeframe: str,
    candles: List[Candle],
    swings: List[SwingPoint],
    structure_breaks: List[StructureBreak],
    protected_levels: List[ProtectedLevel],
    liquidity_pools: List[LiquidityPool],
    sweeps: List[LiquiditySweep]
) -> MarketSnapshot:
    """Build complete LTF snapshot.
    
    Args:
        symbol: Trading symbol
        timeframe: LTF timeframe
        candles: LTF candles
        swings: Detected swings
        structure_breaks: Detected structure breaks
        protected_levels: Tracked protected levels
        liquidity_pools: Detected liquidity pools
        sweeps: Detected sweeps
        
    Returns:
        Complete MarketSnapshot
    """
    current_price = candles[-1].close if candles else 0.0
    timestamp = candles[-1].timestamp if candles else 0
    
    # Detect ranges and FVGs on LTF
    ranges = detect_ranges(candles, timeframe)
    fvgs = detect_fvgs(candles, timeframe)
    
    # Get compression state
    _, volatility_state = detect_compression(candles)
    
    # Find active range
    active_range = next((r for r in ranges if r.active), None)
    in_range = active_range is not None
    
    # Determine value zone
    value_zone = "equilibrium"
    if active_range:
        if current_price >= active_range.premium_zone:
            value_zone = "premium"
        elif current_price <= active_range.discount_zone:
            value_zone = "discount"
    
    return MarketSnapshot(
        symbol=symbol,
        timeframe=timeframe,
        timestamp=timestamp,
        current_price=current_price,
        swings=swings,
        structure_breaks=structure_breaks,
        protected_levels=protected_levels,
        ranges=ranges,
        active_range=active_range,
        liquidity_pools=liquidity_pools,
        recent_sweeps=sweeps,
        fair_value_gaps=fvgs,
        in_range=in_range,
        value_zone=value_zone,
        volatility_state=volatility_state
    )
