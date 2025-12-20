"""
Chart Narrator API
Provides step-by-step narrative analysis of chart patterns
"""

from fastapi import APIRouter, Query, HTTPException
from typing import Optional, List, Dict, Any
import sys
import os
import logging

# Add project root to path
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
project_root = os.path.dirname(backend_dir)
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from backend import data_fetcher
from backend.chart.narrator import ChartNarrator, generate_chart_narration
from backend.chart.scanners.macro_swing_scanner import detect_swing_structure
from backend.chart.scanners.momentum_scanner import calculate_momentum
from backend.chart.scanners.volume_scanner import calculate_volume_analysis, VolumeConfig
from backend.chart.scanners.range_scanner import calculate_consolidation_zones
from backend.chart.scanners.phase_scanner import detect_market_phases

logger = logging.getLogger(__name__)

router = APIRouter()


def _convert_chart_data(ohlcv_data: List[Dict]) -> Dict[str, List]:
    """
    Convert OHLCV list format to arrays format used by scanners
    """
    chart_data = {
        "x": [],
        "open": [],
        "high": [],
        "low": [],
        "close": [],
        "volume": []
    }
    
    for item in ohlcv_data:
        try:
            # Handle timestamp
            if isinstance(item.get('timestamp'), str):
                from datetime import datetime
                ts = int(datetime.fromisoformat(item['timestamp'].replace('Z', '+00:00')).timestamp())
            else:
                ts = int(item.get('timestamp', 0))
            
            chart_data["x"].append(ts)
            chart_data["open"].append(float(item["open"]))
            chart_data["high"].append(float(item["high"]))
            chart_data["low"].append(float(item["low"]))
            chart_data["close"].append(float(item["close"]))
            chart_data["volume"].append(float(item.get("volume", 0)))
        except Exception as e:
            logger.warning(f"Error converting candle: {e}")
            continue
    
    return chart_data


@router.get("/api/narrator/analysis")
async def get_narrator_analysis(
    symbol: str = Query("BTCUSDT", description="Trading symbol"),
    timeframe: str = Query("1h", description="Chart timeframe"),
    periods: int = Query(200, description="Number of candles to analyze"),
    max_steps: int = Query(15, description="Maximum number of narration steps"),
    swing_only: bool = Query(True, description="Only narrate swings (BOS/CHoCH)"),
    include_momentum: bool = Query(False, description="Include momentum analysis"),
    include_volume: bool = Query(False, description="Include volume analysis"),
    include_range: bool = Query(False, description="Include range/consolidation analysis"),
    include_phases: bool = Query(False, description="Include phase analysis"),
    visible_start_ts: Optional[int] = Query(None, description="Visible range start timestamp (Unix seconds)"),
    visible_end_ts: Optional[int] = Query(None, description="Visible range end timestamp (Unix seconds)"),
    source: Optional[str] = Query(None, description="Data source")
):
    """
    Get step-by-step narrative analysis of chart patterns
    
    By default, only analyzes swing structure (BOS/CHoCH).
    Enable other analyses via query parameters.
    
    Each step includes highlights to show on the chart.
    Use visible_start/visible_end to filter to viewport only.
    """
    try:
        # Fetch chart data
        ohlcv_data = await data_fetcher.fetch_ohlcv_data(
            symbol=symbol,
            timeframe=timeframe,
            lookback=periods,
            source=source
        )
        
        if not ohlcv_data or len(ohlcv_data) < 20:
            raise HTTPException(
                status_code=400,
                detail="Insufficient data for analysis"
            )
        
        # Convert to scanner format
        chart_data = _convert_chart_data(ohlcv_data)
        
        # Run macro swing detection with BOS/CHoCH
        macro_swings = detect_swing_structure(
            chart_data=chart_data,
            timeframe=timeframe,
            sensitivity_factor=1.0
        )
        
        # Optional: momentum analysis (only if not swing_only)
        momentum_data = None
        if not swing_only and include_momentum:
            try:
                momentum_result = calculate_momentum(
                    data=chart_data,
                    timeframe=timeframe,
                    use_swings=False
                )
                momentum_data = momentum_result.get("momentum", [])
            except Exception as e:
                logger.warning(f"Momentum analysis failed: {e}")
        
        # Optional: volume analysis (only if not swing_only)
        volume_data = None
        if not swing_only and include_volume:
            try:
                volume_config = VolumeConfig(lookback=5)
                volume_data = calculate_volume_analysis(
                    data=chart_data,
                    config=volume_config
                )
            except Exception as e:
                logger.warning(f"Volume analysis failed: {e}")
        
        # Optional: range/consolidation zones (only if not swing_only)
        range_zones = None
        if not swing_only and include_range:
            try:
                range_result = calculate_consolidation_zones(chart_data)
                range_zones = range_result.get("zones", []) if range_result else []
            except Exception as e:
                logger.warning(f"Range analysis failed: {e}")
        
        # Optional: phase detection (only if not swing_only)
        phases = None
        if not swing_only and include_phases:
            try:
                phases = detect_market_phases(chart_data)
            except Exception as e:
                logger.warning(f"Phase detection failed: {e}")
        
        # Generate narrative
        narration = generate_chart_narration(
            chart_data=chart_data,
            macro_swings=macro_swings,
            timeframe=timeframe,
            momentum_data=momentum_data,
            volume_data=volume_data,
            range_zones=range_zones,
            phases=phases,
            max_steps=max_steps,
            swing_only=swing_only,
            visible_start_ts=visible_start_ts,
            visible_end_ts=visible_end_ts
        )
        
        return {
            "symbol": symbol,
            "timeframe": timeframe,
            "candle_count": len(chart_data["x"]),
            "swing_count": len(macro_swings),
            **narration
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Narrator analysis error: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Analysis error: {str(e)}"
        )


@router.post("/api/narrator/analyze-chart")
async def analyze_chart_data(chart_data: Dict[str, Any]):
    """
    Analyze provided chart data and return narrative steps
    
    Body should contain:
    - x: array of timestamps
    - open, high, low, close: price arrays
    - volume: optional volume array
    - timeframe: string (default: "1h")
    - max_steps: int (default: 15)
    """
    try:
        timeframe = chart_data.get("timeframe", "1h")
        max_steps = chart_data.get("max_steps", 15)
        
        # Validate required fields
        required = ["x", "open", "high", "low", "close"]
        for field in required:
            if field not in chart_data or not chart_data[field]:
                raise HTTPException(
                    status_code=400,
                    detail=f"Missing required field: {field}"
                )
        
        # Run swing detection
        macro_swings = detect_swing_structure(
            chart_data=chart_data,
            timeframe=timeframe,
            sensitivity_factor=1.0
        )
        
        # Volume analysis if available
        volume_data = None
        if chart_data.get("volume"):
            try:
                volume_config = VolumeConfig(lookback=5)
                volume_data = calculate_volume_analysis(
                    data=chart_data,
                    config=volume_config
                )
            except Exception:
                pass
        
        # Range detection
        range_zones = None
        try:
            range_result = calculate_consolidation_zones(chart_data)
            range_zones = range_result.get("zones", []) if range_result else []
        except Exception:
            pass
        
        # Generate narrative
        narration = generate_chart_narration(
            chart_data=chart_data,
            macro_swings=macro_swings,
            timeframe=timeframe,
            volume_data=volume_data,
            range_zones=range_zones,
            max_steps=max_steps
        )
        
        return narration
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Chart analysis error: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Analysis error: {str(e)}"
        )
