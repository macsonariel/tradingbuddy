"""SMC API - FastAPI endpoints for SMC analysis."""
from fastapi import APIRouter, Query, HTTPException
from typing import Optional, Literal
import sys
import os

# Add project root to path
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
project_root = os.path.dirname(backend_dir)
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from backend.chart.engines.price_action_engine.engine.data.loaders.binance_adapter import fetch_and_convert
from backend.chart.engines.smc_engine.engine.orchestration import SMCAnalyzer
from backend.chart.engines.smc_engine.engine.visualization import build_smc_annotations
from backend.chart.engines.smc_engine.engine.filtering import ZoneFilter, ZoneFilterConfig, FILTER_PRESETS


router = APIRouter(tags=["SMC Analysis"])


@router.get("/api/smc")
async def get_smc_analysis(
    symbol: str = Query("BTCUSDT", description="Trading symbol"),
    timeframe: str = Query("1h", description="Chart timeframe"),
    periods: int = Query(200, description="Number of candles to analyze"),
):
    """Get complete SMC analysis for a symbol/timeframe.
    
    Returns Order Blocks, Breaker Blocks, Inducement, Kill Zones, and OTE Zones.
    """
    try:
        # Fetch candle data using the price action adapter
        candles = await fetch_and_convert(symbol, timeframe, periods)
        
        if not candles:
            raise HTTPException(status_code=404, detail=f"No candle data for {symbol}")
        
        # Run SMC analysis
        analyzer = SMCAnalyzer(symbol)
        snapshot = analyzer.analyze(candles, timeframe)
        
        return {
            "success": True,
            "data": {
                "symbol": snapshot.symbol,
                "timeframe": snapshot.timeframe,
                "timestamp": snapshot.timestamp,
                "current_price": snapshot.current_price,
                "order_blocks": len(snapshot.order_blocks),
                "fresh_order_blocks": len(snapshot.fresh_order_blocks),
                "breaker_blocks": len(snapshot.breaker_blocks),
                "inducements": len(snapshot.inducements),
                "active_inducements": len(snapshot.active_inducements),
                "kill_zones": len(snapshot.kill_zones),
                "active_kill_zone": snapshot.active_kill_zone.name if snapshot.active_kill_zone else None,
                "ote_zones": len(snapshot.ote_zones),
                "active_ote": snapshot.active_ote is not None
            },
            "meta": {
                "symbol": symbol,
                "timeframe": timeframe,
                "periods": periods
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/api/smc/analyze")
async def analyze_smc(
    symbol: str = Query("BTCUSDT", description="Trading symbol"),
    timeframe: str = Query("1h", description="Chart timeframe"),
    periods: int = Query(200, description="Number of candles to analyze"),
):
    """Get full SMC analysis with all data (for console/debugging).
    
    Returns complete Order Blocks, Breaker Blocks, Inducement, Kill Zones, and OTE Zones.
    """
    try:
        # Fetch candle data using the price action adapter
        candles = await fetch_and_convert(symbol, timeframe, periods)
        
        if not candles:
            raise HTTPException(status_code=404, detail=f"No candle data for {symbol}")
        
        # Run SMC analysis
        analyzer = SMCAnalyzer(symbol)
        snapshot = analyzer.analyze(candles, timeframe)
        
        # Convert order blocks to dicts
        order_blocks = []
        for ob in snapshot.order_blocks:
            order_blocks.append({
                "id": ob.id,
                "high": ob.high,
                "low": ob.low,
                "direction": ob.direction,
                "status": ob.status,
                "strength": ob.strength,
                "mitigated": ob.status == "mitigated",
                "is_fresh": ob.is_fresh,
                "mitigated_percent": ob.mitigated_percent,
                "index": ob.index,
                "timestamp": ob.timestamp,
            })
        
        # Convert breaker blocks
        breaker_blocks = []
        for bb in snapshot.breaker_blocks:
            breaker_blocks.append({
                "high": bb.high,
                "low": bb.low,
                "direction": bb.direction,
                "index": getattr(bb, 'index', 0),
            })
        
        # Convert inducements
        inducements = []
        for ind in snapshot.inducements:
            inducements.append({
                "id": ind.id,
                "price": ind.price,
                "direction": ind.direction,
                "swept": ind.swept,
                "strength": ind.strength,
                "index": ind.index,
            })
        
        # Convert OTE zones
        ote_zones = []
        for ote in snapshot.ote_zones:
            ote_zones.append({
                "id": ote.id,
                "high": ote.high,
                "low": ote.low,
                "direction": ote.direction,
                "active": ote.active,
                "midpoint": ote.midpoint,
                "swing_high_price": ote.swing_high_price,
                "swing_low_price": ote.swing_low_price,
            })
        
        # Convert kill zones
        kill_zones = []
        for kz in snapshot.kill_zones:
            kill_zones.append({
                "id": kz.id,
                "name": kz.name,
                "display_name": kz.display_name,
                "active": kz.active,
                "start_hour_utc": kz.start_hour_utc,
                "end_hour_utc": kz.end_hour_utc,
            })
        
        return {
            "success": True,
            "data": {
                "symbol": snapshot.symbol,
                "timeframe": snapshot.timeframe,
                "timestamp": snapshot.timestamp,
                "current_price": snapshot.current_price,
                "order_blocks": order_blocks,
                "fresh_order_blocks": [ob for ob in order_blocks if not ob.get('mitigated')],
                "breaker_blocks": breaker_blocks,
                "inducements": inducements,
                "active_inducements": [ind for ind in inducements if not ind.get('swept')],
                "kill_zones": kill_zones,
                "active_kill_zone": {
                    "name": snapshot.active_kill_zone.name
                } if snapshot.active_kill_zone else None,
                "ote_zones": ote_zones,
                "active_ote": ote_zones[-1] if ote_zones and not ote_zones[-1].get('invalidated') else None,
            },
            "meta": {
                "symbol": symbol,
                "timeframe": timeframe,
                "periods": periods,
                "current_price": candles[-1].close if candles else 0,
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/api/smc/annotations")
async def get_smc_annotations(
    symbol: str = Query("BTCUSDT", description="Trading symbol"),
    timeframe: str = Query("1h", description="Chart timeframe"),
    periods: int = Query(200, description="Number of candles to analyze"),
    filter_preset: str = Query("balanced", description="Filter preset: minimal, balanced, detailed, all"),
    min_confidence: Optional[float] = Query(None, description="Override min confidence (0-100)"),
    max_zones: Optional[int] = Query(None, description="Override max zones per type"),
):
    """Get D3-ready SMC annotations for chart rendering.
    
    Returns filtered SMC elements plus full counts for frontend tracking.
    Filter presets:
    - minimal: High confidence, fresh only, close to price, max 3 per type
    - balanced: Medium confidence, 10% distance, max 5 per type
    - detailed: Low threshold, max 10 per type
    - all: No filtering
    """
    try:
        # Fetch candle data
        candles = await fetch_and_convert(symbol, timeframe, periods)
        
        if not candles:
            raise HTTPException(status_code=404, detail=f"No candle data for {symbol}")
        
        current_price = candles[-1].close
        current_index = len(candles) - 1
        
        # Run SMC analysis
        analyzer = SMCAnalyzer(symbol)
        snapshot = analyzer.analyze(candles, timeframe)
        
        # Build full annotations (before filtering)
        all_annotations = build_smc_annotations(snapshot)
        
        # Get filter config
        if filter_preset in FILTER_PRESETS:
            filter_config = FILTER_PRESETS[filter_preset]
        else:
            filter_config = FILTER_PRESETS['balanced']
        
        # Apply overrides
        if min_confidence is not None:
            filter_config = ZoneFilterConfig(
                min_confidence=min_confidence,
                only_fresh=filter_config.only_fresh,
                max_distance_pct=filter_config.max_distance_pct,
                max_zones_per_type=filter_config.max_zones_per_type if max_zones is None else max_zones,
                max_age_candles=filter_config.max_age_candles
            )
        elif max_zones is not None:
            filter_config = ZoneFilterConfig(
                min_confidence=filter_config.min_confidence,
                only_fresh=filter_config.only_fresh,
                max_distance_pct=filter_config.max_distance_pct,
                max_zones_per_type=max_zones,
                max_age_candles=filter_config.max_age_candles
            )
        
        # Apply filtering to Order Blocks
        zone_filter = ZoneFilter(filter_config)
        ob_result = zone_filter.filter_order_blocks(
            snapshot.order_blocks,
            current_price,
            current_index
        )
        
        # Build filtered annotations for Order Blocks
        filtered_ob_annotations = []
        for ob in ob_result.filtered:
            confidence_score = round(ob.strength * 100, 1)
            confidence_rating = getattr(ob, '_confidence_rating', 'medium')
            
            filtered_ob_annotations.append({
                'id': ob.id,
                'type': 'order_block',
                'timestamp': ob.timestamp,
                'index': ob.index,
                'high': ob.high,
                'low': ob.low,
                'midpoint': ob.midpoint,
                'direction': ob.direction,
                'status': ob.status,
                'strength': ob.strength,
                'confidence_score': confidence_score,
                'confidence_rating': confidence_rating,
                'mitigated_percent': ob.mitigated_percent,
                'touches': ob.touches,
                'is_fresh': ob.is_fresh,
                'label': f"{'Demand' if ob.direction == 'bullish' else 'Supply'} OB",
                'draw': {
                    'shape': 'rectangle',
                    'fill': 'rgba(34, 197, 94, 0.15)' if ob.direction == 'bullish' else 'rgba(239, 68, 68, 0.15)',
                    'stroke': '#22c55e' if ob.direction == 'bullish' else '#ef4444',
                    'strokeWidth': 2 if ob.is_fresh else 1,
                    'strokeDasharray': None if ob.is_fresh else '4,4',
                    'extend_right': ob.is_fresh,
                    'opacity': 1.0 if confidence_rating == 'high' else (0.7 if confidence_rating == 'medium' else 0.4)
                }
            })
        
        # Limit other zone types
        max_other = filter_config.max_zones_per_type or 10
        
        filtered_annotations = {
            'order_blocks': filtered_ob_annotations,
            'breaker_blocks': all_annotations['breaker_blocks'][:max_other],
            'inducements': [i for i in all_annotations['inducements'] if not i.get('swept')][:max_other],
            'kill_zones': all_annotations['kill_zones'],  # Always show all
            'ote_zones': all_annotations['ote_zones'][:5],  # Recent OTEs only
            'meta': all_annotations['meta']
        }
        
        return {
            "success": True,
            "data": filtered_annotations,
            "all_counts": {
                "order_blocks": len(all_annotations['order_blocks']),
                "breaker_blocks": len(all_annotations['breaker_blocks']),
                "inducements": len(all_annotations['inducements']),
                "kill_zones": len(all_annotations['kill_zones']),
                "ote_zones": len(all_annotations['ote_zones'])
            },
            "filtered_counts": {
                "order_blocks": len(filtered_annotations['order_blocks']),
                "breaker_blocks": len(filtered_annotations['breaker_blocks']),
                "inducements": len(filtered_annotations['inducements']),
                "kill_zones": len(filtered_annotations['kill_zones']),
                "ote_zones": len(filtered_annotations['ote_zones'])
            },
            "filter_stats": ob_result.filter_stats,
            "filter_config": {
                "preset": filter_preset,
                "min_confidence": filter_config.min_confidence,
                "max_zones_per_type": filter_config.max_zones_per_type,
                "max_distance_pct": filter_config.max_distance_pct,
                "only_fresh": filter_config.only_fresh
            },
            "meta": {
                "symbol": symbol,
                "timeframe": timeframe,
                "periods": periods,
                "current_price": current_price
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/api/smc/narrative")
async def get_smc_narrative(
    symbol: str = Query("BTCUSDT", description="Trading symbol"),
    timeframe: str = Query("1h", description="Chart timeframe"),
    periods: int = Query(200, description="Number of candles to analyze"),
):
    """
    Get human-friendly SMC narrative analysis.
    
    Returns scenario classification using ICT/SMC terminology:
    Order Blocks, OTE zones, Inducement, Kill Zones, and trading insights.
    """
    try:
        from backend.chart.engines.smc_engine.narrative import build_smc_narrative
        
        candles = await fetch_and_convert(symbol, timeframe, periods)
        if not candles:
            raise HTTPException(status_code=404, detail=f"No candle data for {symbol}")
        
        analyzer = SMCAnalyzer(symbol)
        snapshot = analyzer.analyze(candles, timeframe)
        
        # Build data dict for narrative
        data = {
            "current_price": snapshot.current_price,
            "order_blocks": [
                {
                    "low": ob.low,
                    "high": ob.high,
                    "direction": ob.direction,
                    "mitigated": ob.status == "mitigated",
                }
                for ob in snapshot.order_blocks
            ],
            "breaker_blocks": [
                {
                    "low": bb.low,
                    "high": bb.high,
                    "direction": bb.direction,
                }
                for bb in snapshot.breaker_blocks
            ],
            "ote_zones": [
                {
                    "low": ote.low,
                    "high": ote.high,
                    "direction": ote.direction,
                    "active": ote.active,
                    "midpoint": ote.midpoint,
                }
                for ote in snapshot.ote_zones
            ],
            "inducements": [
                {
                    "price": ind.price,
                    "direction": ind.direction,
                    "swept": ind.swept,
                }
                for ind in snapshot.inducements
            ],
            "kill_zones": [
                {
                    "name": kz.name,
                    "display_name": kz.display_name,
                    "active": kz.active,
                }
                for kz in snapshot.kill_zones
            ],
        }
        
        narrative = build_smc_narrative(data, symbol, timeframe)
        
        return {
            "success": True,
            "data": narrative.to_dict(),
            "meta": {
                "symbol": symbol,
                "timeframe": timeframe,
                "current_price": snapshot.current_price,
            }
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error building SMC narrative: {str(e)}"
        )
