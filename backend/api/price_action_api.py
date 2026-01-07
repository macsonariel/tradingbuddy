"""
Price Action Analysis API
Provides endpoints for price action analysis with Binance data
"""

from fastapi import APIRouter, Query, HTTPException
from typing import Optional, Dict, Any, List
from dataclasses import asdict
import sys
import os

# Add project root to path
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
project_root = os.path.dirname(backend_dir)
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from backend.chart.engines.price_action_engine.engine.data.loaders.binance_adapter import fetch_and_convert
from backend.chart.engines.price_action_engine.engine.orchestration import PriceActionAnalyzer
from backend.chart.engines.price_action_engine.engine.schemas import TIMEFRAME_HIERARCHY
from backend.chart.engines.price_action_engine.engine.visualization import build_annotations

router = APIRouter()


def snapshot_to_dict(snapshot) -> Dict[str, Any]:
    """Convert MarketSnapshot to JSON-serializable dict."""
    return {
        "symbol": snapshot.symbol,
        "timeframe": snapshot.timeframe,
        "timestamp": snapshot.timestamp,
        "current_price": snapshot.current_price,
        "swings": [asdict(s) for s in snapshot.swings],
        "structure_breaks": [asdict(sb) for sb in snapshot.structure_breaks],
        "protected_levels": [asdict(pl) for pl in snapshot.protected_levels],
        "ranges": [asdict(r) for r in snapshot.ranges],
        "active_range": asdict(snapshot.active_range) if snapshot.active_range else None,
        "liquidity_pools": [asdict(lp) for lp in snapshot.liquidity_pools],
        "recent_sweeps": [asdict(sw) for sw in snapshot.recent_sweeps],
        "fair_value_gaps": [asdict(fvg) for fvg in snapshot.fair_value_gaps],
        "in_range": snapshot.in_range,
        "value_zone": snapshot.value_zone,
        "volatility_state": snapshot.volatility_state,
    }


@router.get("/api/price-action")
async def analyze_price_action(
    symbol: str = Query("BTCUSDT", description="Trading symbol (e.g., BTCUSDT, ETHUSDT)"),
    timeframe: str = Query("1h", description="Chart timeframe (1m, 5m, 15m, 1h, 4h, 1d)"),
    periods: int = Query(100, description="Number of candles to analyze"),
):
    """
    Analyze price action for a single timeframe.
    
    Returns:
        MarketSnapshot with swings, structure breaks, protected levels, ranges, 
        liquidity pools, FVGs, and current market state.
    """
    try:
        # Fetch and convert data
        candles = await fetch_and_convert(symbol, timeframe, periods)
        
        if not candles:
            raise HTTPException(status_code=404, detail=f"No data found for {symbol}")
        
        # Analyze
        analyzer = PriceActionAnalyzer(symbol)
        
        # Determine if HTF based on timeframe
        htf_list = ["4h", "1d", "1w", "1M"]
        is_htf = timeframe in htf_list
        
        snapshot = analyzer.analyze_timeframe(candles, timeframe, is_htf=is_htf)
        
        return {
            "success": True,
            "data": snapshot_to_dict(snapshot),
            "meta": {
                "candle_count": len(candles),
                "is_htf": is_htf,
            }
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error analyzing price action: {str(e)}"
        )


@router.get("/api/price-action/mtf")
async def analyze_multi_timeframe(
    symbol: str = Query("BTCUSDT", description="Trading symbol"),
    htf: str = Query("4h", description="Higher timeframe (e.g., 4h, 1d)"),
    ltf: str = Query("15m", description="Lower timeframe (e.g., 15m, 1h)"),
    htf_periods: int = Query(100, description="Number of HTF candles"),
    ltf_periods: int = Query(200, description="Number of LTF candles"),
):
    """
    Analyze price action across multiple timeframes (HTF + LTF).
    
    Returns:
        MultiTimeframeSnapshot with both HTF and LTF analysis plus alignment status.
    """
    try:
        # Fetch HTF data
        htf_candles = await fetch_and_convert(symbol, htf, htf_periods)
        if not htf_candles:
            raise HTTPException(status_code=404, detail=f"No HTF data found for {symbol}")
        
        # Fetch LTF data
        ltf_candles = await fetch_and_convert(symbol, ltf, ltf_periods)
        if not ltf_candles:
            raise HTTPException(status_code=404, detail=f"No LTF data found for {symbol}")
        
        # Analyze
        analyzer = PriceActionAnalyzer(symbol)
        mtf_snapshot = analyzer.analyze_multi_timeframe(
            htf_candles=htf_candles,
            htf_timeframe=htf,
            ltf_candles=ltf_candles,
            ltf_timeframe=ltf
        )
        
        return {
            "success": True,
            "data": {
                "htf": snapshot_to_dict(mtf_snapshot.htf),
                "ltf": snapshot_to_dict(mtf_snapshot.ltf),
                "alignment": mtf_snapshot.alignment,
            },
            "meta": {
                "htf_candle_count": len(htf_candles),
                "ltf_candle_count": len(ltf_candles),
            }
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error analyzing multi-timeframe: {str(e)}"
        )


@router.get("/api/price-action/summary")
async def get_price_action_summary(
    symbol: str = Query("BTCUSDT", description="Trading symbol"),
    timeframe: str = Query("1h", description="Chart timeframe"),
    periods: int = Query(100, description="Number of candles"),
):
    """
    Get a simplified summary of price action state.
    
    Returns:
        Condensed view with key metrics only.
    """
    try:
        candles = await fetch_and_convert(symbol, timeframe, periods)
        
        if not candles:
            raise HTTPException(status_code=404, detail=f"No data found for {symbol}")
        
        analyzer = PriceActionAnalyzer(symbol)
        htf_list = ["4h", "1d", "1w", "1M"]
        is_htf = timeframe in htf_list
        
        snapshot = analyzer.analyze_timeframe(candles, timeframe, is_htf=is_htf)
        
        # Calculate bias from structure breaks
        bias = "neutral"
        if snapshot.structure_breaks:
            last_break = snapshot.structure_breaks[-1]
            if last_break.direction == "up":
                bias = "bullish"
            elif last_break.direction == "down":
                bias = "bearish"
        
        # Get key levels
        unbroken_highs = [pl.price for pl in snapshot.protected_levels if pl.kind == "high" and not pl.broken]
        unbroken_lows = [pl.price for pl in snapshot.protected_levels if pl.kind == "low" and not pl.broken]
        
        return {
            "success": True,
            "data": {
                "symbol": symbol,
                "timeframe": timeframe,
                "current_price": snapshot.current_price,
                "bias": bias,
                "value_zone": snapshot.value_zone,
                "volatility_state": snapshot.volatility_state,
                "in_range": snapshot.in_range,
                "stats": {
                    "swing_count": len(snapshot.swings),
                    "structure_break_count": len(snapshot.structure_breaks),
                    "protected_level_count": len(snapshot.protected_levels),
                    "liquidity_pool_count": len(snapshot.liquidity_pools),
                    "fvg_count": len(snapshot.fair_value_gaps),
                },
                "key_levels": {
                    "resistance": unbroken_highs[-3:] if unbroken_highs else [],
                    "support": unbroken_lows[-3:] if unbroken_lows else [],
                }
            }
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error getting summary: {str(e)}"
        )


@router.get("/api/price-action/annotations")
async def get_annotations(
    symbol: str = Query("BTCUSDT", description="Trading symbol"),
    timeframe: str = Query("1h", description="Chart timeframe"),
    periods: int = Query(100, description="Number of candles"),
):
    """
    Get D3-ready annotations for chart rendering.
    
    Returns:
        Annotations formatted for direct use with D3.js rendering.
    """
    try:
        candles = await fetch_and_convert(symbol, timeframe, periods)
        
        if not candles:
            raise HTTPException(status_code=404, detail=f"No data found for {symbol}")
        
        analyzer = PriceActionAnalyzer(symbol)
        htf_list = ["4h", "1d", "1w", "1M"]
        is_htf = timeframe in htf_list
        
        snapshot = analyzer.analyze_timeframe(candles, timeframe, is_htf=is_htf)
        
        # Build D3-ready annotations
        annotations = build_annotations(snapshot)
        
        return {
            "success": True,
            "data": annotations,
            "meta": {
                "symbol": symbol,
                "timeframe": timeframe,
                "candle_count": len(candles),
                "current_price": snapshot.current_price,
            }
        }
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"Error building annotations: {str(e)}"
        )


@router.get("/api/price-action/narrative")
async def get_pa_narrative(
    symbol: str = Query("BTCUSDT", description="Trading symbol"),
    timeframe: str = Query("1h", description="Chart timeframe"),
    periods: int = Query(100, description="Number of candles to analyze"),
):
    """
    Get human-friendly Price Action narrative analysis.
    
    Returns scenario classification, trend analysis, key levels, and trading insights.
    """
    try:
        from backend.chart.engines.price_action_engine.narrative import build_pa_narrative
        
        candles = await fetch_and_convert(symbol, timeframe, periods)
        if not candles:
            raise HTTPException(status_code=404, detail=f"No data found for {symbol}")
        
        analyzer = PriceActionAnalyzer(symbol)
        htf_list = ["4h", "1d", "1w", "1M"]
        is_htf = timeframe in htf_list
        
        snapshot = analyzer.analyze_timeframe(candles, timeframe, is_htf=is_htf)
        annotations = build_annotations(snapshot)
        
        current_price = snapshot.current_price
        
        # Build narrative
        narrative = build_pa_narrative(annotations, symbol, timeframe, current_price)
        
        return {
            "success": True,
            "data": narrative.to_dict(),
            "meta": {
                "symbol": symbol,
                "timeframe": timeframe,
                "current_price": current_price,
            }
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error building PA narrative: {str(e)}"
        )


@router.get("/api/price-action/analysis")
async def get_market_analysis(
    symbol: str = Query("BTCUSDT", description="Trading symbol"),
    timeframe: str = Query("1h", description="Chart timeframe"),
    periods: int = Query(100, description="Number of candles"),
):
    """
    Get formatted 8-section market analysis.
    
    Returns structured analysis with:
    - Section 1: Market Context
    - Section 2: Structure
    - Section 3: Liquidity
    - Section 4: Important Levels
    - Section 5: Momentum
    - Section 6: Direction
    - Section 7: Invalidation
    - Section 8: Projection
    """
    try:
        # Fetch data
        candles = await fetch_and_convert(symbol, timeframe, periods)
        
        if not candles:
            raise HTTPException(status_code=404, detail=f"No data found for {symbol}")
        
        # Analyze
        analyzer = PriceActionAnalyzer(symbol)
        htf_list = ["4h", "1d", "1w", "1M"]
        is_htf = timeframe in htf_list
        
        snapshot = analyzer.analyze_timeframe(candles, timeframe, is_htf=is_htf)
        
        # Get analysis
        if not snapshot.analysis:
            return {
                "success": False,
                "error": "No analysis generated"
            }
        
        analysis_dict = snapshot.analysis.to_dict()
        
        # Format for web display
        return {
            "success": True,
            "symbol": symbol,
            "timeframe": timeframe,
            "current_price": snapshot.current_price,
            "timestamp": snapshot.timestamp,
            
            # 8 Sections
            "section_1_context": analysis_dict.get("section_1_context", {}),
            "section_2_structure": analysis_dict.get("section_2_structure", {}),
            "section_3_liquidity": analysis_dict.get("section_3_liquidity", {}),
            "section_4_levels": analysis_dict.get("section_4_levels", {}),
            "section_5_momentum": analysis_dict.get("section_5_momentum", {}),
            "section_6_direction": analysis_dict.get("section_6_direction", {}),
            "section_7_invalidation": analysis_dict.get("section_7_invalidation", {}),
            "section_8_projection": analysis_dict.get("section_8_projection", {}),
            
            # Overall
            "market_state": analysis_dict.get("market_state"),
            "clarity_score": analysis_dict.get("clarity_score"),
            "summary": analysis_dict.get("summary"),
            
            # Additional data
            "legs": [
                {
                    "direction": leg.direction,
                    "type": leg.leg_type,
                    "start_price": leg.start_price,
                    "end_price": leg.end_price,
                    "candle_count": leg.candle_count,
                }
                for leg in snapshot.legs[-5:]  # Last 5 legs
            ] if snapshot.legs else [],
            
            "patterns": [
                {
                    "type": p.pattern_type,
                    "signal": p.signal,
                    "price": p.price,
                    "description": p.description,
                    "strength": p.strength,
                }
                for p in snapshot.patterns
            ] if snapshot.patterns else [],
        }
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"Error generating analysis: {str(e)}"
        )
