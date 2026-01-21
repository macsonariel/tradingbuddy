"""Core Analysis API Endpoint.

Provides:
- /api/core/analysis - MAIN: Full 8-section analysis with liquidity (use this)
- /api/core/analyze - DEBUG ONLY: Raw core pipeline output (for development)

Note: Analysis uses viewport_candles × 2 for lookback to ensure consistent
results based on what the user sees on their chart.

HTF External Classification:
- For 4H timeframe, Daily swing points define external swings
- External swings on LTF are those that match swing points on HTF
"""
from fastapi import APIRouter, Query, HTTPException
from typing import Dict, Any, List, Optional
from dataclasses import asdict

from backend.chart.data.chart_data_fetcher import async_fetch_and_convert as fetch_and_convert
from backend.chart.engines.core import run_pipeline
from backend.chart.engines.core.analyzers import analyze_market
from backend.chart.engines.core.detectors.htf_swing_classifier import (
    get_htf_for_timeframe, fetch_htf_swings
)
from backend.chart.rendering import RenderOrchestrator

router = APIRouter()


def snapshot_to_dict(snapshot) -> Dict[str, Any]:
    """Convert MarketSnapshot to JSON-serializable dict."""
    result = {
        "symbol": snapshot.symbol,
        "timeframe": snapshot.timeframe,
        "timestamp": snapshot.timestamp,
        "current_price": snapshot.current_price,
        "bias": snapshot.bias,
        "swings": [asdict(s) for s in snapshot.swings],
        "external_high": asdict(snapshot.external_high) if snapshot.external_high else None,
        "external_low": asdict(snapshot.external_low) if snapshot.external_low else None,
        "structure_breaks": [asdict(sb) for sb in snapshot.structure_breaks],
        "character_changes": [asdict(cc) for cc in snapshot.character_changes],
        "legs": [asdict(l) for l in snapshot.legs],
        "protected_levels": [asdict(pl) for pl in snapshot.protected_levels],
        "ranges": [asdict(r) for r in snapshot.ranges],
        "liquidity_pools": [asdict(lp) for lp in snapshot.liquidity_pools],
        "recent_sweeps": [asdict(sw) for sw in snapshot.recent_sweeps],
        "fair_value_gaps": [asdict(fvg) for fvg in snapshot.fair_value_gaps],
        "drawing_zones": [z.to_dict() for z in snapshot.drawing_zones] if snapshot.drawing_zones else [],
        "moves": [asdict(m) for m in snapshot.moves] if snapshot.moves else [],
    }
    
    # Add direction analysis if available
    if snapshot.direction_analysis:
        result["direction_analysis"] = snapshot.direction_analysis.to_dict()
    
    # Add range position if available
    if snapshot.range_position:
        result["range_position"] = snapshot.range_position.to_dict()
    
    # Add S/R analysis if available
    if snapshot.sr_analysis:
        result["sr_analysis"] = {
            "support_zones": [asdict(z) for z in snapshot.sr_analysis.support_zones],
            "resistance_zones": [asdict(z) for z in snapshot.sr_analysis.resistance_zones],
            "all_zones": [asdict(z) for z in snapshot.sr_analysis.all_zones],
            "nearest_support": asdict(snapshot.sr_analysis.nearest_support) if snapshot.sr_analysis.nearest_support else None,
            "nearest_resistance": asdict(snapshot.sr_analysis.nearest_resistance) if snapshot.sr_analysis.nearest_resistance else None,
            "support_count": snapshot.sr_analysis.support_count,
            "resistance_count": snapshot.sr_analysis.resistance_count,
        }
    
    # Add recent events if available
    if snapshot.recent_events:
        result["recent_events"] = [e.to_dict() for e in snapshot.recent_events]
    
    # Add actionable context if available
    if snapshot.actionable:
        result["actionable"] = snapshot.actionable.to_dict()
    
    # Add market analysis if available
    if snapshot.analysis:
        result["analysis"] = snapshot.analysis.to_dict()
    
    # Add interpreter result if available
    if snapshot.interpretation:
        result["interpretation"] = snapshot.interpretation
    
    return result


def _get_htf_direction_swings(swings) -> dict:
    """Get EXTERNAL swings for HTF (Higher Timeframe) direction analysis.
    
    HTF direction is determined by comparing external (structural) swings:
    - HH + HL = Bullish HTF structure
    - LH + LL = Bearish HTF structure
    
    External swings define the structural boundaries of the market.
    """
    if not swings:
        return {"swings": [], "direction": "neutral", "external_count": 0, "total_swings": 0}
    
    # Filter to external swings only
    external_swings = [s for s in swings if getattr(s, 'degree', 'internal') == 'external']
    
    if not external_swings:
        return {"swings": [], "direction": "neutral", "external_count": 0, "total_swings": len(swings)}
    
    # Sort by index (chronological order)
    sorted_externals = sorted(external_swings, key=lambda s: s.index)
    
    # Take the last 4 external swings (or all if fewer)
    last_externals = sorted_externals[-4:] if len(sorted_externals) >= 4 else sorted_externals
    
    # Label each external swing with HH/HL/LH/LL
    result = []
    prev_high = None
    prev_low = None
    
    # Get previous externals for comparison
    all_ext_highs = [s for s in sorted_externals if s.kind == "high"]
    all_ext_lows = [s for s in sorted_externals if s.kind == "low"]
    
    if last_externals:
        first_idx = last_externals[0].index
        for h in reversed(all_ext_highs):
            if h.index < first_idx:
                prev_high = h.price
                break
        for l in reversed(all_ext_lows):
            if l.index < first_idx:
                prev_low = l.price
                break
    
    for swing in last_externals:
        label = ""
        if swing.kind == "high":
            if prev_high is None:
                label = "H"
            elif swing.price > prev_high:
                label = "HH"
            else:
                label = "LH"
            prev_high = swing.price
        elif swing.kind == "low":
            if prev_low is None:
                label = "L"
            elif swing.price > prev_low:
                label = "HL"
            else:
                label = "LL"
            prev_low = swing.price
        
        result.append({
            "index": swing.index,
            "timestamp": swing.timestamp,
            "kind": swing.kind,
            "price": swing.price,
            "degree": "external",
            "label": label
        })
    
    # Determine HTF direction from labels
    labels = [s["label"] for s in result]
    if "HH" in labels and "HL" in labels:
        direction = "bullish"
    elif "LH" in labels and "LL" in labels:
        direction = "bearish"
    elif "HH" in labels or "HL" in labels:
        direction = "bullish"
    elif "LH" in labels or "LL" in labels:
        direction = "bearish"
    else:
        direction = "neutral"
    
    return {
        "swings": result,
        "direction": direction,
        "external_count": len(external_swings),
        "total_swings": len(swings)
    }


def _get_current_direction_swings(swings) -> dict:
    """Get last 4 swings for CURRENT (local) direction analysis.
    
    Current direction shows recent price action regardless of external/internal.
    Used to read what price is doing NOW in the short term.
    """
    if not swings:
        return {"swings": [], "direction": "neutral", "total_swings": 0}
    
    # Sort by index (chronological order)
    sorted_swings = sorted(swings, key=lambda s: s.index)
    
    # Take the last 4 swings (detector already ensures alternation)
    last_4 = sorted_swings[-4:] if len(sorted_swings) >= 4 else sorted_swings
    
    # Label each swing with HH/HL/LH/LL
    result = []
    prev_high = None
    prev_low = None
    
    # Get swings before our selection window for comparison
    all_highs = [s for s in sorted_swings if s.kind == "high"]
    all_lows = [s for s in sorted_swings if s.kind == "low"]
    
    if last_4:
        first_idx = last_4[0].index
        for h in reversed(all_highs):
            if h.index < first_idx:
                prev_high = h.price
                break
        for l in reversed(all_lows):
            if l.index < first_idx:
                prev_low = l.price
                break
    
    for swing in last_4:
        label = ""
        if swing.kind == "high":
            if prev_high is None:
                label = "H"
            elif swing.price > prev_high:
                label = "HH"
            else:
                label = "LH"
            prev_high = swing.price
        elif swing.kind == "low":
            if prev_low is None:
                label = "L"
            elif swing.price > prev_low:
                label = "HL"
            else:
                label = "LL"
            prev_low = swing.price
        
        result.append({
            "index": swing.index,
            "timestamp": swing.timestamp,
            "kind": swing.kind,
            "price": swing.price,
            "degree": getattr(swing, 'degree', 'internal'),
            "label": label
        })
    
    # Determine current direction from labels
    labels = [s["label"] for s in result]
    if "HH" in labels and "HL" in labels:
        direction = "bullish"
    elif "LH" in labels and "LL" in labels:
        direction = "bearish"
    elif "HH" in labels or "HL" in labels:
        direction = "bullish"
    elif "LH" in labels or "LL" in labels:
        direction = "bearish"
    else:
        direction = "neutral"
    
    return {
        "swings": result,
        "direction": direction,
        "total_swings": len(swings)
    }

@router.get("/api/core/analyze")
async def analyze_core(
    symbol: str = Query("BTCUSDT", description="Trading symbol"),
    timeframe: str = Query("1h", description="Chart timeframe"),
    periods: int = Query(300, description="Number of candles"),
):
    """
    [DEBUG ONLY] Raw core pipeline output.
    
    WARNING: This endpoint is for development/debugging only.
    Use /api/core/analysis for production analysis.
    
    Returns raw swings, breaks, legs, etc. in neutral terminology.
    """
    try:
        candles = await fetch_and_convert(symbol, timeframe, periods)
        
        if not candles:
            raise HTTPException(status_code=404, detail=f"No data found for {symbol}")
        
        # Fetch HTF swings for external classification
        htf_swings = await fetch_htf_swings(symbol, timeframe, periods)
        
        snapshot = run_pipeline(candles, symbol, timeframe, htf_swings)
        
        # Add HTF info to meta
        htf = get_htf_for_timeframe(timeframe)
        external_count = sum(1 for s in snapshot.swings if s.degree == "external")
        
        return {
            "success": True,
            "data": snapshot_to_dict(snapshot),
            "meta": {
                "candle_count": len(candles),
                "current_price": candles[-1].close if candles else 0,
                "htf_timeframe": htf,
                "htf_swings_count": len(htf_swings) if htf_swings else 0,
                "external_swings_count": external_count,
            }
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error analyzing market structure: {str(e)}"
        )


@router.get("/api/core/analysis")
async def core_analysis(
    symbol: str = Query("BTCUSDT", description="Trading symbol"),
    timeframe: str = Query("1h", description="Chart timeframe"),
    viewport_candles: int = Query(None, description="Visible candles on chart (analysis uses 2x this)"),
    periods: int = Query(None, description="Override: exact candle count (ignores viewport_candles)"),
):
    """
    [MAIN ENDPOINT] Core 8-Section Market Analysis.
    
    Returns human-readable analysis organized into 8 sections:
    - Section 1: Market Context (external range, HTF direction)
    - Section 2: Structure (local structure, protected levels)
    - Section 3: Liquidity (buy/sell side pools)
    - etc.
    
    Periods Calculation:
    - If viewport_candles is provided: uses viewport_candles × 2
    - If periods is provided: uses exact value (for debugging)
    - If neither: defaults to 300
    
    This ensures analysis is based on what the user sees plus extra context.
    """
    try:
        # Calculate actual periods to use
        if periods is not None:
            # Explicit override - use exact value
            actual_periods = periods
        elif viewport_candles is not None:
            # Viewport-based: use 2x what user sees
            actual_periods = viewport_candles * 2
        else:
            # Default fallback
            actual_periods = 300
        
        candles = await fetch_and_convert(symbol, timeframe, actual_periods)
        
        if not candles:
            raise HTTPException(status_code=404, detail=f"No data found for {symbol}")
        
        # Fetch HTF swings for external classification
        htf_swings = await fetch_htf_swings(symbol, timeframe, actual_periods)
        
        # Run core pipeline with HTF swings
        snapshot = run_pipeline(candles, symbol, timeframe, htf_swings)
        
        # Run core 8-section analysis
        analysis = analyze_market(snapshot)
        
        # Run comprehensive liquidity analysis (lazy import to avoid circular deps)
        from backend.chart.engines.core.detectors.liquidity_detector import analyze_liquidity
        liquidity = analyze_liquidity(
            swings=snapshot.swings,
            candles=candles,
            structure_breaks=snapshot.structure_breaks,
            protected_levels=snapshot.protected_levels,
            timeframe=timeframe
        )
        
        # Build response
        return {
            "success": True,
            "symbol": symbol,
            "timeframe": timeframe,
            "current_price": snapshot.current_price,
            
            # 8-Section Analysis (using flat MarketAnalysis attributes)
            "section_1_context": {
                "htf_direction": analysis.htf_direction or "neutral",
                "htf_direction_detail": analysis.htf_direction_detail or "",
                "external_range": analysis.external_range or f"{analysis.external_low:,.2f} to {analysis.external_high:,.2f}",
                "htf_leg": analysis.htf_leg or "developing",
            },
            "section_2_structure": {
                "local_structure": analysis.local_structure or "unknown",
                "protected_count": analysis.protected_count,
                "protected_levels": analysis.protected_levels or "None",
                "invalidated_count": analysis.invalidated_count,
                "recent_event": analysis.recent_event or "No recent events",
            },
            "section_3_liquidity": {
                # Filter to show pools that are actually above/below current price
                "buy_side_liquidity": f"Above: {', '.join([f'{p.price:,.2f}' for p in sorted([p for p in liquidity.buy_side_pools if p.price > snapshot.current_price and not p.swept], key=lambda x: x.price)[:3]])}",
                "sell_side_liquidity": f"Below: {', '.join([f'{p.price:,.2f}' for p in sorted([p for p in liquidity.sell_side_pools if p.price < snapshot.current_price and not p.swept], key=lambda x: -x.price)[:3]])}",
                "liquidity_remaining": f"{liquidity.total_intact} untouched pools ({len([p for p in liquidity.buy_side_pools if p.price > snapshot.current_price and not p.swept])} above, {len([p for p in liquidity.sell_side_pools if p.price < snapshot.current_price and not p.swept])} below)",
                "next_target": f"{liquidity.next_target.price:,.2f} ({liquidity.next_target.side})" if liquidity.next_target else "None",
                "trend_liquidity": liquidity.trend_liquidity_side or "No trend liquidity detected",
            },
            "section_4_levels": {
                "valid_zones": analysis.valid_zones or f"{len(snapshot.protected_levels)} protected levels, {len(snapshot.fair_value_gaps)} active FVGs",
                "invalid_zones": analysis.invalid_zones or "None",
                "nearest_reaction": analysis.nearest_reaction or "N/A",
            },
            "section_5_momentum": {
                "impulse_strength": analysis.impulse_strength or "N/A",
                "correction_character": analysis.correction_character or "N/A",
                "volatility_trend": analysis.volatility_trend or "Normal",
                "momentum_aligned": analysis.momentum_aligned or "Unknown",
            },
            "section_6_direction": {
                "bias": analysis.directional_bias or "neutral",
                "reasoning": analysis.bias_reasoning or "",
                "path": analysis.path_of_least_resistance or "",
                "confidence": analysis.confidence_level or "low",
            },
            "section_7_invalidation": {
                "swing": analysis.invalidation_swing or "N/A",
                "signal": analysis.structural_shift_signal or "",
            },
            "section_8_projection": {
                "if_reaches": analysis.if_price_reaches or "",
                "next_area": analysis.next_area_of_interest or "",
                "bullish_case": analysis.bullish_scenario or "",
                "bearish_case": analysis.bearish_scenario or "",
            },
            
            # Core Data Summary
            "core_data": {
                "swing_count": len(snapshot.swings),
                "external_swings": len([s for s in snapshot.swings if s.degree == "external"]),
                "internal_swings": len([s for s in snapshot.swings if s.degree == "internal"]),
                "structure_breaks": len(snapshot.structure_breaks),
                "character_changes": len(snapshot.character_changes),
                "legs": len(snapshot.legs),
                "protected_levels": len(snapshot.protected_levels),
                "liquidity_pools": {
                    "total": len(liquidity.buy_side_pools) + len(liquidity.sell_side_pools),
                    "buy_side": len(liquidity.buy_side_pools),
                    "sell_side": len(liquidity.sell_side_pools),
                    "intact": liquidity.total_intact,
                    "swept": liquidity.total_swept,
                },
                "fair_value_gaps": len(snapshot.fair_value_gaps),
            },
            
            # Direction Analysis - separated into HTF (structural) and Current (recent)
            # HTF uses EXTERNAL swings only (structural boundaries)
            "htf_direction_swings": _get_htf_direction_swings(snapshot.swings),
            # Current uses last 4 swings (what price is doing now)
            "current_direction_swings": _get_current_direction_swings(snapshot.swings),
            
            # Full liquidity pools for debugging (filtered by price position)
            "liquidity_pools_detail": {
                "current_price": snapshot.current_price,
                # Buy-side: pools ABOVE current price, sorted by proximity (nearest first)
                "buy_side": [{"price": p.price, "type": p.pool_type, "strength": p.strength, "swept": p.swept} 
                            for p in sorted([p for p in liquidity.buy_side_pools if p.price > snapshot.current_price], 
                                           key=lambda x: x.price)[:5]],
                # Sell-side: pools BELOW current price, sorted by proximity (nearest first)
                "sell_side": [{"price": p.price, "type": p.pool_type, "strength": p.strength, "swept": p.swept} 
                             for p in sorted([p for p in liquidity.sell_side_pools if p.price < snapshot.current_price], 
                                            key=lambda x: -x.price)[:5]],
            },
            
            # S/R Zones (clustered swing points as zones)
            "sr_zones": {
                "support_zones": [
                    {"high": z.high, "low": z.low, "midpoint": z.midpoint, "strength": z.strength, 
                     "touches": z.touch_count, "intact": z.is_intact}
                    for z in (snapshot.sr_analysis.support_zones if snapshot.sr_analysis else [])[:5]
                ],
                "resistance_zones": [
                    {"high": z.high, "low": z.low, "midpoint": z.midpoint, "strength": z.strength,
                     "touches": z.touch_count, "intact": z.is_intact}
                    for z in (snapshot.sr_analysis.resistance_zones if snapshot.sr_analysis else [])[:5]
                ],
                "nearest_support": (snapshot.sr_analysis.nearest_support.midpoint 
                                   if snapshot.sr_analysis and snapshot.sr_analysis.nearest_support else None),
                "nearest_resistance": (snapshot.sr_analysis.nearest_resistance.midpoint 
                                      if snapshot.sr_analysis and snapshot.sr_analysis.nearest_resistance else None),
                "support_count": snapshot.sr_analysis.support_count if snapshot.sr_analysis else 0,
                "resistance_count": snapshot.sr_analysis.resistance_count if snapshot.sr_analysis else 0,
            },
            
            "meta": {
                "candle_count": len(candles),
                "source": "core_engine",
            }
        }
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"Error in core analysis: {str(e)}"
        )


@router.get("/api/core/summary")
async def core_summary(
    symbol: str = Query("BTCUSDT", description="Trading symbol"),
    timeframe: str = Query("1h", description="Chart timeframe"),
    periods: int = Query(300, description="Number of candles"),
):
    """
    Compact Core Summary for UI Panel.
    
    Returns essential data in a simple format for the analysis panel.
    Includes S/R zones, swing structure, and PA-specific data.
    """
    try:
        candles = await fetch_and_convert(symbol, timeframe, periods)
        
        if not candles:
            raise HTTPException(status_code=404, detail=f"No data found for {symbol}")
        
        # Fetch HTF swings for external classification
        htf_swings = await fetch_htf_swings(symbol, timeframe, periods)
        
        # Run core pipeline with HTF swings
        snapshot = run_pipeline(candles, symbol, timeframe, htf_swings)
        
        # Run analysis
        analysis = analyze_market(snapshot)
        
        # Get liquidity data (lazy import)
        from backend.chart.engines.core.detectors.liquidity_detector import analyze_liquidity
        liquidity = analyze_liquidity(
            swings=snapshot.swings,
            candles=candles,
            structure_breaks=snapshot.structure_breaks,
            protected_levels=snapshot.protected_levels,
            timeframe=timeframe
        )
        
        # Find protected levels (filter by current price position)
        protected_high = None
        protected_low = None
        for level in snapshot.protected_levels:
            if not level.broken:
                if level.kind == "high" and level.price > snapshot.current_price:
                    if protected_high is None or level.price < protected_high:
                        protected_high = level.price  # Nearest above
                elif level.kind == "low" and level.price < snapshot.current_price:
                    if protected_low is None or level.price > protected_low:
                        protected_low = level.price  # Nearest below
        
        # Build swing structure (HH/HL/LH/LL)
        recent_swings = sorted(snapshot.swings, key=lambda s: s.index)[-6:]
        swing_structure = []
        for s in recent_swings:
            swing_type = "H" if s.kind == "high" else "L"
            swing_structure.append({
                "type": swing_type,
                "price": s.price,
                "degree": s.degree
            })
        
        # S/R Zones
        sr_data = None
        if snapshot.sr_analysis:
            sr_data = {
                "support": [
                    {"high": z.high, "low": z.low, "midpoint": z.midpoint, "strength": z.strength, "touches": z.touch_count, "timestamp": z.timestamp, "break_count": z.break_count}
                    for z in snapshot.sr_analysis.support_zones[:5] if not z.invalidated
                ],
                "resistance": [
                    {"high": z.high, "low": z.low, "midpoint": z.midpoint, "strength": z.strength, "touches": z.touch_count, "timestamp": z.timestamp, "break_count": z.break_count}
                    for z in snapshot.sr_analysis.resistance_zones[:5] if not z.invalidated
                ],
                "nearest_support": snapshot.sr_analysis.nearest_support.midpoint if snapshot.sr_analysis.nearest_support else None,
                "nearest_resistance": snapshot.sr_analysis.nearest_resistance.midpoint if snapshot.sr_analysis.nearest_resistance else None
            }
        
        # Range position
        range_pos = None
        if snapshot.range_position:
            # position_ratio is 0-1, convert to percentage
            pct = snapshot.range_position.position_ratio * 100
            range_pos = {
                "zone": snapshot.range_position.zone,
                "percentage": pct,
                "description": f"{snapshot.range_position.zone} zone ({pct:.1f}%)"
            }
        
        # FVGs (unfilled only)
        fvgs = [
            {
                "direction": f.direction,
                "high": f.high,
                "low": f.low,
                "midpoint": f.midpoint,
                "strength": f.strength,
                "filled": f.filled
            }
            for f in snapshot.fair_value_gaps if not f.filled
        ][:5]
        
        # Build compact response
        return {
            "success": True,
            "current_price": snapshot.current_price,
            "structure": {
                "direction": analysis.htf_direction or "neutral",
                "state": "ranging" if "rang" in (analysis.htf_direction_detail or "").lower() else "trending",
                "bias": snapshot.bias
            },
            "levels": {
                "high": protected_high or (snapshot.external_high.price if snapshot.external_high else 0),
                "low": protected_low or (snapshot.external_low.price if snapshot.external_low else 0)
            },
            "liquidity": {
                "above": [p.price for p in sorted([p for p in liquidity.buy_side_pools if p.price > snapshot.current_price], key=lambda x: x.price)[:5]],
                "below": [p.price for p in sorted([p for p in liquidity.sell_side_pools if p.price < snapshot.current_price], key=lambda x: -x.price)[:5]]
            },
            "invalidation": {
                "price": analysis.invalidation_price or protected_low or 0,
                "signal": analysis.structural_shift_signal or "Break of structure"
            },
            # Structure events (BOS/CHoCH)
            "structure_events": {
                "bos_count": len(snapshot.structure_breaks),
                "choch_count": len(snapshot.character_changes),
                "total_swings": len(snapshot.swings),
                "moves": len(snapshot.moves) if hasattr(snapshot, 'moves') and snapshot.moves else 0
            },
            # PA-specific data
            "swing_structure": swing_structure,
            "sr_zones": sr_data,
            "range_position": range_pos,
            "fvgs": fvgs,
            "events": [
                {
                    "type": analysis.recent_event_type or "none",
                    "description": analysis.recent_event or "No recent events"
                }
            ]
        }
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"Error in core summary: {str(e)}"
        )


@router.get("/api/core/render")
async def core_render(
    symbol: str = Query("BTCUSDT", description="Trading symbol"),
    timeframe: str = Query("1h", description="Chart timeframe"),
    periods: int = Query(300, description="Number of candles"),
    zone_index: int = Query(0, description="Zone index to display (0 = most recent, -1 = live zone)"),
    show_all_zones: bool = Query(False, description="Show all zones instead of filtering"),
):
    """
    Zone-Filtered Rendering Data.
    
    Returns drawing data filtered to only show elements within the active zone.
    This is the primary endpoint for the chart renderer.
    
    The RenderOrchestrator filters all drawings (swings, FVGs, structure events,
    liquidity, etc.) to only show within the selected zone's boundaries.
    
    Args:
        zone_index: Which zone to show (0 = most recent, 1 = previous, etc.)
        show_all_zones: If True, show all zones without filtering
    """
    try:
        candles = await fetch_and_convert(symbol, timeframe, periods)
        
        if not candles:
            raise HTTPException(status_code=404, detail=f"No data found for {symbol}")
        
        # Fetch HTF swings for external classification
        htf_swings = await fetch_htf_swings(symbol, timeframe, periods)
        
        # Run core pipeline
        snapshot = run_pipeline(candles, symbol, timeframe, htf_swings)
        
        # Create render orchestrator and set zones
        orchestrator = RenderOrchestrator()
        
        # Debug: Check drawing zones from snapshot
        print(f"[RenderAPI] snapshot.drawing_zones count: {len(snapshot.drawing_zones) if snapshot.drawing_zones else 0}")
        if snapshot.drawing_zones:
            print(f"[RenderAPI] First zone: {snapshot.drawing_zones[0]}")
        
        # Use the zones from the snapshot
        if snapshot.drawing_zones:
            from backend.chart.rendering import DrawingZone, ZoneDirection
            zones = []
            for z in snapshot.drawing_zones:
                if hasattr(z, 'to_dict'):
                    # Already a DrawingZone object
                    zones.append(z)
                else:
                    # Convert from dict
                    zones.append(DrawingZone(
                        id=z.get('id', ''),
                        direction=ZoneDirection(z.get('direction', 'bullish')),
                        start_timestamp=z.get('start_timestamp', 0),
                        start_price=z.get('start_price', 0),
                        start_index=z.get('start_index', 0),
                        start_swing_id=z.get('start_swing_id', ''),
                        start_kind=z.get('start_kind', ''),
                        end_timestamp=z.get('end_timestamp', 0),
                        end_price=z.get('end_price', 0),
                        end_index=z.get('end_index', 0),
                        end_swing_id=z.get('end_swing_id', ''),
                        end_kind=z.get('end_kind', ''),
                        zone_high=z.get('zone_high', 0),
                        zone_low=z.get('zone_low', 0),
                        zone_high_index=z.get('zone_high_index', 0),
                        zone_low_index=z.get('zone_low_index', 0),
                        candle_count=z.get('candle_count', 0),
                        swing_count=z.get('swing_count', 0),
                    ))
            orchestrator.set_zones(zones)
        
        # Handle live zone (zone_index = -1)
        # Live zone = from end of prev_zone to current candle
        is_live_zone = zone_index == -1
        
        if is_live_zone and orchestrator.zones:
            # Create synthetic live zone from end of prev_zone to last candle
            prev_zone = orchestrator.zones[0]  # Most recent completed zone
            last_candle_index = len(candles) - 1
            last_candle = candles[-1] if candles else None
            
            # Create a synthetic DrawingZone for the live zone
            live_zone = DrawingZone(
                id="live_zone",
                direction=ZoneDirection.BULLISH if prev_zone.end_kind == "low" else ZoneDirection.BEARISH,
                start_timestamp=prev_zone.end_timestamp,
                start_price=prev_zone.end_price,
                start_index=prev_zone.end_index,
                start_swing_id=prev_zone.end_swing_id,
                start_kind=prev_zone.end_kind,
                end_timestamp=last_candle.timestamp if last_candle else 0,
                end_price=last_candle.close if last_candle else 0,
                end_index=last_candle_index,
                end_swing_id="current",
                end_kind="current",
                zone_high=max(c.high for c in candles[prev_zone.end_index:]) if prev_zone.end_index < len(candles) else 0,
                zone_low=min(c.low for c in candles[prev_zone.end_index:]) if prev_zone.end_index < len(candles) else 0,
                candle_count=last_candle_index - prev_zone.end_index + 1,
                swing_count=0,
            )
            
            # Set the live zone as active (temporarily add it)
            orchestrator.set_live_zone(live_zone)
            print(f"[RenderAPI] Live zone: index {prev_zone.end_index} → {last_candle_index} ({live_zone.candle_count} candles)")
        elif is_live_zone:
            # No completed zones, show all data
            orchestrator.show_all_zones = True
        else:
            # Set active zone and filtering mode
            orchestrator.set_active_zone(zone_index)
            orchestrator.show_all_zones = show_all_zones
        
        # Get filtered data
        filtered_data = orchestrator.filter_snapshot(snapshot)
        
        # Add S/R zones (not filtered by zone)
        if snapshot.sr_analysis:
            filtered_data["sr_zones"] = {
                "support": [
                    {"high": z.high, "low": z.low, "midpoint": z.midpoint, "strength": z.strength, "touches": z.touch_count, "timestamp": z.timestamp, "break_count": z.break_count}
                    for z in snapshot.sr_analysis.support_zones[:5] if not z.invalidated
                ],
                "resistance": [
                    {"high": z.high, "low": z.low, "midpoint": z.midpoint, "strength": z.strength, "touches": z.touch_count, "timestamp": z.timestamp, "break_count": z.break_count}
                    for z in snapshot.sr_analysis.resistance_zones[:5] if not z.invalidated
                ],
                "nearest_support": snapshot.sr_analysis.nearest_support.midpoint if snapshot.sr_analysis.nearest_support else None,
                "nearest_resistance": snapshot.sr_analysis.nearest_resistance.midpoint if snapshot.sr_analysis.nearest_resistance else None
            }
        
        # Add zone navigation info with proper naming
        zone_info = orchestrator.get_zone_info(candles)
        actual_zone_index = zone_index if not is_live_zone else -1
        filtered_data["zone_nav"] = {
            "current_index": actual_zone_index,
            "current_name": "live" if is_live_zone else orchestrator.get_zone_name(zone_index),
            "total_zones": len(orchestrator.zones),
            "has_older": True,  # Can always go to prev from live
            "has_newer": not is_live_zone and zone_index > 0,
            "is_live": is_live_zone,
        }
        filtered_data["zone_info"] = zone_info
        print(f"[RenderAPI] zone_nav: {filtered_data['zone_nav']}")
        
        # Add zone summary for UI
        filtered_data["zone_summary"] = orchestrator.get_zone_summary()
        
        return {
            "success": True,
            "data": filtered_data,
            "meta": {
                "candle_count": len(candles),
                "zone_index": zone_index,
                "show_all_zones": show_all_zones,
            }
        }
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"Error in core render: {str(e)}"
        )


@router.get("/api/core/zone-visibility")
async def get_zone_visibility(
    symbol: str = Query("BTCUSDT", description="Trading pair"),
    timeframe: str = Query("1h", description="Timeframe"),
    periods: int = Query(200, description="Number of candles"),
) -> Dict[str, Any]:
    """Get dynamic zone visibility based on current price position.
    
    Returns which zones should be visible and what drawing types to show:
    - Active zone: All drawings
    - Previous zone: All drawings if price within range
    - Scanned zones: Extending drawings only (FVG, protected levels, etc.)
    """
    try:
        from backend.chart.rendering import (
            calculate_visible_zones,
            get_zone_visibility_summary,
        )
        
        # Fetch candles
        candles = await fetch_and_convert(symbol, timeframe, periods)
        if not candles:
            raise HTTPException(status_code=404, detail="No data available")
        
        # Fetch HTF swings for external classification (required for drawing zones)
        htf_swings = await fetch_htf_swings(symbol, timeframe, periods)
        
        # Run pipeline to get drawing zones (with HTF swings for external classification)
        snapshot = run_pipeline(candles, symbol, timeframe, htf_swings)
        
        # Get current price
        current_price = candles[-1].close if candles else 0
        
        # Calculate visible zones
        zones = snapshot.drawing_zones if snapshot.drawing_zones else []
        visibility_summary = get_zone_visibility_summary(zones, current_price)
        
        return {
            "success": True,
            "symbol": symbol,
            "timeframe": timeframe,
            "current_price": current_price,
            "visibility": visibility_summary,
        }
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"Error calculating zone visibility: {str(e)}"
        )


@router.get("/api/core/mtf-confluence")
async def mtf_confluence(
    symbol: str = Query("BTCUSDT", description="Trading symbol"),
    base_timeframe: str = Query("1h", description="Current chart timeframe"),
    periods: int = Query(100, description="Number of candles per timeframe"),
):
    """
    Multi-Timeframe Confluence Analysis.
    
    Returns direction/bias from multiple timeframes to show alignment.
    This helps traders see if higher and lower timeframes agree.
    
    Default timeframes analyzed: 5m, 15m, 1h, 4h, 1d
    
    Note: This is informational data - not a trading signal.
    """
    try:
        # Define timeframes to analyze based on asset class
        is_crypto = symbol.endswith("USDT") or symbol.endswith("USD")
        is_forex = symbol in ["EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "USDCAD", "USDCHF", "NZDUSD"]
        
        if is_crypto:
            timeframes = ["5m", "15m", "1h", "4h", "1d"]
        elif is_forex:
            timeframes = ["15m", "1h", "4h", "1d", "1w"]
        else:
            timeframes = ["5m", "15m", "1h", "4h", "1d"]
        
        results = []
        
        for tf in timeframes:
            try:
                candles = await fetch_and_convert(symbol, tf, periods)
                
                if not candles or len(candles) < 10:
                    results.append({
                        "timeframe": tf,
                        "direction": "unknown",
                        "state": "insufficient_data",
                        "is_current": tf == base_timeframe
                    })
                    continue
                
                # Fetch HTF swings for this timeframe
                htf_swings = await fetch_htf_swings(symbol, tf, periods)
                
                # Run analysis
                snapshot = run_pipeline(candles, tf, tf, htf_swings)
                analysis = analyze_market(snapshot)
                
                # Get direction
                direction = analysis.htf_direction or "neutral"
                
                # Normalize direction
                if direction.lower() in ["bullish", "uptrend", "up"]:
                    normalized = "bullish"
                elif direction.lower() in ["bearish", "downtrend", "down"]:
                    normalized = "bearish"
                else:
                    normalized = "neutral"
                
                # Get state (trending/ranging)
                state = "trending"
                if analysis.htf_direction_detail:
                    if "rang" in analysis.htf_direction_detail.lower():
                        state = "ranging"
                    elif "consolidat" in analysis.htf_direction_detail.lower():
                        state = "consolidating"
                
                results.append({
                    "timeframe": tf,
                    "direction": normalized,
                    "state": state,
                    "is_current": tf == base_timeframe,
                    "bias": snapshot.bias
                })
                
            except Exception as tf_error:
                # Individual timeframe error - continue with others
                print(f"[MTF] Error fetching {tf}: {str(tf_error)}")
                results.append({
                    "timeframe": tf,
                    "direction": "error",
                    "state": "error",
                    "is_current": tf == base_timeframe
                })
        
        # Calculate confluence
        bullish_count = sum(1 for r in results if r["direction"] == "bullish")
        bearish_count = sum(1 for r in results if r["direction"] == "bearish")
        neutral_count = sum(1 for r in results if r["direction"] == "neutral")
        total = len([r for r in results if r["direction"] not in ["unknown", "error"]])
        
        # Determine overall confluence
        if total == 0:
            confluence = "unknown"
            confluence_strength = 0
        elif bullish_count > bearish_count and bullish_count >= total * 0.6:
            confluence = "bullish"
            confluence_strength = bullish_count / total
        elif bearish_count > bullish_count and bearish_count >= total * 0.6:
            confluence = "bearish"
            confluence_strength = bearish_count / total
        else:
            confluence = "mixed"
            confluence_strength = max(bullish_count, bearish_count) / total if total > 0 else 0
        
        return {
            "success": True,
            "symbol": symbol,
            "base_timeframe": base_timeframe,
            "timeframes": results,
            "confluence": {
                "direction": confluence,
                "strength": round(confluence_strength * 100),
                "bullish_count": bullish_count,
                "bearish_count": bearish_count,
                "neutral_count": neutral_count,
                "total_analyzed": total
            },
            "note": "Higher TF alignment generally indicates stronger bias - not a signal"
        }
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"Error in MTF confluence analysis: {str(e)}"
        )
