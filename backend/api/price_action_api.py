"""Price Action API - Endpoints for price action analysis.

Provides endpoints for:
- Pattern detection (single and multi-candle)
- Pattern analysis
- Price action interpretation
- Volume analysis
"""

from fastapi import APIRouter, Query, HTTPException
from typing import Dict, Any, List
import asyncio

from backend.chart.data.chart_data_fetcher import async_fetch_and_convert as fetch_candles
from backend.chart.engines.core.schemas import Candle
from backend.chart.engines.price_action.pipeline import PriceActionPipeline
from backend.chart.engines.price_action.detectors import detect_single_candle_patterns
from backend.chart.engines.price_action.detectors.two_candle_patterns import detect_two_candle_patterns
from backend.chart.engines.price_action.detectors.three_candle_patterns import detect_three_candle_patterns
from backend.chart.engines.price_action.detectors.trendline_detector import detect_trendlines
from backend.chart.engines.price_action.detectors.chart_pattern_detector import detect_chart_patterns
from backend.chart.engines.price_action.detectors.trendline_pattern_detector import TrendlinePatternDetector
from backend.chart.engines.core.pipeline import Pipeline as CorePipeline

router = APIRouter(prefix="/api/price-action", tags=["price-action"])

# Reusable pipeline instances
pipeline = PriceActionPipeline()
core_pipeline = CorePipeline()


async def _get_candles(symbol: str, timeframe: str, periods: int) -> List[Candle]:
    """Fetch candles using the chart data fetcher."""
    candles = await fetch_candles(symbol, timeframe, periods)
    return candles


def _get_active_zone_bounds(candles: List[Candle], symbol: str, timeframe: str):
    """Get active drawing zone bounds from Core Pipeline.
    
    Returns:
        Tuple of (zone_start_index, zone_end_index) or (None, None) if no zones
    """
    import sys
    from backend.chart.rendering import detect_drawing_zones
    
    # Run Core Pipeline to get swings
    snapshot = core_pipeline.run(candles, symbol, timeframe)
    
    # Check if we have drawing zones from pipeline
    if snapshot.drawing_zones:
        active_zone = snapshot.drawing_zones[0]
        zone_start = getattr(active_zone, 'start_index', None)
        zone_end = getattr(active_zone, 'end_index', None)
        if zone_start is not None and zone_end is not None:
            sys.stderr.write(f"[PA API] Using pipeline zones: {zone_start} to {zone_end}\n")
            sys.stderr.flush()
            return zone_start, zone_end
    
    # Fallback: Use external swings if available, otherwise find alternating pair
    swings = snapshot.swings
    external_swings = [s for s in swings if s.degree == "external"]
    
    if len(external_swings) >= 2:
        # Use last 2 external swings
        sorted_ext = sorted(external_swings, key=lambda s: s.index)
        last_two = sorted_ext[-2:]
        zone_start = last_two[0].index
        zone_end = last_two[1].index
        sys.stderr.write(f"[PA API] Using external swings zone: {zone_start} to {zone_end}\n")
        sys.stderr.flush()
        return zone_start, zone_end
    
    # Second fallback: Use last alternating pair from recent swings
    if len(swings) >= 4:
        recent_swings = swings[-20:]  # Last 20 swings
        for i in range(len(recent_swings) - 2, -1, -1):
            s1 = recent_swings[i]
            s2 = recent_swings[i + 1] if i + 1 < len(recent_swings) else None
            if s2 and s1.kind != s2.kind:
                zone_start = min(s1.index, s2.index)
                zone_end = max(s1.index, s2.index)
                sys.stderr.write(f"[PA API] Using fallback zone: {zone_start} to {zone_end}\n")
                sys.stderr.flush()
                return zone_start, zone_end
    
    sys.stderr.write(f"[PA API] No zones found, not filtering patterns\n")
    sys.stderr.flush()
    return None, None


@router.get("/analyze")
async def analyze_price_action(
    symbol: str = Query("BTCUSDT", description="Trading pair"),
    timeframe: str = Query("1h", description="Timeframe"),
    periods: int = Query(200, description="Number of candles"),
) -> Dict[str, Any]:
    """Run complete Price Action analysis.
    
    Returns:
        Full PriceActionSnapshot with patterns, volume, and interpretation
    """
    try:
        # Get candle data
        candles = await _get_candles(symbol, timeframe, periods)
        if not candles:
            raise HTTPException(status_code=404, detail="No data available")
        
        # Run analysis
        snapshot = pipeline.run(
            candles=candles,
            symbol=symbol,
            timeframe=timeframe,
        )
        
        return snapshot.to_dict()
        
    except Exception as e:
        print(f"[PriceActionAPI] Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/patterns")
async def get_patterns(
    symbol: str = Query("BTCUSDT", description="Trading pair"),
    timeframe: str = Query("1h", description="Timeframe"),
    periods: int = Query(100, description="Number of candles"),
    pattern_type: str = Query("all", description="'single', 'multi', or 'all'"),
) -> Dict[str, Any]:
    """Get detected candlestick patterns.
    
    Args:
        pattern_type: Filter patterns - 'single', 'multi', or 'all'
        
    Returns:
        List of detected patterns with analysis
    """
    try:
        candles = await _get_candles(symbol, timeframe, periods)
        if not candles:
            raise HTTPException(status_code=404, detail="No data available")
        
        # Run analysis
        snapshot = pipeline.run(
            candles=candles,
            symbol=symbol,
            timeframe=timeframe,
        )
        
        result = {
            "symbol": symbol,
            "timeframe": timeframe,
            "total_candles": len(candles),
        }
        
        if pattern_type in ("single", "all"):
            result["single_candle_patterns"] = [
                {
                    "pattern": p.pattern_type.value,
                    "signal": p.signal,
                    "meaning": p.meaning,
                    "index": p.index,
                    "timestamp": p.timestamp,
                    "strength": p.strength,
                    "reliability": p.reliability,
                    "at_support": p.at_support,
                    "at_resistance": p.at_resistance,
                    "prices": {
                        "open": p.open_price,
                        "high": p.high_price,
                        "low": p.low_price,
                        "close": p.close_price,
                    },
                    "metrics": {
                        "body_percent": p.body_percent,
                        "upper_wick_ratio": p.upper_wick_ratio,
                        "lower_wick_ratio": p.lower_wick_ratio,
                    },
                }
                for p in snapshot.single_candle_patterns[:20]  # Recent 20
            ]
            result["single_count"] = len(snapshot.single_candle_patterns)
        
        if pattern_type in ("multi", "all"):
            from dataclasses import asdict
            result["multi_candle_patterns"] = [
                asdict(p) for p in snapshot.candlestick_patterns[:20]
            ]
            result["multi_count"] = len(snapshot.candlestick_patterns)
        
        # Include pattern analysis summary
        if snapshot.pattern_analysis:
            result["analysis"] = snapshot.pattern_analysis.to_dict()
        
        return result
        
    except Exception as e:
        print(f"[PriceActionAPI] Pattern error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/interpretation")
async def get_interpretation(
    symbol: str = Query("BTCUSDT", description="Trading pair"),
    timeframe: str = Query("1h", description="Timeframe"),
    periods: int = Query(100, description="Number of candles"),
) -> Dict[str, Any]:
    """Get price action interpretation with signals.
    
    Returns:
        Market state, signals, and suggested actions
    """
    try:
        candles = await _get_candles(symbol, timeframe, periods)
        if not candles:
            raise HTTPException(status_code=404, detail="No data available")
        
        snapshot = pipeline.run(
            candles=candles,
            symbol=symbol,
            timeframe=timeframe,
        )
        
        result = {
            "symbol": symbol,
            "timeframe": timeframe,
            "current_price": snapshot.current_price,
            "bias": snapshot.bias,
            "bias_strength": snapshot.bias_strength,
        }
        
        if snapshot.interpretation:
            interp = snapshot.interpretation
            result["state"] = interp.state.value
            result["state_strength"] = interp.state_strength
            result["action_suggested"] = interp.action_suggested
            result["trend_alignment"] = interp.trend_alignment
            result["sr_context"] = interp.sr_context
            
            if interp.primary_signal:
                result["primary_signal"] = {
                    "type": interp.primary_signal.signal_type,
                    "direction": interp.primary_signal.direction,
                    "strength": interp.primary_signal.strength,
                    "message": interp.primary_signal.message,
                    "source": interp.primary_signal.source_pattern,
                }
            
            result["signal_count"] = len(interp.signals)
        
        return result
        
    except Exception as e:
        print(f"[PriceActionAPI] Interpretation error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/summary")
async def get_summary(
    symbol: str = Query("BTCUSDT", description="Trading pair"),
    timeframe: str = Query("1h", description="Timeframe"),
    periods: int = Query(100, description="Number of candles"),
) -> Dict[str, Any]:
    """Get a concise summary of price action analysis.
    
    Returns:
        Key metrics and signals in a compact format
    """
    try:
        candles = await _get_candles(symbol, timeframe, periods)
        if not candles:
            raise HTTPException(status_code=404, detail="No data available")
        
        snapshot = pipeline.run(
            candles=candles,
            symbol=symbol,
            timeframe=timeframe,
        )
        
        # Build summary
        summary = {
            "symbol": symbol,
            "timeframe": timeframe,
            "price": snapshot.current_price,
            "bias": snapshot.bias,
            "bias_strength": round(snapshot.bias_strength, 2),
            
            # Pattern counts
            "patterns": {
                "single": len(snapshot.single_candle_patterns),
                "multi": len(snapshot.candlestick_patterns),
                "total": snapshot.pattern_count,
            },
            
            # Recent pattern
            "recent_pattern": None,
            
            # Volume
            "volume": {
                "trend_confirmation": snapshot.volume_profile.trend_confirmation if snapshot.volume_profile else "unknown",
                "ratio": round(snapshot.volume_profile.volume_ratio, 2) if snapshot.volume_profile else 1.0,
            },
            
            # Key levels
            "levels": {
                "resistance": snapshot.nearest_resistance,
                "support": snapshot.nearest_support,
            },
            
            # Interpretation
            "action": snapshot.interpretation.action_suggested if snapshot.interpretation else "wait",
            "state": snapshot.interpretation.state.value if snapshot.interpretation else "neutral",
        }
        
        # Add recent single candle pattern if exists
        if snapshot.single_candle_patterns:
            p = snapshot.single_candle_patterns[0]
            summary["recent_pattern"] = {
                "type": p.pattern_type.value,
                "signal": p.signal,
                "strength": round(p.strength, 2),
            }
        
        return summary
        
    except Exception as e:
        print(f"[PriceActionAPI] Summary error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/render")
async def get_render_data(
    symbol: str = Query("BTCUSDT", description="Trading pair"),
    timeframe: str = Query("1h", description="Timeframe"),
    periods: int = Query(200, description="Number of candles"),
) -> Dict[str, Any]:
    """Get data optimized for frontend rendering.
    
    Returns:
        Pattern data with positions for D3.js rendering
    """
    try:
        candles = await _get_candles(symbol, timeframe, periods)
        if not candles:
            raise HTTPException(status_code=404, detail="No data available")
        
        snapshot = pipeline.run(
            candles=candles,
            symbol=symbol,
            timeframe=timeframe,
        )
        
        return {
            "symbol": symbol,
            "timeframe": timeframe,
            
            # Single candle patterns for drawing
            "single_patterns": [
                {
                    "id": p.id,
                    "type": p.pattern_type.value,
                    "signal": p.signal,
                    "meaning": p.meaning,
                    "index": p.index,
                    "timestamp": p.timestamp,
                    "high": p.high_price,
                    "low": p.low_price,
                    "open": p.open_price,
                    "close": p.close_price,
                    "strength": p.strength,
                    "at_support": p.at_support,
                    "at_resistance": p.at_resistance,
                }
                for p in snapshot.single_candle_patterns
            ],
            
            # Multi-candle patterns for drawing
            "multi_patterns": [
                {
                    "type": p.pattern_type.value,
                    "direction": p.direction,
                    "index": p.index,
                    "end_index": p.end_index,
                    "timestamp": p.timestamp,
                    "candle_count": p.candle_count,
                }
                for p in snapshot.candlestick_patterns
            ],
            
            # Key analysis
            "bias": snapshot.bias,
            "interpretation": snapshot.interpretation.to_dict() if snapshot.interpretation else None,
        }
        
    except Exception as e:
        print(f"[PriceActionAPI] Render error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/two-candle-patterns")
async def get_two_candle_patterns(
    symbol: str = Query("BTCUSDT", description="Trading pair"),
    timeframe: str = Query("1h", description="Timeframe"),
    periods: int = Query(200, description="Number of candles"),
) -> Dict[str, Any]:
    """Get two-candlestick patterns (Engulfing patterns).
    
    Returns:
        List of detected two-candle patterns for D3.js rendering
    """
    try:
        candles = await _get_candles(symbol, timeframe, periods)
        if not candles:
            raise HTTPException(status_code=404, detail="No data available")
        
        # Get active zone bounds for filtering
        zone_start, zone_end = _get_active_zone_bounds(candles, symbol, timeframe)
        
        # Detect two-candle patterns
        patterns = detect_two_candle_patterns(candles)
        
        # Filter patterns to active zone (use end_index for two-candle patterns)
        if zone_start is not None and zone_end is not None:
            patterns = [p for p in patterns if zone_start <= p.end_index <= zone_end]
        
        return {
            "symbol": symbol,
            "timeframe": timeframe,
            "total_candles": len(candles),
            "pattern_count": len(patterns),
            "zone_filter": {"start": zone_start, "end": zone_end},
            "patterns": [
                {
                    "id": p.id,
                    "pattern_type": p.pattern_type.value,
                    "signal": p.signal,
                    "meaning": p.meaning,
                    "start_index": p.start_index,
                    "end_index": p.end_index,
                    "timestamp": p.timestamp,
                    "first_open": p.first_open,
                    "first_close": p.first_close,
                    "first_high": p.first_high,
                    "first_low": p.first_low,
                    "second_open": p.second_open,
                    "second_close": p.second_close,
                    "second_high": p.second_high,
                    "second_low": p.second_low,
                    "engulf_ratio": round(p.engulf_ratio, 2),
                    "body_ratio": round(p.body_ratio, 2),
                    "strength": round(p.strength, 2),
                    "reliability": round(p.reliability, 2),
                    "trend_before": p.trend_before,
                    "at_support": p.at_support,
                    "at_resistance": p.at_resistance,
                }
                for p in patterns
            ],
        }
        
    except Exception as e:
        print(f"[PriceActionAPI] Two-candle patterns error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/single-candle-patterns")
async def get_single_candle_patterns(
    symbol: str = Query("BTCUSDT", description="Trading pair"),
    timeframe: str = Query("1h", description="Timeframe"),
    periods: int = Query(200, description="Number of candles"),
) -> Dict[str, Any]:
    """Get single-candlestick patterns (Doji, Hammer, Marubozu, etc).
    
    Returns:
        List of detected single-candle patterns for D3.js rendering
    """
    try:
        candles = await _get_candles(symbol, timeframe, periods)
        if not candles:
            raise HTTPException(status_code=404, detail="No data available")
        
        # Get active zone bounds for filtering
        zone_start, zone_end = _get_active_zone_bounds(candles, symbol, timeframe)
        print(f"[SINGLE API] zone_start={zone_start}, zone_end={zone_end}", flush=True)
        
        # Detect single-candle patterns
        patterns = detect_single_candle_patterns(candles)
        
        # Filter patterns to active zone
        if zone_start is not None and zone_end is not None:
            patterns = [p for p in patterns if zone_start <= p.index <= zone_end]
        
        return {
            "symbol": symbol,
            "timeframe": timeframe,
            "total_candles": len(candles),
            "pattern_count": len(patterns),
            "zone_filter": {"start": zone_start, "end": zone_end},
            "patterns": [
                {
                    "id": p.id,
                    "pattern_type": p.pattern_type.value,
                    "signal": p.signal,
                    "meaning": p.meaning,
                    "index": p.index,
                    "timestamp": p.timestamp,
                    "open_price": p.open_price,
                    "close_price": p.close_price,
                    "high_price": p.high_price,
                    "low_price": p.low_price,
                    "body_size": round(p.body_size, 2),
                    "body_percent": round(p.body_percent, 4),
                    "upper_wick": round(p.upper_wick, 2),
                    "lower_wick": round(p.lower_wick, 2),
                    "strength": round(p.strength, 2),
                    "reliability": round(p.reliability, 2),
                    "trend_before": p.trend_before,
                    "at_support": p.at_support,
                    "at_resistance": p.at_resistance,
                }
                for p in patterns
            ],
        }
        
    except Exception as e:
        print(f"[PriceActionAPI] Single-candle patterns error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/three-candle-patterns")
async def get_three_candle_patterns(
    symbol: str = Query("BTCUSDT", description="Trading pair"),
    timeframe: str = Query("1h", description="Timeframe"),
    periods: int = Query(200, description="Number of candles"),
) -> Dict[str, Any]:
    """Get three-candlestick patterns (Morning/Evening Star, Three White Soldiers, etc).
    
    Returns:
        List of detected three-candle patterns for D3.js rendering
    """
    try:
        candles = await _get_candles(symbol, timeframe, periods)
        if not candles:
            raise HTTPException(status_code=404, detail="No data available")
        
        # Get active zone bounds for filtering
        zone_start, zone_end = _get_active_zone_bounds(candles, symbol, timeframe)
        
        # Detect three-candle patterns
        patterns = detect_three_candle_patterns(candles)
        
        # Filter patterns to active zone (use end_index for three-candle patterns)
        if zone_start is not None and zone_end is not None:
            patterns = [p for p in patterns if zone_start <= p.end_index <= zone_end]
        
        return {
            "symbol": symbol,
            "timeframe": timeframe,
            "total_candles": len(candles),
            "pattern_count": len(patterns),
            "zone_filter": {"start": zone_start, "end": zone_end},
            "patterns": [
                {
                    "id": p.id,
                    "pattern_type": p.pattern_type.value,
                    "signal": p.signal,
                    "meaning": p.meaning,
                    "start_index": p.start_index,
                    "end_index": p.end_index,
                    "timestamp": p.timestamp,
                    "first_open": p.first_open,
                    "first_close": p.first_close,
                    "first_high": p.first_high,
                    "first_low": p.first_low,
                    "second_open": p.second_open,
                    "second_close": p.second_close,
                    "second_high": p.second_high,
                    "second_low": p.second_low,
                    "third_open": p.third_open,
                    "third_close": p.third_close,
                    "third_high": p.third_high,
                    "third_low": p.third_low,
                    "strength": round(p.strength, 2),
                    "reliability": round(p.reliability, 2),
                    "trend_before": p.trend_before,
                    "at_support": p.at_support,
                    "at_resistance": p.at_resistance,
                }
                for p in patterns
            ],
        }
        
    except Exception as e:
        print(f"[PriceActionAPI] Three-candle patterns error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/trendlines")
async def get_trendlines(
    symbol: str = Query("BTCUSDT", description="Trading pair"),
    timeframe: str = Query("1h", description="Timeframe"),
    periods: int = Query(200, description="Number of candles"),
) -> Dict[str, Any]:
    """Get trendlines and channels detected from swing points.
    
    Returns:
        Trendlines and channels for D3.js rendering
    """
    try:
        # Get candles
        candles = await _get_candles(symbol, timeframe, periods)
        if not candles:
            raise HTTPException(status_code=404, detail="No data available")
        
        # Get swing points and zone bounds from Core Engine
        snapshot = core_pipeline.run(candles, symbol, timeframe)
        
        # Get active zone bounds
        zone_start, zone_end = None, None
        if snapshot.drawing_zones:
            active_zone = snapshot.drawing_zones[0]
            zone_start = getattr(active_zone, 'start_index', None)
            zone_end = getattr(active_zone, 'end_index', None)
        
        # Convert swings to dict format
        swings = [
            {
                "id": s.id,
                "index": s.index,
                "timestamp": s.timestamp,
                "price": s.price,
                "kind": s.kind,
                "label": s.label,
                "degree": s.degree,
            }
            for s in snapshot.swings
        ]
        
        # Convert candles to dict format
        candle_dicts = [
            {
                "timestamp": c.timestamp,
                "open": c.open,
                "high": c.high,
                "low": c.low,
                "close": c.close,
            }
            for c in candles
        ]
        
        current_price = candles[-1].close if candles else 0
        
        # Detect trendlines
        trendlines, channels = detect_trendlines(swings, candle_dicts, current_price)
        
        # NOTE: Trendlines are NOT filtered by zone - they should appear across entire chart
        
        return {
            "symbol": symbol,
            "timeframe": timeframe,
            "total_candles": len(candles),
            "trendline_count": len(trendlines),
            "channel_count": len(channels),
            "trendlines": [
                {
                    "id": t.id,
                    "type": t.trendline_type.value,
                    "signal": t.signal,
                    "start_index": t.start_index,
                    "start_timestamp": t.start_timestamp,
                    "start_price": round(t.start_price, 2),
                    "end_index": t.end_index,
                    "end_timestamp": t.end_timestamp,
                    "end_price": round(t.end_price, 2),
                    "current_index": t.current_index,
                    "current_price": round(t.current_price, 2),
                    "touch_count": t.touch_count,
                    "touch_points": [
                        {"index": tp.index, "timestamp": tp.timestamp, "price": round(tp.price, 2)}
                        for tp in t.touch_points
                    ],
                    "slope": round(t.slope, 6),
                    "angle_degrees": round(t.angle_degrees, 2),
                    "validity_score": round(t.validity_score, 2),
                    # First break info
                    "is_broken": t.is_broken,
                    "break_index": t.break_index,
                    "break_price": round(t.break_price, 2) if t.break_price else None,
                    "break_timestamp": t.break_timestamp,
                    # S/R role after first break
                    "becomes_sr": t.becomes_sr,
                    "sr_role": t.sr_role,
                    # Second break info (terminates trendline)
                    "second_break": t.second_break,
                    "second_break_index": t.second_break_index,
                    "second_break_price": round(t.second_break_price, 2) if t.second_break_price else None,
                    "second_break_timestamp": t.second_break_timestamp,
                    "terminated": t.terminated,
                }
                for t in trendlines
            ],
            "channels": [
                {
                    "id": c.id,
                    "type": c.channel_type.value,
                    "signal": c.signal,
                    "support": {
                        "start_timestamp": c.support_line.start_timestamp,
                        "start_price": round(c.support_line.start_price, 2),
                        "end_timestamp": c.support_line.end_timestamp,
                        "end_price": round(c.support_line.end_price, 2),
                        "current_price": round(c.support_line.current_price, 2),
                    },
                    "resistance": {
                        "start_timestamp": c.resistance_line.start_timestamp,
                        "start_price": round(c.resistance_line.start_price, 2),
                        "end_timestamp": c.resistance_line.end_timestamp,
                        "end_price": round(c.resistance_line.end_price, 2),
                        "current_price": round(c.resistance_line.current_price, 2),
                    },
                    "width": round(c.width, 2),
                    "midline_price": round(c.midline_price, 2),
                    "current_position": round(c.current_position, 2),
                    "quality_score": round(c.quality_score, 2),
                }
                for c in channels
            ],
        }
        
    except Exception as e:
        print(f"[PriceActionAPI] Trendlines error: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/chart-patterns")
async def get_chart_patterns(
    symbol: str = Query("BTCUSDT", description="Trading pair"),
    timeframe: str = Query("1h", description="Timeframe"),
    periods: int = Query(200, description="Number of candles"),
) -> Dict[str, Any]:
    """Detect chart patterns (double tops, triangles, etc.).
    
    Returns detected chart patterns with:
    - Pattern type and status (forming/complete/triggered)
    - Key pattern points
    - Breakout levels
    - Measured move targets
    """
    try:
        # Get candles
        candles = await _get_candles(symbol, timeframe, periods)
        if not candles:
            raise HTTPException(status_code=404, detail="No data available")
        
        # Get swing points and zone bounds from Core Engine
        snapshot = core_pipeline.run(candles, symbol, timeframe)
        
        # Get active zone bounds
        zone_start, zone_end = None, None
        if snapshot.drawing_zones:
            active_zone = snapshot.drawing_zones[0]
            zone_start = getattr(active_zone, 'start_index', None)
            zone_end = getattr(active_zone, 'end_index', None)
        
        # Convert swings to dict format
        swings = [
            {
                'index': s.index,
                'timestamp': s.timestamp,
                'price': s.price,
                'kind': s.kind,
            }
            for s in snapshot.swings
        ]
        
        # Convert candles to dict format
        candle_dicts = [
            {
                'timestamp': c.timestamp,
                'open': c.open,
                'high': c.high,
                'low': c.low,
                'close': c.close,
            }
            for c in candles
        ]
        
        # Get current price
        current_price = candles[-1].close if candles else None
        
        # Detect chart patterns
        patterns = detect_chart_patterns(swings, candle_dicts, current_price)
        
        # Filter patterns to active zone (keep if pattern overlaps with zone)
        if zone_start is not None and zone_end is not None:
            patterns = [
                p for p in patterns
                if hasattr(p, 'start_index') and hasattr(p, 'end_index') and
                   p.start_index <= zone_end and p.end_index >= zone_start
            ]
        
        return {
            "symbol": symbol,
            "timeframe": timeframe,
            "candle_count": len(candles),
            "pattern_count": len(patterns),
            "zone_filter": {"start": zone_start, "end": zone_end},
            "patterns": [p.to_dict() for p in patterns],
        }
        
    except Exception as e:
        print(f"[PriceActionAPI] Chart patterns error: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/trendline-patterns")
async def get_trendline_patterns(
    symbol: str = Query("BTCUSDT", description="Trading pair"),
    timeframe: str = Query("1h", description="Timeframe"),
    periods: int = Query(200, ge=50, le=1000, description="Number of candles"),
):
    """Detect patterns using trendline geometry.
    
    Classifies patterns based on support/resistance trendline angles:
    - Rising Wedge: Both lines ascending, converging
    - Falling Wedge: Both lines descending, converging  
    - Ascending Triangle: Rising support, flat resistance
    - Descending Triangle: Flat support, falling resistance
    - Symmetrical Triangle: Lines converging equally
    - Rectangle: Both lines flat
    """
    try:
        candles = await _get_candles(symbol, timeframe, periods)
        if not candles:
            raise HTTPException(status_code=404, detail="No data available")
        
        # Get swings from core pipeline
        snapshot = core_pipeline.run(candles, symbol, timeframe)
        
        # Convert swings to dict format expected by detector
        swings = []
        for s in snapshot.swings:
            swings.append({
                "index": s.index,
                "timestamp": s.timestamp,
                "price": s.price,
                "kind": s.kind,
                "label": s.label,
                "degree": getattr(s, 'degree', 'internal'),
            })
        
        # Convert candles to dict format
        candle_dicts = []
        for c in candles:
            candle_dicts.append({
                "index": c.index,
                "open": c.open,
                "high": c.high,
                "low": c.low,
                "close": c.close,
                "volume": c.volume,
                "timestamp": c.timestamp,
            })
        
        # Detect patterns using new detector
        detector = TrendlinePatternDetector()
        patterns = detector.detect(swings, candle_dicts, candles[-1].close)
        
        return {
            "symbol": symbol,
            "timeframe": timeframe,
            "candle_count": len(candles),
            "swing_count": len(swings),
            "pattern_count": len(patterns),
            "patterns": [
                {
                    "type": p.pattern_type.value,
                    "bias": p.bias,
                    "prior_trend": p.prior_trend,
                    "pattern_role": p.pattern_role,
                    "support_angle": p.support_angle,
                    "resistance_angle": p.resistance_angle,
                    "is_converging": p.is_converging,
                    "compression_ratio": p.compression_ratio,
                    "quality_score": p.quality_score,
                    "pattern_age_bars": p.pattern_age_bars,
                    "apex_index": p.apex_index,
                    "is_active": p.is_active,
                }
                for p in patterns
            ],
        }
        
    except Exception as e:
        print(f"[PriceActionAPI] Trendline patterns error: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

