"""Core Analysis API Endpoint.

Provides /api/core/analyze endpoint for core structure analysis.
"""
from fastapi import APIRouter, Query, HTTPException
from typing import Dict, Any
from dataclasses import asdict

from backend.chart.engines.price_action_engine.engine.data.loaders.binance_adapter import fetch_and_convert
from backend.chart.engines.core import run_pipeline, run_legacy_pipeline

router = APIRouter()


def snapshot_to_dict(snapshot) -> Dict[str, Any]:
    """Convert MarketSnapshot to JSON-serializable dict."""
    return {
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
    }


@router.get("/api/core/analyze")
async def analyze_core(
    symbol: str = Query("BTCUSDT", description="Trading symbol"),
    timeframe: str = Query("1h", description="Chart timeframe"),
    periods: int = Query(100, description="Number of candles"),
):
    """
    Analyze market structure using the core pipeline.
    
    Returns neutral terminology (not SMC/ICT specific).
    Uses legacy MarketSnapshot for backward compatibility.
    """
    try:
        candles = await fetch_and_convert(symbol, timeframe, periods)
        
        if not candles:
            raise HTTPException(status_code=404, detail=f"No data found for {symbol}")
        
        # Use new pipeline but return legacy snapshot
        result = run_pipeline(candles, symbol, timeframe)
        snapshot = result.snapshot
        
        return {
            "success": True,
            "data": snapshot_to_dict(snapshot),
            "meta": {
                "candle_count": len(candles),
                "current_price": candles[-1].close if candles else 0,
            }
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error analyzing market structure: {str(e)}"
        )


@router.get("/api/core/analyze-v2")
async def analyze_core_v2(
    symbol: str = Query("BTCUSDT", description="Trading symbol"),
    timeframe: str = Query("1h", description="Chart timeframe"),
    periods: int = Query(100, description="Number of candles"),
):
    """
    Analyze market structure using the 8-layer pipeline.
    
    Returns:
    - Structure skeleton (external structure frame)
    - Structural sections (impulse/correction/transition)
    - Market state machine (current state + bias)
    - Importance-scored elements (filtered by relevance)
    """
    try:
        candles = await fetch_and_convert(symbol, timeframe, periods)
        
        if not candles:
            raise HTTPException(status_code=404, detail=f"No data found for {symbol}")
        
        # Run full 8-layer pipeline
        result = run_pipeline(candles, symbol, timeframe)
        
        # Build response with importance data
        return {
            "success": True,
            "data": {
                # Metadata
                "symbol": result.symbol,
                "timeframe": result.timeframe,
                "timestamp": result.timestamp,
                "current_price": result.current_price,
                
                # Layer 1: Structure Skeleton
                "skeleton": result.skeleton.to_dict() if result.skeleton else None,
                
                # Layer 2: Sections
                "sections": [s.to_dict() for s in result.sections],
                "current_section": result.current_section.to_dict() if result.current_section else None,
                
                # Layer 5: State Machine
                "state": {
                    "market_state": result.market_state.name if result.market_state else None,
                    "market_bias": result.market_bias.name if result.market_bias else None,
                    "market_phase": result.market_phase.name if result.market_phase else None,
                    "confidence": result.state_confidence,
                    "reason": result.state_reason,
                },
                
                # Layer 6-8: Importance-scored elements
                "important_elements": [
                    {
                        "id": e.score.element_id,
                        "type": e.score.element_type,
                        "importance_score": round(e.score.final_score, 1),
                        "explanation": e.score.one_sentence,
                        "lifecycle": e.score.lifecycle_state.value,
                        "visual": e.visual,
                        "dimensions": {
                            "structural_relevance": round(e.score.structural_relevance, 1),
                            "recency": round(e.score.recency, 1),
                            "validation": round(e.score.validation_quality, 1),
                            "proximity": round(e.score.proximity, 1),
                        },
                        # Element data for rendering (price, timestamp, index, etc.)
                        "data": e.score.element_data,
                    }
                    for e in result.scored_elements if e.included
                ],
                
                # Summary statistics
                "summary": {
                    "total_elements": len(result.scored_elements),
                    "included_elements": sum(1 for e in result.scored_elements if e.included),
                    "excluded_elements": sum(1 for e in result.scored_elements if not e.included),
                },
            },
            "meta": {
                "candle_count": len(candles),
                "pipeline_version": "8-layer",
            }
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error analyzing market structure: {str(e)}"
        )

