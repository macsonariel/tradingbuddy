"""
Analysis API
Exposes the Universal Market Analysis and SMC Analysis endpoints
"""

from fastapi import APIRouter, HTTPException, Body
from typing import Dict, Any, Optional
from pydantic import BaseModel

from backend.chart.chart_data_fetcher import fetch_ohlcv_data
from backend.chart.scanners.market_analysis import aggregate_market_analysis

router = APIRouter()

class AnalysisRequest(BaseModel):
    symbol: str
    current_timeframe: str
    periods: int = 150
    source: str = "binance"
    
@router.post("/api/universal-market-analysis")
async def get_universal_analysis(request: AnalysisRequest):
    """
    Get comprehensive market analysis including phases, structure, and events.
    """
    try:
        # 1. Fetch Real Data
        ohlcv = await fetch_ohlcv_data(
            symbol=request.symbol,
            timeframe=request.current_timeframe,
            lookback=request.periods,
            source=request.source
        )
        
        # Convert list of dicts to "chart_data" format expected by scanners (arrays)
        chart_data = {
            "x": [c["timestamp"] for c in ohlcv],
            "open": [c["open"] for c in ohlcv],
            "high": [c["high"] for c in ohlcv],
            "low": [c["low"] for c in ohlcv],
            "close": [c["close"] for c in ohlcv],
            "volume": [c["volume"] for c in ohlcv]
        }
        
        # 2. Run Aggregate Analysis
        analysis_result = aggregate_market_analysis(
            chart_data=chart_data,
            config=None # Use defaults
        )
        
        # 3. Add Frontend-Specific Fields (Compatibility Layer)
        # The frontend expects 'timeframes', 'htf_bias', etc.
        # We'll map the analysis result to match what the frontend expects.
        
        response = {
            "symbol": request.symbol,
            "current_timeframe": request.current_timeframe,
            "timeframes": {
                request.current_timeframe: {
                    "macro_trend_direction": analysis_result.get("ai_summary", {}).get("market_context", {}).get("trend", "Neutral"),
                    "macro_trend_strength": 75, # Placeholder or calc from momentum
                    "micro_trend_direction": analysis_result.get("ai_summary", {}).get("market_context", {}).get("momentum_direction", "Neutral"),
                    "micro_trend_strength": 60,
                    "volatility_values": [v.get("realizedVol", 0) for v in analysis_result.get("analysis", {}).get("volatility", {}).get("recent", [])] if analysis_result.get("analysis", {}).get("volatility") else [],
                    "volume_bars": chart_data["volume"][-30:], # Last 30 volume bars
                    "volume_direction": analysis_result.get("analysis", {}).get("volume", {}).get("current", {}).get("direction", "neutral")
                }
            },
            "htf_bias": {
                "direction": "Neutral", # implementation TODO: fetch higher TF
                "confidence": 0.5
            },
            "timeframe_alignment": {
                "status": "Mixed",
                "score": 0.5
            }
        }
        
        # Merge the full analysis into the response so the frontend has access to everything
        response.update(analysis_result)
        
        return response

    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/api/smc-analysis")
async def get_smc_analysis(request: AnalysisRequest):
    """
    Get SMC specific analysis (BOS, CHOCH, FVG).
    Currently maps the universal analysis to SMC format.
    """
    try:
        # Reuse the universal analysis logic for now
        # In the future, this could run a dedicated SMC scanner
        
        ohlcv = await fetch_ohlcv_data(
            symbol=request.symbol,
            timeframe=request.current_timeframe,
            lookback=request.periods,
            source=request.source
        )
        
        chart_data = {
            "x": [c["timestamp"] for c in ohlcv],
            "open": [c["open"] for c in ohlcv],
            "high": [c["high"] for c in ohlcv],
            "low": [c["low"] for c in ohlcv],
            "close": [c["close"] for c in ohlcv],
            "volume": [c["volume"] for c in ohlcv]
        }
        
        analysis_result = aggregate_market_analysis(chart_data)
        
        # Map to SMC format expected by frontend
        swings = analysis_result.get("analysis", {}).get("swings", {})
        summary = swings.get("summary", {})
        
        return {
            "symbol": request.symbol,
            "current_timeframe": request.current_timeframe,
            "timeframes": {
                request.current_timeframe: {
                    "macro_structure_direction": "Bullish" if summary.get("recent_bos", 0) > 0 else "Bearish", # Simplified
                    "macro_structure_quality": 80,
                    "macro_bos_count": summary.get("recent_bos", 0),
                    "macro_choch_count": summary.get("recent_choch", 0),
                    "market_character": "Trending",
                    "macro_fvg_count": 0, # FVG not yet in aggregate
                    "macro_active_fvg_count": 0
                }
            }
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
