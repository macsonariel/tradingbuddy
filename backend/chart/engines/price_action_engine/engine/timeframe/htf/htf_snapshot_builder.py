"""HTF Snapshot Builder - build HTF market snapshot."""
from typing import List

from backend.chart.engines.price_action_engine.engine.schemas import (
    Candle, MarketSnapshot,
    SwingPoint, StructureBreak, ProtectedLevel, PriceRange
)
from backend.chart.engines.price_action_engine.engine.detectors.ranges import detect_compression
from backend.chart.engines.price_action_engine.engine.detectors.imbalance import detect_fvgs
from backend.chart.engines.core.trackers import collect_recent_events
from backend.chart.engines.core.analyzers import analyze_actionable, analyze_market, analyze_legs
from backend.chart.engines.core.detectors import detect_patterns, analyze_liquidity


def build_htf_snapshot(
    symbol: str,
    timeframe: str,
    candles: List[Candle],
    swings: List[SwingPoint],
    structure_breaks: List[StructureBreak],
    protected_levels: List[ProtectedLevel],
    ranges: List[PriceRange]
) -> MarketSnapshot:
    """Build complete HTF snapshot."""
    current_price = candles[-1].close if candles else 0.0
    timestamp = candles[-1].timestamp if candles else 0
    current_index = len(candles) - 1 if candles else 0
    
    # Detect FVGs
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
    
    # Determine bias
    bias = "neutral"
    if structure_breaks:
        recent = structure_breaks[-5:]
        bullish = sum(1 for sb in recent if sb.direction == "up")
        bearish = sum(1 for sb in recent if sb.direction == "down")
        if bullish > bearish:
            bias = "bullish"
        elif bearish > bullish:
            bias = "bearish"
    
    # Analyze legs
    legs = analyze_legs(
        swings=swings,
        breaks=structure_breaks,
        sweeps=[],
        candles=candles,
        timeframe=timeframe
    )
    
    # Detect candlestick patterns
    patterns = detect_patterns(candles)
    
    # Analyze liquidity (comprehensive)
    liquidity_result = analyze_liquidity(
        swings=swings,
        candles=candles,
        structure_breaks=structure_breaks,
        protected_levels=protected_levels,
        timeframe=timeframe
    )
    
    # Extract pools and sweeps from analysis
    liquidity_pools = liquidity_result.intact_pools + liquidity_result.swept_pools
    recent_sweeps = liquidity_result.recent_sweeps
    
    # Collect recent events
    recent_events = collect_recent_events(
        structure_breaks=structure_breaks,
        character_changes=None,
        sweeps=recent_sweeps,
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
        recent_sweeps=recent_sweeps,
        fair_value_gaps=fvgs,
        legs=legs,
        patterns=patterns,
        recent_events=recent_events,
        actionable=actionable,
        in_range=in_range,
        value_zone=value_zone,
        volatility_state=volatility_state
    )
    
    # Market analysis (Q1-Q10)
    try:
        snapshot.analysis = analyze_market(snapshot)
    except Exception as e:
        import traceback
        print(f"[HTF] analyze_market error: {e}")
        traceback.print_exc()
        snapshot.analysis = None
    
    return snapshot

