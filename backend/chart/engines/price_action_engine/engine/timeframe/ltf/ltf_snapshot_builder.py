"""LTF Snapshot Builder - build LTF market snapshot."""
from typing import List

from backend.chart.engines.price_action_engine.engine.schemas import (
    Candle, MarketSnapshot,
    SwingPoint, StructureBreak, ProtectedLevel,
    LiquidityPool, LiquiditySweep, PriceRange
)
from backend.chart.engines.price_action_engine.engine.detectors.ranges import detect_ranges, detect_compression
from backend.chart.engines.price_action_engine.engine.detectors.imbalance import detect_fvgs
from backend.chart.engines.core.trackers import collect_recent_events
from backend.chart.engines.core.analyzers import analyze_actionable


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
    current_index = len(candles) - 1 if candles else 0
    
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
    
    # Determine bias from structure breaks
    bias = "neutral"
    if structure_breaks:
        recent = structure_breaks[-5:]
        bullish = sum(1 for sb in recent if sb.direction == "up")
        bearish = sum(1 for sb in recent if sb.direction == "down")
        if bullish > bearish:
            bias = "bullish"
        elif bearish > bullish:
            bias = "bearish"
    
    # Collect recent events ("What just happened?")
    recent_events = collect_recent_events(
        structure_breaks=structure_breaks,
        character_changes=None,
        sweeps=sweeps,
        fvgs=fvgs,
        max_events=10,
        current_index=current_index
    )
    
    # Actionable context
    actionable = analyze_actionable(
        current_price=current_price,
        bias=bias,
        structure_breaks=structure_breaks,
        character_changes=None,
        protected_levels=protected_levels,
        fair_value_gaps=fvgs,
        liquidity_pools=liquidity_pools
    )
    
    # Build snapshot
    snapshot = MarketSnapshot(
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
        recent_events=recent_events,
        actionable=actionable,
        in_range=in_range,
        value_zone=value_zone,
        volatility_state=volatility_state
    )
    
    # Market analysis (Q1-Q10)
    try:
        from backend.chart.engines.core.analyzers import analyze_market
        snapshot.analysis = analyze_market(snapshot)
    except Exception as e:
        import traceback
        print(f"[LTF] analyze_market error: {e}")
        traceback.print_exc()
        snapshot.analysis = None
    
    return snapshot
