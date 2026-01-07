"""Core Analysis API Endpoint.

Provides /api/core/analyze endpoint for core structure analysis.
"""
from fastapi import APIRouter, Query, HTTPException
from typing import Dict, Any
from dataclasses import asdict

from backend.chart.engines.price_action_engine.engine.data.loaders.binance_adapter import fetch_and_convert
from backend.chart.engines.core import run_pipeline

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
    """
    try:
        candles = await fetch_and_convert(symbol, timeframe, periods)
        
        if not candles:
            raise HTTPException(status_code=404, detail=f"No data found for {symbol}")
        
        snapshot = run_pipeline(candles, symbol, timeframe)
        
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
