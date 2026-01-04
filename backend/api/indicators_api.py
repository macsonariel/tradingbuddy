"""
Indicators API
Endpoints for swing detection and phase detection using Python modules
"""

from fastapi import APIRouter, HTTPException, Query
from typing import List, Dict, Optional, Any
from pydantic import BaseModel
import sys
import os
from datetime import datetime

# Add project root to path
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
project_root = os.path.dirname(backend_dir)
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# Import Python scanner modules
from backend.chart.scanners.universal_structure.swing_scanner import detect_swing_structure
# from backend.chart.scanners.evaluation.swing_detection_eval import evaluate_swings_with_quality  # Disabled per user request
from backend.chart.scanners.indicators.momentum_indicator import calculate_momentum
from backend.chart.scanners.indicators.volume_indicator import calculate_volume_analysis, VolumeConfig
from backend.chart.scanners.indicators.volatility_indicator import calculate_volatility_analysis, VolatilityConfig
from backend.chart.scanners.market_analysis import aggregate_market_analysis, MarketAnalysisConfig, print_market_analysis
from backend.chart.indicators.ema_indicator import calculate_double_ema, EMAConfig
from backend.chart.scanners.range_structure.range_scanner import calculate_consolidation_zones, ConsolidationConfig
from backend.chart.concepts.concept_algos.smc_concept import detect_smc_structures
from backend.chart.concepts.concept_algos.supply_demand_concept import detect_supply_demand_zones
from backend.chart.analyzer.universal_market_analyzer import UniversalMarketAnalyzer, AdaptiveTimeframeSelector

router = APIRouter(prefix="/api/indicators", tags=["indicators"])


class ChartDataRequest(BaseModel):
    """Chart data request model"""
    x: List[Any]  # Timestamps
    open: List[float]
    high: List[float]
    low: List[float]
    close: List[float]
    volume: Optional[List[float]] = None


class SwingDetectionRequest(BaseModel):
    """Swing detection request model"""
    chartData: ChartDataRequest
    timeframe: str
    isHigherTF: bool = False  # Deprecated, auto-detected now
    sensitivityFactor: float = 1.0
    # detectMicro flag removed; micro swing detection deprecated


class MomentumDetectionRequest(BaseModel):
    """Momentum detection request model"""
    chartData: ChartDataRequest
    timeframe: str = "1h"  # Timeframe for adaptive parameters
    lookback: Optional[int] = None  # None = use adaptive lookback
    min_score: float = 0.3  # Minimum score to highlight
    detect_divergences: bool = False  # Whether to detect momentum divergences


class VolumeDetectionRequest(BaseModel):
    """Volume detection request model"""
    chartData: ChartDataRequest
    lookback: int = 5
    volume_threshold: Optional[float] = None
    neutral_threshold: Optional[float] = None
    use_adaptive_thresholds: bool = True
    use_percentile_thresholds: bool = False
    min_score: float = 0.3  # Minimum score to highlight
    min_volume_ratio: float = 1.2  # Minimum volume ratio to average (e.g., 1.2 = 20% above average)


class EMADetectionRequest(BaseModel):
    """EMA indicator request model"""
    chartData: ChartDataRequest
    length1: int = 25  # First EMA length
    length2: int = 30  # Second EMA length (applied to first EMA)
    source: str = "close"  # Source for first EMA
    offset1: int = 0  # Offset for first EMA
    offset2: int = 0  # Offset for second EMA


class ConsolidationZonesRequest(BaseModel):
    """Consolidation zones request model"""
    chartData: ChartDataRequest
    loopback_period: int = 10  # Period to look back for highest/lowest bars
    min_consolidation_length: int = 5  # Minimum bars for a consolidation zone
    max_bars_back: int = 1100  # Maximum bars to look back


class VolatilityDetectionRequest(BaseModel):
    """Volatility detection request model"""
    chartData: ChartDataRequest
    vol_window: int = 20  # Window for realized volatility calculation
    atr_window: int = 14  # Window for ATR calculation
    regime_window: int = 100  # Window for baseline volatility calculation
    compression_threshold: float = 0.6  # Threshold for compression detection
    expansion_threshold: float = 1.4  # Threshold for expansion detection
    annualization_factor: float = 252.0  # Trading days per year


class SMCStructuresRequest(BaseModel):
    """SMC (Structure + FVG) request model"""
    chartData: ChartDataRequest
    timeframe: str = "1h"
    sensitivityFactor: float = 1.0
    fvgHistoryNbr: int = 5
    reduceMitigated: bool = False


class SupplyDemandConceptRequest(BaseModel):
    """Supply/Demand (Order Block) concept request model"""

    chartData: ChartDataRequest
    timeframe: str = "1h"
    swingLength: int = 10
    maxAtrMult: float = 3.5
    maxZones: int = 30
    endMethod: str = "Wick"


@router.post("/swing-detection")
async def detect_swings(request: SwingDetectionRequest):
    """
    Detect swing structure from chart data
    
    Args:
        request: SwingDetectionRequest with chartData, timeframe, isHigherTF, sensitivityFactor
    
    Returns:
        Array of swing objects with type, index, price, timestamp, structure, bos, choch, etc.
    """
    try:
        # Convert request to dictionary format expected by Python module
        chart_data = {
            "x": request.chartData.x,
            "open": request.chartData.open,
            "high": request.chartData.high,
            "low": request.chartData.low,
            "close": request.chartData.close,
            "volume": request.chartData.volume or []
        }
        
        # Call Python swing detection
        swings = detect_swing_structure(
            chart_data=chart_data,
            timeframe=request.timeframe,
            sensitivity_factor=request.sensitivityFactor,
            is_higher_tf=request.isHigherTF
        )
        
        # Convert Python datetime objects to unix timestamps and add IDs
        # Also ensure all values are JSON serializable
        result = []
        for swing in swings:
            swing_dict = {}
            
            # Process timestamp first to get unix timestamp for ID
            ts_value = swing.get("timestamp")
            unix_ts = None
            
            if ts_value is not None:
                try:
                    if isinstance(ts_value, datetime):
                        unix_ts = int(ts_value.timestamp())
                    elif isinstance(ts_value, (int, float)):
                        unix_ts = int(ts_value)
                    else:
                        unix_ts = int(datetime.fromisoformat(str(ts_value).replace('Z', '+00:00')).timestamp())
                except Exception:
                    unix_ts = None
            
            # Generate ID: TF_[H|L]_timestamp
            tf_key = (request.timeframe or "").upper()
            type_letter = (swing.get("type", "X")[0].upper() if swing.get("type") else "X")
            id_ts = unix_ts if unix_ts is not None else swing.get("index", -1)
            swing_id = f"{tf_key}_{type_letter}_{id_ts}"
            
            # Build result dict with only requested fields
            swing_dict["id"] = swing_id
            swing_dict["type"] = swing.get("type")
            swing_dict["index"] = swing.get("index")
            swing_dict["price"] = swing.get("price")
            swing_dict["timestamp"] = unix_ts
            swing_dict["lookback"] = swing.get("lookback")
            swing_dict["pivot_index"] = swing.get("pivot_index")
            swing_dict["structure"] = swing.get("structure")
            
            result.append(swing_dict)
        
        return result
    except Exception as e:
        import traceback
        error_traceback = traceback.format_exc()
        print(f"Swing detection error traceback:\n{error_traceback}")
        raise HTTPException(status_code=500, detail=str(e))


class BulkSwingExportRequest(BaseModel):
    """Bulk swing export model: mapping timeframe -> list of swings"""
    swings: Dict[str, List[Dict[str, Any]]]


@router.post("/export-swings")
async def export_swings(request: BulkSwingExportRequest):
    """Accepts a mapping of timeframe keys to swing arrays and returns it.

    Previously this endpoint wrote the payload to
    `backend/chart/json/scanners/swing_data.json`. It now returns the
    normalized swings mapping in the response and does no file I/O.
    """
    try:
        # Normalize timestamps to integers where possible and keep payload
        swings_out = {k: v for k, v in request.swings.items()}

        # Return the payload directly (no file write)
        return {"status": "ok", "count": sum(len(v) for v in swings_out.values()), "swings": swings_out}
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))








@router.post("/smc-structures")
async def detect_smc(request: SMCStructuresRequest):
    """
    Detect SMC structures (swing structure + BOS/CHOCH + FVG zones)
    from chart data using the dedicated SMC scanner module.

    Returns a dict with:
        {
            "swings":   [...],  # swing dicts with BOS/CHOCH etc.
            "fvgZones": [...]   # FVG zones (indices & prices)
        }
    """
    try:
        # Normalize chart data format for Python module
        chart_data = {
            "x": request.chartData.x,
            "open": request.chartData.open,
            "high": request.chartData.high,
            "low": request.chartData.low,
            "close": request.chartData.close,
            "volume": request.chartData.volume or [],
        }

        smc_result = detect_smc_structures(
            chart_data=chart_data,
            timeframe=request.timeframe,
            sensitivity_factor=request.sensitivityFactor,
            fvg_history_nbr=request.fvgHistoryNbr,
            reduce_mitigated=request.reduceMitigated,
        )

        # New standalone SMC engine returns "structures" + "fvg_zones"
        structures = smc_result.get("structures", [])
        fvg_zones = smc_result.get("fvg_zones", [])

        # For compatibility with the JS client, expose SMC "structures"
        # under the name "swings" even though they are structure lines,
        # not individual zig-zag swing points.
        swings_out: List[Dict[str, Any]] = []
        for s in structures:
            swings_out.append(s)

        return {"swings": swings_out, "fvgZones": fvg_zones}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"SMC structures error: {str(e)}")


@router.post("/supply-demand-concept")
async def detect_supply_demand_concept(request: SupplyDemandConceptRequest):
    """
    Detect supply/demand (order block) zones from chart data using the
    dedicated supply_demand_concept scanner module.

    Returns a dict with:
        {
            "timeframe": "1h",
            "zones": [ { ... }, ... ]
        }
    """
    try:
        chart_data = {
            "x": request.chartData.x,
            "open": request.chartData.open,
            "high": request.chartData.high,
            "low": request.chartData.low,
            "close": request.chartData.close,
            "volume": request.chartData.volume or [],
        }

        result = detect_supply_demand_zones(
            chart_data=chart_data,
            timeframe=request.timeframe,
            swing_length=request.swingLength,
            max_atr_mult=request.maxAtrMult,
            max_zones=request.maxZones,
            end_method=request.endMethod,
        )

        return result

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Supply/Demand concept error: {str(e)}")


@router.post("/swing-evaluation")
async def evaluate_swings(request: SwingDetectionRequest):
    """
    Detect swings with quality scores and price ranges using ATR
    
    Args:
        request: SwingDetectionRequest with chartData, timeframe, isHigherTF, sensitivityFactor
    
    Returns:
        Array of swing objects with type, index, price, timestamp, structure, bos, choch,
        quality score, and priceRange (min/max based on ATR * 0.25)
    """
    try:
        # Convert request to dictionary format expected by Python module
        chart_data = {
            "x": request.chartData.x,
            "open": request.chartData.open,
            "high": request.chartData.high,
            "low": request.chartData.low,
            "close": request.chartData.close,
            "volume": request.chartData.volume or []
        }
        
        # Call Python swing detection (using simple detection instead of evaluation)
        # Note: evaluate_swings_with_quality is disabled per user request
        swings = detect_swing_structure(
            chart_data=chart_data,
            timeframe=request.timeframe,
            sensitivity_factor=request.sensitivityFactor
        )
        
        # Convert Python datetime objects to ISO strings if needed
        # Also ensure all values are JSON serializable
        result = []
        for swing in swings:
            swing_dict = {}
            for key, value in swing.items():
                if key == "timestamp":
                    # Convert datetime to ISO string if it's a datetime object
                    if isinstance(value, datetime):
                        swing_dict[key] = value.isoformat()
                    else:
                        swing_dict[key] = value
                elif key == "candle":
                    # Skip candle object (not needed in response)
                    continue
                else:
                    swing_dict[key] = value
            result.append(swing_dict)
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Swing evaluation error: {str(e)}")





@router.post("/momentum-detection")
async def detect_momentum(request: MomentumDetectionRequest):
    """
    Detect momentum from candlestick data
    
    Args:
        request: MomentumDetectionRequest with chartData and options
    
    Returns:
        Array of momentum objects with index, direction, score, normalizedMomentum, etc.
    """
    try:
        # Convert request to dictionary format
        chart_data = {
            "x": request.chartData.x,
            "open": request.chartData.open,
            "high": request.chartData.high,
            "low": request.chartData.low,
            "close": request.chartData.close,
            "volume": request.chartData.volume or []
        }
        
        # Call Python momentum detection with new v2 API
        momentum_result = calculate_momentum(
            data=chart_data,
            timeframe=request.timeframe,
            lookback=request.lookback,
            use_swings=False,  # Use candlestick data
            chart_data=None,  # Not needed for candle mode
            detect_divergences=request.detect_divergences
        )
        
        # Extract momentum array from result
        momentum_results = momentum_result.get("momentum", [])
        
        # Filter by minimum score if specified
        if request.min_score > 0:
            momentum_results = [
                m for m in momentum_results 
                if m.get("score", 0.0) >= request.min_score
            ]
        
        # Ensure all values are JSON serializable
        result = []
        for momentum in momentum_results:
            momentum_dict = {}
            for key, value in momentum.items():
                if key == "timestamp":
                    if isinstance(value, datetime):
                        momentum_dict[key] = value.isoformat()
                    else:
                        momentum_dict[key] = value
                else:
                    momentum_dict[key] = value
            result.append(momentum_dict)
        
        return result
        
    except Exception as e:
        import traceback
        error_traceback = traceback.format_exc()
        print(f"Momentum detection error traceback:\n{error_traceback}")
        raise HTTPException(status_code=500, detail=f"Momentum detection error: {str(e)}")


@router.post("/volume-detection")
async def detect_volume(request: VolumeDetectionRequest):
    """
    Detect volume patterns from candlestick data
    
    Args:
        request: VolumeDetectionRequest with chartData and options
    
    Returns:
        Array of volume objects with index, direction, score, volumeRatio, etc.
    """
    try:
        # Convert request to dictionary format
        chart_data = {
            "x": request.chartData.x,
            "open": request.chartData.open,
            "high": request.chartData.high,
            "low": request.chartData.low,
            "close": request.chartData.close,
            "volume": request.chartData.volume or []
        }
        
        # Create volume config
        volume_config = VolumeConfig(
            lookback=request.lookback,
            volume_threshold=request.volume_threshold,
            neutral_threshold=request.neutral_threshold,
            use_adaptive_thresholds=request.use_adaptive_thresholds,
            use_percentile_thresholds=request.use_percentile_thresholds,
            verbose=False
        )
        
        # Call Python volume detection
        volume_results = calculate_volume_analysis(
            chart_data,
            config=volume_config
        )
        
        # Filter by minimum score and volume ratio if specified
        filtered_results = []
        for volume in volume_results:
            score = volume.get("score", 0.0)
            volume_ratio = volume.get("volumeRatio", 0.0)
            
            if score >= request.min_score and volume_ratio >= request.min_volume_ratio:
                filtered_results.append(volume)
        
        # Ensure all values are JSON serializable
        result = []
        for volume in filtered_results:
            volume_dict = {}
            for key, value in volume.items():
                if key == "timestamp":
                    if isinstance(value, datetime):
                        volume_dict[key] = value.isoformat()
                    else:
                        volume_dict[key] = value
                else:
                    volume_dict[key] = value
            result.append(volume_dict)
        
        return result
        
    except Exception as e:
        import traceback
        error_traceback = traceback.format_exc()
        print(f"Volume detection error traceback:\n{error_traceback}")
        raise HTTPException(status_code=500, detail=f"Volume detection error: {str(e)}")


@router.post("/ema")
async def calculate_ema(request: EMADetectionRequest):
    """
    Calculate double EMA indicator
    
    Args:
        request: EMADetectionRequest with chartData and EMA configuration
    
    Returns:
        Dictionary with 'ema1' and 'ema2' arrays, plus config metadata
    """
    try:
        # Convert request to dictionary format
        chart_data = {
            "x": request.chartData.x,
            "open": request.chartData.open,
            "high": request.chartData.high,
            "low": request.chartData.low,
            "close": request.chartData.close,
            "volume": request.chartData.volume or []
        }
        
        # Create EMA config
        config = EMAConfig(
            length1=request.length1,
            length2=request.length2,
            source=request.source,
            offset1=request.offset1,
            offset2=request.offset2
        )
        
        # Call Python EMA calculation
        ema_results = calculate_double_ema(chart_data, config)
        
        # Ensure all values are JSON serializable (handle None values)
        result = {
            "ema1": [v if v is not None else None for v in ema_results["ema1"]],
            "ema2": [v if v is not None else None for v in ema_results["ema2"]],
            "config": ema_results["config"]
        }
        
        return result
        
    except Exception as e:
        import traceback
        error_traceback = traceback.format_exc()
        print(f"EMA calculation error traceback:\n{error_traceback}")
        raise HTTPException(status_code=500, detail=f"EMA calculation error: {str(e)}")


@router.post("/consolidation-zones")
async def calculate_consolidation_zones_endpoint(request: ConsolidationZonesRequest):
    """
    Calculate consolidation zones from chart data
    
    Args:
        request: ConsolidationZonesRequest with chartData and configuration
    
    Returns:
        Dictionary with 'zones' array and 'config' metadata
    """
    try:
        # Convert request to dictionary format
        chart_data = {
            "x": request.chartData.x,
            "open": request.chartData.open,
            "high": request.chartData.high,
            "low": request.chartData.low,
            "close": request.chartData.close,
            "volume": request.chartData.volume or []
        }
        
        # Create config
        config = ConsolidationConfig(
            loopback_period=request.loopback_period,
            min_consolidation_length=request.min_consolidation_length,
            max_bars_back=request.max_bars_back
        )
        
        # Call Python consolidation zones calculation
        zones_result = calculate_consolidation_zones(chart_data, config)
        
        return zones_result
        
    except Exception as e:
        import traceback
        error_traceback = traceback.format_exc()
        print(f"Consolidation zones calculation error traceback:\n{error_traceback}")
        raise HTTPException(status_code=500, detail=f"Consolidation zones calculation error: {str(e)}")


@router.post("/volatility-detection")
async def detect_volatility(request: VolatilityDetectionRequest):
    """
    Calculate volatility analysis
    
    Args:
        request: VolatilityDetectionRequest with chartData and volatility configuration
    
    Returns:
        List of VolatilityResult objects with volatility metrics for each candle
    """
    try:
        # Convert request to dictionary format
        chart_data = {
            "x": request.chartData.x,
            "open": request.chartData.open,
            "high": request.chartData.high,
            "low": request.chartData.low,
            "close": request.chartData.close,
            "volume": request.chartData.volume or []
        }
        
        # Create volatility config
        config = VolatilityConfig(
            vol_window=request.vol_window,
            atr_window=request.atr_window,
            regime_window=request.regime_window,
            compression_threshold=request.compression_threshold,
            expansion_threshold=request.expansion_threshold,
            annualization_factor=request.annualization_factor,
            verbose=False
        )
        
        # Call Python volatility calculation
        volatility_results = calculate_volatility_analysis(chart_data, config)
        
        # Convert results to JSON-serializable format
        result = []
        for vol_result in volatility_results:
            result.append({
                "index": vol_result.get("index"),
                "logReturn": vol_result.get("logReturn"),
                "realizedVol": vol_result.get("realizedVol"),
                "atr": vol_result.get("atr"),
                "atrPct": vol_result.get("atrPct"),
                "volRatio": vol_result.get("volRatio"),
                "volRegime": vol_result.get("volRegime"),
                "volCompression": vol_result.get("volCompression", False),
                "volExpansion": vol_result.get("volExpansion", False),
                "volatilityBreakout": vol_result.get("volatilityBreakout", False),
                "timestamp": vol_result.get("timestamp")
            })
        
        return result
        
    except Exception as e:
        import traceback
        error_traceback = traceback.format_exc()
        print(f"Volatility detection error traceback:\n{error_traceback}")
        raise HTTPException(status_code=500, detail=f"Volatility detection error: {str(e)}")


class MarketAnalysisRequest(BaseModel):
    """Market analysis request model"""
    chartData: ChartDataRequest
    timeframe: str = "1h"
    momentum_lookback: int = 5
    volatility_vol_window: int = 20
    volatility_atr_window: int = 14
    volatility_regime_window: int = 100
    volume_lookback: int = 5
    volume_average_period: int = 20
    output_format: str = "json"  # "json", "detailed", "summary"


class PhaseAnalyzerConfigRequest(BaseModel):
    """Phase analyzer configuration - simplified for 3 phases: UPTREND, DOWNTREND, RANGING"""
    lookback_window: int = 8
    swing_lookback_window: int = 12
    min_events_for_primary: int = 2
    uptrend_bos_ratio: float = 0.50
    downtrend_bos_ratio: float = 0.50
    ranging_choch_threshold: float = 0.25
    swing_uptrend_ratio: float = 0.50
    swing_downtrend_ratio: float = 0.50
    confidence_threshold: float = 0.50
    use_volume_confirmation: bool = True
    use_momentum_confirmation: bool = True
    volume_spike_threshold: float = 2.0
    enable_immediate_volume_trigger: bool = True
    immediate_momentum_confirmation: float = 0.70


class UniversalMarketAnalysisRequest(BaseModel):
    """
    Universal market analysis request model (multi-timeframe, adapter around UniversalMarketAnalyzer)

    Recommended lookback periods by timeframe:
    - 1m/5m: 100-200 candles (1-2 hours)
    - 15m/30m: 100-150 candles (1-3 days)
    - 1h: 100-200 candles (4-8 days)
    - 4h: 100-150 candles (16-25 days)
    - 1d: 50-100 candles (2-3 months)

    Using too many candles can cause recent trends to be diluted by old data.
    """
    symbol: str = "BTCUSDT"
    current_timeframe: str = "1h"
    periods: int = 150  # Reduced from 500 - better balance of history vs recency
    source: Optional[str] = None  # Data source hint for data_fetcher (binance, yahoo, dummy, etc.)
    phase_config: Optional[PhaseAnalyzerConfigRequest] = None  # Optional phase analyzer config
    visible_start_timestamp: Optional[float] = None  # Start timestamp of visible chart area (ms)
    visible_end_timestamp: Optional[float] = None  # End timestamp of visible chart area (ms)


@router.post("/market-analysis")
async def market_analysis_endpoint(request: MarketAnalysisRequest):
    """
    Aggregate market analysis from all detection algorithms
    
    Combines:
    - Momentum Detection
    - Swing Detection
    - Volatility Detection
    - Volume Detection
    
    Returns AI-ready aggregated market analysis
    
    Args:
        request: MarketAnalysisRequest with chartData and configuration
    
    Returns:
        Dictionary with aggregated market analysis in AI-ready format
    """
    try:
        # Convert request to dictionary format expected by Python module
        chart_data = {
            "x": request.chartData.x,
            "open": request.chartData.open,
            "high": request.chartData.high,
            "low": request.chartData.low,
            "close": request.chartData.close,
            "volume": request.chartData.volume if request.chartData.volume else []
        }
        
        # Create config from request
        config = MarketAnalysisConfig(
            timeframe=request.timeframe,
            events_recent_threshold=request.events_recent_threshold,
            events_use_volume_for_range_confidence=request.events_use_volume_for_range_confidence,
            key_levels_consolidation_distance_pct=request.key_levels_consolidation_distance_pct,
            key_levels_invalidate_broken_levels=request.key_levels_invalidate_broken_levels,
            key_levels_respect_bounce_bars=request.key_levels_respect_bounce_bars,
            key_levels_respect_min_bounce_pct=request.key_levels_respect_min_bounce_pct,
            key_levels_strength_decay_enabled=request.key_levels_strength_decay_enabled,
            key_levels_strength_decay_period=request.key_levels_strength_decay_period,
            key_levels_strength_decay_rate=request.key_levels_strength_decay_rate,
            key_levels_min_strength_threshold=request.key_levels_min_strength_threshold,
            momentum_lookback=request.momentum_lookback,
            volatility_vol_window=request.volatility_vol_window,
            volatility_atr_window=request.volatility_atr_window,
            volatility_regime_window=request.volatility_regime_window,
            volume_lookback=request.volume_lookback,
            volume_average_period=request.volume_average_period
        )
        
        # Call Python market analysis aggregator
        result = aggregate_market_analysis(chart_data, config)
        
        # Print to console if requested
        if request.output_format in ["detailed", "summary"]:
            print_market_analysis(result, format=request.output_format)
        
        return result
        
    except Exception as e:
        import traceback
        error_traceback = traceback.format_exc()
        print(f"Market analysis error traceback:\n{error_traceback}")
        raise HTTPException(status_code=500, detail=f"Market analysis error: {str(e)}")


@router.post("/universal-market-analysis")
async def universal_market_analysis_endpoint(request: UniversalMarketAnalysisRequest):
    """
    Run the Universal Market Analyzer (multi-timeframe market analysis).

    This endpoint:
    - Selects relevant higher/lower timeframes based on the current timeframe
    - Fetches OHLCV data for each relevant timeframe
    - Runs UniversalMarketAnalyzer.analyze
    - Returns the complete MarketAnalysis as JSON
    """
    try:
        from backend.chart import chart_data_fetcher

        # Always analyze all timeframes for consistent display in the timeframes table
        # User wants to see: 1W, 1D, 4h, 1h, 30m, 15m, 5m
        all_timeframes = ['1w', '1d', '4h', '1h', '30m', '15m', '5m']

        # Also get relevant timeframes for HTF bias and LTF confirmation calculations
        selector = AdaptiveTimeframeSelector()
        selection = selector.select_relevant_timeframes(
            request.current_timeframe,
            include_reasoning=True,
        )

        # Combine: use all_timeframes for analysis, but keep selection for HTF/LTF logic
        timeframes = all_timeframes
        chart_data_by_timeframe: Dict[str, Dict[str, Any]] = {}

        # Fetch OHLCV data for each timeframe
        for tf in timeframes:
            ohlcv = await chart_data_fetcher.fetch_ohlcv_data(
                symbol=request.symbol,
                timeframe=tf,
                lookback=request.periods,
                source=request.source,
            )

            # Convert to chart_data dict expected by scanners / UMA
            chart_data_by_timeframe[tf] = {
                "x": [candle["timestamp"] for candle in ohlcv],
                "open": [float(candle["open"]) for candle in ohlcv],
                "high": [float(candle["high"]) for candle in ohlcv],
                "low": [float(candle["low"]) for candle in ohlcv],
                "close": [float(candle["close"]) for candle in ohlcv],
                "volume": [float(candle.get("volume", 0.0)) for candle in ohlcv],
            }

        analyzer = UniversalMarketAnalyzer()
        analysis = analyzer.analyze(
            chart_data_by_timeframe=chart_data_by_timeframe,
            current_timeframe=request.current_timeframe,
            symbol=request.symbol,
            verbose=False,
            print_summary=False,
        )

        # Return serializable dict
        return analysis.to_dict()

    except Exception as e:
        import traceback

        error_traceback = traceback.format_exc()
        print(f"Universal market analysis error traceback:\n{error_traceback}")
        raise HTTPException(
            status_code=500,
            detail=f"Universal market analysis error: {str(e)}",
        )


@router.post("/smc-analysis")
async def smc_market_analysis(request: UniversalMarketAnalysisRequest):
    """
    Perform SMC (Smart Money Concepts) analysis across multiple timeframes.

    Returns dual-perspective analysis (macro/micro) for SMC structures, FVG zones,
    and market character assessment.

    Args:
        request: UniversalMarketAnalysisRequest with symbol, current_timeframe, periods, source

    Returns:
        Dictionary with SMC analysis for all timeframes including:
        - macro_structure_direction, macro_structure_quality
        - micro_structure_direction, micro_structure_quality
        - macro/micro BOS and CHoCH counts
        - macro/micro bullish and bearish structure counts
        - FVG zone counts (total and active)
        - market_character (Trending-Bullish, Trending-Bearish, Ranging, Choppy, Neutral)
    """
    try:
        from backend.chart.analyzer.concept.smc_analyzer import SMCAnalyzer
        from backend.chart import chart_data_fetcher

        # Use adaptive timeframe selection
        timeframe_selector = AdaptiveTimeframeSelector()
        selection = timeframe_selector.select_timeframes(
            request.current_timeframe,
            include_reasoning=True,
        )

        # Timeframes to load data for (HTF + current + LTF)
        timeframes = selection.get("all", [request.current_timeframe])
        chart_data_by_timeframe: Dict[str, Dict[str, Any]] = {}

        # Fetch OHLCV data for each timeframe
        for tf in timeframes:
            ohlcv = await chart_data_fetcher.fetch_ohlcv_data(
                symbol=request.symbol,
                timeframe=tf,
                lookback=request.periods,
                source=request.source,
            )

            # Convert to chart_data dict expected by SMC analyzer
            chart_data_by_timeframe[tf] = {
                "x": [candle["timestamp"] for candle in ohlcv],
                "open": [float(candle["open"]) for candle in ohlcv],
                "high": [float(candle["high"]) for candle in ohlcv],
                "low": [float(candle["low"]) for candle in ohlcv],
                "close": [float(candle["close"]) for candle in ohlcv],
                "volume": [float(candle.get("volume", 0.0)) for candle in ohlcv],
            }

        analyzer = SMCAnalyzer()
        analysis = analyzer.analyze_multi_timeframe(
            chart_data_by_timeframe=chart_data_by_timeframe,
            current_timeframe=request.current_timeframe,
            symbol=request.symbol,
        )

        # Return serializable dict
        return analysis.to_dict()

    except Exception as e:
        import traceback

        error_traceback = traceback.format_exc()
        print(f"SMC analysis error traceback:\n{error_traceback}")
        raise HTTPException(
            status_code=500,
            detail=f"SMC analysis error: {str(e)}",
        )


@router.post("/fast-structure-pipeline")
async def fast_structure_pipeline_endpoint(request: UniversalMarketAnalysisRequest):
    """
    Fast structure pipeline - analyzes current TF + essential HTFs for speed.
    Use this for initial chart load and timeframe switching.
    """
    try:
        from backend.chart import chart_data_fetcher
        from backend.chart.scanners.universal_structure.swing_scanner import detect_swing_structure
        from backend.chart.scanners.universal_structure.swing_resolver import SwingResolver, SwingResolverConfig, classify_swings_internal_external
        from backend.chart.scanners.universal_structure.phase_analyzer import PhaseAnalyzer, PhaseAnalyzerConfig
        from backend.chart.scanners.key_levels_structure.key_levels_resolver import get_key_levels_as_dict
        from backend.chart.scanners.analyzer_template import UniversalMarketStructure
        from backend.chart.scanners.universal_structure import get_htf_for_timeframe, HTF_PHASE_DISPLAY_MAP
        
        current_tf = request.current_timeframe or '1h'
        
        # OPTIMIZED: Only fetch current TF + 2 HTFs + 1 LTF for context (max 4 timeframes)
        # This is much faster than fetching all 10 timeframes
        htf1 = get_htf_for_timeframe(current_tf)
        htf2 = get_htf_for_timeframe(htf1) if htf1 else None
        htf_phase = HTF_PHASE_DISPLAY_MAP.get(current_tf)  # For phase display
        
        # Build minimal set of timeframes needed
        tf_order = ['1m', '5m', '15m', '30m', '1h', '4h', '1d', '1w', '1M', '3M']
        current_idx = tf_order.index(current_tf) if current_tf in tf_order else 4
        ltf = tf_order[current_idx - 1] if current_idx > 0 else None
        
        essential_tfs = set([current_tf])
        if htf1: essential_tfs.add(htf1)
        if htf2: essential_tfs.add(htf2)
        if htf_phase: essential_tfs.add(htf_phase)
        if ltf: essential_tfs.add(ltf)
        
        # Lookback periods per timeframe
        timeframe_lookbacks = {
            '1m': 200, '5m': 300, '15m': 400, '30m': 400,
            '1h': 500, '4h': 400, '1d': 300, '1w': 200,
            '1M': 100, '3M': 50
        }
        
        timeframe_config = {}
        for tf in essential_tfs:
            timeframe_config[tf] = min(request.periods or timeframe_lookbacks.get(tf, 300), timeframe_lookbacks.get(tf, 300))
        
        swings_by_tf = {}
        chart_data_by_tf = {}
        
        # Fetch data in parallel using asyncio.gather
        import asyncio
        
        async def fetch_tf_data(tf, lookback):
            ohlcv = await chart_data_fetcher.fetch_ohlcv_data(
                symbol=request.symbol,
                timeframe=tf,
                lookback=lookback,
                source=request.source,
            )
            return tf, ohlcv
        
        tasks = [fetch_tf_data(tf, lookback) for tf, lookback in timeframe_config.items()]
        results = await asyncio.gather(*tasks)
        
        for tf, ohlcv in results:
            chart_data = {
                "x": [candle["timestamp"] for candle in ohlcv],
                "open": [float(candle["open"]) for candle in ohlcv],
                "high": [float(candle["high"]) for candle in ohlcv],
                "low": [float(candle["low"]) for candle in ohlcv],
                "close": [float(candle["close"]) for candle in ohlcv],
                "volume": [float(candle.get("volume", 0.0)) for candle in ohlcv],
            }
            chart_data_by_tf[tf] = chart_data
            swings = detect_swing_structure(chart_data, tf, sensitivity_factor=1.0)
            swings_by_tf[tf] = swings
        
        # Volume and volatility only for current TF
        volume_by_tf = {}
        volatility_by_tf = {}
        
        if current_tf in chart_data_by_tf:
            chart_data = chart_data_by_tf[current_tf]
            volume_results = calculate_volume_analysis(chart_data)
            volume_by_tf[current_tf] = volume_results[-20:] if len(volume_results) >= 20 else volume_results
            volatility_results = calculate_volatility_analysis(chart_data)
            volatility_by_tf[current_tf] = volatility_results[-20:] if len(volatility_results) >= 20 else volatility_results
        
        # Classify swings
        for tf, swings in swings_by_tf.items():
            htf_ref = get_htf_for_timeframe(tf)
            htf_swings = swings_by_tf.get(htf_ref, []) if htf_ref else []
            classified_swings = classify_swings_internal_external(
                swings=swings, htf_swings=htf_swings, timeframe=tf,
                price_tolerance_pct=0.5, chart_data=chart_data_by_tf.get(tf), use_horizontal_scan=True
            )
            swings_by_tf[tf] = classified_swings
        
        # Normalize swing timestamps to numeric (Unix ms) to avoid string/float comparisons
        for tf, swings in swings_by_tf.items():
            for s in swings:
                ts_val = s.get("timestamp")
                if ts_val is None:
                    continue
                # If already numeric, keep as-is
                if isinstance(ts_val, (int, float)):
                    continue
                # Try ISO format -> datetime
                try:
                    if isinstance(ts_val, str):
                        dt = datetime.fromisoformat(ts_val.replace('Z', '+00:00'))
                        s["timestamp"] = int(dt.timestamp() * 1000)
                        continue
                except Exception:
                    pass
                # Fall back to numeric conversion if possible
                try:
                    s["timestamp"] = int(float(ts_val))
                except Exception:
                    s["timestamp"] = 0

        # Filter swings to visible range if specified (for current timeframe only)
        visible_start = request.visible_start_timestamp
        visible_end = request.visible_end_timestamp

        if visible_start is not None and visible_end is not None:
            # Filter current TF swings to visible range
            if current_tf in swings_by_tf:
                swings_by_tf[current_tf] = [
                    s for s in swings_by_tf[current_tf]
                    if float(s.get("timestamp", 0)) >= float(visible_start) and float(s.get("timestamp", 0)) <= float(visible_end)
                ]
        
        # Event detection
        swing_resolver = SwingResolver(SwingResolverConfig(detect_bos=True, detect_choch=True, verbose=False))
        for tf, swings in swings_by_tf.items():
            if len(swings) >= 10:
                chunk_size = max(5, len(swings) // 5)
                for i in range(chunk_size, len(swings) + 1, chunk_size):
                    swing_resolver.process_scan({tf: swings[:i]}, chart_data_by_tf={tf: chart_data_by_tf.get(tf, {})})
                swing_resolver.process_scan({tf: swings}, chart_data_by_tf={tf: chart_data_by_tf.get(tf, {})})
            elif len(swings) >= 3:
                # Even with few swings, try to detect events
                swing_resolver.process_scan({tf: swings}, chart_data_by_tf={tf: chart_data_by_tf.get(tf, {})})
        events = swing_resolver.all_events
        
        # Phase analysis - pass swings and chart data for volume-momentum detection
        # Use custom config from request if provided
        if request.phase_config:
            phase_cfg = PhaseAnalyzerConfig(
                lookback_window=request.phase_config.lookback_window,
                swing_lookback_window=request.phase_config.swing_lookback_window,
                min_events_for_primary=request.phase_config.min_events_for_primary,
                uptrend_bos_ratio=request.phase_config.uptrend_bos_ratio,
                downtrend_bos_ratio=request.phase_config.downtrend_bos_ratio,
                ranging_choch_threshold=request.phase_config.ranging_choch_threshold,
                swing_uptrend_ratio=request.phase_config.swing_uptrend_ratio,
                swing_downtrend_ratio=request.phase_config.swing_downtrend_ratio,
                confidence_threshold=request.phase_config.confidence_threshold,
                use_volume_confirmation=request.phase_config.use_volume_confirmation,
                use_momentum_confirmation=request.phase_config.use_momentum_confirmation,
                volume_spike_threshold=request.phase_config.volume_spike_threshold
            )
        else:
            # Use default PhaseAnalyzerConfig - simplified for 3 phases
            phase_cfg = PhaseAnalyzerConfig()
        
        phase_analyzer = PhaseAnalyzer(phase_cfg)
        phases_by_tf = phase_analyzer.analyze(events, swings_by_tf=swings_by_tf, chart_data_by_tf=chart_data_by_tf)
        
        # Key levels
        key_levels_by_tf = {}
        for tf, swings in swings_by_tf.items():
            key_levels_by_tf[tf] = get_key_levels_as_dict(swings, chart_data_by_tf.get(tf))
        
        # Build market structure - NOTE: constructor is (timeframe, symbol)
        current_price = chart_data_by_tf.get(current_tf, {}).get("close", [0])[-1] if chart_data_by_tf.get(current_tf, {}).get("close") else 0
        market_model = UniversalMarketStructure(current_tf, request.symbol)
        market_model.load_swings(swings_by_tf)
        
        # Convert events to dicts for load_events
        events_as_dicts = [
            {"id": e.id, "type": e.type, "direction": e.direction, "timeframe": e.tf,
             "timestamp": e.timestamp, "new_price": e.new_price,
             "trigger_swing_id": getattr(e, "trigger_swing_id", None),
             "trigger_price": getattr(e, "trigger_price", None),
             "broken_swing_id": getattr(e, "broken_swing_id", None),
             "broken_price": getattr(e, "broken_price", None)}
            for e in events
        ]
        market_model.load_events(events_as_dicts)
        
        phases_dicts = {}
        for tf, phase_list in phases_by_tf.items():
            last_ts = chart_data_by_tf[tf]["x"][-1] if tf in chart_data_by_tf and chart_data_by_tf[tf].get("x") else None
            phases_dicts[tf] = [{
                "id": f"phase_{tf}_{i}", "phase": getattr(p.phase, "value", str(p.phase)),
                "label": getattr(getattr(p, "phase", None), "value", str(getattr(p, "phase", ""))),
                "confidence": p.confidence, "start_timestamp": p.start_timestamp,
                "end_timestamp": p.end_timestamp if p.end_timestamp is not None else last_ts,
                "bos_count": getattr(p, "bos_count", 0), "choch_count": getattr(p, "choch_count", 0),
                "bullish_events": p.bullish_events, "bearish_events": p.bearish_events,
                "is_active": getattr(p, "is_active", False)
            } for i, p in enumerate(phase_list)]
        market_model.load_phases(phases_dicts)
        market_model.load_key_levels(key_levels_by_tf)
        market_model.build_context(current_price)
        market_summary = market_model.generate_summary()
        detailed_analysis = market_model.generate_detailed_analysis()

        # Determine HTF phase timeframe for current timeframe
        htf_phase_tf = HTF_PHASE_DISPLAY_MAP.get(current_tf)
        htf_phases = None
        if htf_phase_tf and htf_phase_tf in phases_by_tf:
            # Get HTF phases and convert to dict format
            last_ts = chart_data_by_tf[htf_phase_tf]["x"][-1] if htf_phase_tf in chart_data_by_tf and chart_data_by_tf[htf_phase_tf].get("x") else None
            htf_phases = [{
                "phase": getattr(p.phase, "value", str(p.phase)),
                "confidence": p.confidence,
                "start_timestamp": p.start_timestamp,
                "end_timestamp": p.end_timestamp if p.end_timestamp is not None else last_ts,
                "is_active": p.end_timestamp is None
            } for p in phases_by_tf[htf_phase_tf]]

        # ======================================================================
        # STAGE: Price Proximity Tracking (optimized - no debug prints)
        # ======================================================================
        formatted_alerts = []
        tracking_stats = {"registry": {"total_structures": 0, "by_type": {}, "by_timeframe": {}}, 
                         "alerts": {"active_alerts": 0, "by_priority": {}}}
        
        try:
            from backend.chart.tracking import IntegratedMarketTracker, ProximityConfig

            tracker_config = ProximityConfig(
                critical_threshold=0.5,
                high_threshold=1.0,
                medium_threshold=2.0,
                low_threshold=5.0,
                alert_cooldown=300
            )

            tracker = IntegratedMarketTracker(tracker_config)

            # Register swings from all timeframes (batch)
            for tf, swings in swings_by_tf.items():
                if swings:
                    tracker.register_swings(swings, tf)

            # Register all events with trigger_price (batch)
            event_dicts = []
            for event in events:
                event_dicts.append({
                    "id": getattr(event, "event_id", f"event_{event.timestamp}"),
                    "type": event.type,
                    "direction": event.direction,
                    "timestamp": event.timestamp,
                    "timeframe": event.tf,
                    "trigger_price": getattr(event, "trigger_price", None),
                    "broken_price": getattr(event, "broken_price", None),
                    "broken_level": getattr(event, "broken_price", None)
                })
            if event_dicts:
                tracker.register_events(event_dicts, "mixed")

            # Register key levels (batch)
            for tf, levels in key_levels_by_tf.items():
                if levels:
                    tracker.register_levels(levels, tf)

            # Update price and get alerts
            new_alerts = tracker.update_price(current_price, timeframes=list(timeframe_config.keys()))
            tracking_stats = tracker.get_stats()

            # Format alerts for response
            for alert in new_alerts:
                formatted_alerts.append({
                    "id": alert.id,
                    "priority": alert.priority.value,
                    "title": alert.title,
                    "message": alert.message,
                    "action": alert.action_suggested,
                    "implications": alert.implications,
                    "distance_pct": alert.distance_pct,
                    "structure_type": alert.structure.structure_type.value,
                    "structure_price": alert.structure.price,
                    "structure_label": alert.structure.label,
                    "structure_timeframe": alert.structure.timeframe,
                    "generated_at": alert.generated_at
                })
        except Exception as tracking_error:
            pass  # Silently fail - proximity tracking is optional

        return {
            "symbol": request.symbol,
            "timeframes_analyzed": list(timeframe_config.keys()),
            "swings_by_timeframe": {tf: len(s) for tf, s in swings_by_tf.items()},
            "swings": {tf: [{"type": s.get("type"), "price": s.get("price"), "timestamp": s.get("timestamp"),
                "index": s.get("index"), "structure": s.get("structure"), "swing_class": s.get("swing_class")}
                for s in swings] for tf, swings in swings_by_tf.items()},
            "events": [{"timeframe": e.tf, "type": e.type, "direction": e.direction, "price": e.new_price,
                "timestamp": e.timestamp, "trigger_price": getattr(e, "trigger_price", None)} for e in events],
            "phases_by_timeframe": {tf: [{"phase": getattr(p.phase, "value", str(p.phase)),
                "confidence": p.confidence, "start_timestamp": p.start_timestamp,
                "end_timestamp": p.end_timestamp if p.end_timestamp is not None else (
                    chart_data_by_tf.get(tf, {}).get("x", [None])[-1]), "is_active": p.end_timestamp is None}
                for p in phases] for tf, phases in phases_by_tf.items()},
            "htf_phase_timeframe": htf_phase_tf,
            "htf_phases": htf_phases,
            "key_levels_by_timeframe": key_levels_by_tf,
            "market_structure": detailed_analysis,
            "volume_by_timeframe": {tf: [{"index": v.get("index"), "volume": v.get("volume"),
                "direction": v.get("direction"), "volumeRatio": v.get("volumeRatio"),
                "averageVolume": v.get("averageVolume"), "timestamp": v.get("timestamp")}
                for v in vols] for tf, vols in volume_by_tf.items()},
            "volatility_by_timeframe": {tf: [{"index": v.get("index"), "atr": v.get("atr"),
                "atrPct": v.get("atrPct"), "volRatio": v.get("volRatio"), "volRegime": v.get("volRegime"),
                "timestamp": v.get("timestamp")} for v in vols] for tf, vols in volatility_by_tf.items()},
            "proximity_tracking": {
                "stats": tracking_stats,
                "alerts": formatted_alerts,
                "total_structures_tracked": tracking_stats['registry']['total_structures'],
                "active_alert_count": tracking_stats['alerts']['active_alerts'],
                "alerts_by_priority": tracking_stats['alerts']['by_priority']
            }
        }
    except Exception as e:
        import traceback
        print(f"Fast pipeline error:\n{traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=f"Pipeline error: {str(e)}")


@router.post("/universal-structure-pipeline")
async def universal_structure_pipeline_endpoint(request: UniversalMarketAnalysisRequest):
    """
    Run the universal structure pipeline: swing_scanner → swing_resolver → phase_analyzer
    
    This demonstrates the three-stage architecture:
    1. swing_scanner.py - Detects raw swing points
    2. swing_resolver.py - Detects BOS/CHoCH events from swings  
    3. phase_analyzer.py - Classifies market phases from events
    """
    try:
        from backend.chart import chart_data_fetcher
        from backend.chart.scanners.universal_structure.swing_scanner import detect_swing_structure
        from backend.chart.scanners.universal_structure.swing_resolver import SwingResolver, SwingResolverConfig, classify_swings_internal_external
        from backend.chart.scanners.universal_structure.phase_analyzer import PhaseAnalyzer, PhaseAnalyzerConfig
        from backend.chart.scanners.key_levels_structure.key_levels_resolver import get_key_levels_as_dict
        from backend.chart.scanners.analyzer_template import UniversalMarketStructure
        
        print("\n" + "="*80)
        print("UNIVERSAL STRUCTURE PIPELINE")
        print("="*80)
        
        # Analyze all major timeframes from 1m to 1M
        # Use different lookback periods for each timeframe to capture sufficient data
        timeframe_config = {
            '1m': 5000,   # 5000 minutes = ~3.5 days
            '5m': 2000,   # 10000 minutes = ~7 days
            '15m': 1000,  # 15000 minutes = ~10 days
            '30m': 1000,  # 30000 minutes = ~20 days
            '1h': 500,    # 500 hours = ~20 days
            '4h': 500,    # 2000 hours = ~83 days
            '1d': 500,    # 500 days = ~1.4 years
            '1w': 200,    # 200 weeks = ~3.8 years
            '1M': 100     # 100 months = ~8 years
        }
        
        # Stage 1: Fetch data and detect swings
        print(f"\n[STAGE 1] SWING SCANNER - Detecting raw swings...")
        swings_by_tf = {}
        chart_data_by_tf = {}
        
        for tf, lookback in timeframe_config.items():
            ohlcv = await chart_data_fetcher.fetch_ohlcv_data(
                symbol=request.symbol,
                timeframe=tf,
                lookback=lookback,
                source=request.source,
            )
            
            chart_data = {
                "x": [candle["timestamp"] for candle in ohlcv],
                "open": [float(candle["open"]) for candle in ohlcv],
                "high": [float(candle["high"]) for candle in ohlcv],
                "low": [float(candle["low"]) for candle in ohlcv],
                "close": [float(candle["close"]) for candle in ohlcv],
                "volume": [float(candle.get("volume", 0.0)) for candle in ohlcv],
            }

            chart_data_by_tf[tf] = chart_data
            
            swings = detect_swing_structure(chart_data, tf, sensitivity_factor=1.0)
            swings_by_tf[tf] = swings
            print(f"  [{tf}] Fetched {len(ohlcv)} candles, detected {len(swings)} swings")
        
        # Calculate volume and volatility indicators for each timeframe
        print(f"\n[INDICATORS] Calculating volume and volatility indicators...")
        volume_by_tf = {}
        volatility_by_tf = {}
        
        for tf, chart_data in chart_data_by_tf.items():
            # Calculate volume analysis (last 20 candles)
            volume_results = calculate_volume_analysis(chart_data)
            volume_by_tf[tf] = volume_results[-20:] if len(volume_results) >= 20 else volume_results
            
            # Calculate volatility analysis (last 20 candles)
            volatility_results = calculate_volatility_analysis(chart_data)
            volatility_by_tf[tf] = volatility_results[-20:] if len(volatility_results) >= 20 else volatility_results
            
            print(f"  [{tf}] Volume: {len(volume_by_tf[tf])} results, Volatility: {len(volatility_by_tf[tf])} results")
        
        # Stage 1b: Classify swings as internal/external based on HTF
        print(f"\n[STAGE 1b] INTERNAL/EXTERNAL CLASSIFICATION - Classifying swings...")
        from backend.chart.scanners.universal_structure import get_htf_for_timeframe
        
        for tf, swings in swings_by_tf.items():
            htf = get_htf_for_timeframe(tf)
            htf_swings = swings_by_tf.get(htf, []) if htf else []
            
            # Classify swings using horizontal scan
            classified_swings = classify_swings_internal_external(
                swings=swings,
                htf_swings=htf_swings,
                timeframe=tf,
                price_tolerance_pct=0.5,
                chart_data=chart_data_by_tf.get(tf),
                use_horizontal_scan=True
            )
            swings_by_tf[tf] = classified_swings
            
            # Count external/internal
            external_count = sum(1 for s in classified_swings if s.get("swing_class") == "external")
            internal_count = len(classified_swings) - external_count
            print(f"  [{tf}] {external_count} external, {internal_count} internal (HTF: {htf or 'N/A'})")
        
        # Stage 2: Event Scanner - Detect BOS/CHoCH
        print(f"\n[STAGE 2] EVENT SCANNER - Detecting structural events...")
        swing_resolver = SwingResolver(SwingResolverConfig(
            detect_bos=True,
            detect_choch=True,
            verbose=False
        ))
        
        # Event scanner is stateful - needs multiple scans to detect changes
        # Process data incrementally to simulate real-time detection
        all_events = []
        
        for tf, swings in swings_by_tf.items():
            if len(swings) < 10:
                continue
                
            # Scan in chunks: process 10% increments to detect all events
            chunk_size = max(5, len(swings) // 10)
            
            for i in range(chunk_size, len(swings) + 1, chunk_size):
                chunk = swings[:i]
                chunk_data = {tf: chunk}
                events = swing_resolver.process_scan(chunk_data, chart_data_by_tf={tf: chart_data_by_tf.get(tf, {})})
                # Events accumulate in scanner's internal state
            
            # Final scan with all data
            full_data = {tf: swings}
            tf_events = swing_resolver.process_scan(full_data, chart_data_by_tf={tf: chart_data_by_tf.get(tf, {})})
        
        # Get all accumulated events from scanner
        events = swing_resolver.all_events
        print(f"  Total events detected: {len(events)}")
        
        # Stage 3: Phase Analyzer - Classify market phases
        print(f"\n[STAGE 3] PHASE ANALYZER - Classifying market phases...")
        
        # Use custom config from request if provided, otherwise use defaults
        if request.phase_config:
            phase_cfg = PhaseAnalyzerConfig(
                lookback_window=request.phase_config.lookback_window,
                swing_lookback_window=request.phase_config.swing_lookback_window,
                min_events_for_primary=request.phase_config.min_events_for_primary,
                uptrend_bos_ratio=request.phase_config.uptrend_bos_ratio,
                downtrend_bos_ratio=request.phase_config.downtrend_bos_ratio,
                ranging_choch_threshold=request.phase_config.ranging_choch_threshold,
                swing_uptrend_ratio=request.phase_config.swing_uptrend_ratio,
                swing_downtrend_ratio=request.phase_config.swing_downtrend_ratio,
                confidence_threshold=request.phase_config.confidence_threshold,
                use_volume_confirmation=request.phase_config.use_volume_confirmation,
                use_momentum_confirmation=request.phase_config.use_momentum_confirmation,
                volume_spike_threshold=request.phase_config.volume_spike_threshold,
                enable_immediate_volume_trigger=getattr(request.phase_config, 'enable_immediate_volume_trigger', True),
                immediate_momentum_confirmation=getattr(request.phase_config, 'immediate_momentum_confirmation', 0.70)
            )
            print(f"  Using custom phase config: lookback={phase_cfg.lookback_window}, confidence={phase_cfg.confidence_threshold}")
        else:
            phase_cfg = PhaseAnalyzerConfig(
                lookback_window=5,
                confidence_threshold=0.6
            )
            print(f"  Using default phase config")
        
        phase_analyzer = PhaseAnalyzer(phase_cfg)
        
        # Pass swings and chart data for volume-momentum detection
        phases_by_tf = phase_analyzer.analyze(events, swings_by_tf=swings_by_tf, chart_data_by_tf=chart_data_by_tf)
        
        # Stage 4: Key Levels Resolver - Extract all swing price points as key levels
        print(f"\n[STAGE 4] KEY LEVELS RESOLVER - Extracting key levels from swings...")
        
        # HTF reference map for including higher timeframe key levels
        htf_reference_map = {
            "1m": "30m",      # 1 min looks to 30 min
            "5m": "1h",       # 5 min looks to 1 hour
            "15m": "4h",      # 15 min looks to 4 hour
            "30m": "4h",      # 30 min looks to 4 hour
            "1h": "1d",       # 1 hour looks to daily
            "4h": "1w",       # 4 hour looks to weekly
            "1d": "1M",       # Daily looks to monthly
            "1w": "3M",       # Weekly looks to quarterly (3 months)
        }
        
        key_levels_by_tf = {}
        
        for tf, swings in swings_by_tf.items():
            print(f"  [{tf}] Processing {len(swings)} swings...")
            try:
                if swings:
                    print(f"       First swing sample: {swings[0]}")
                # Pass chart_data for full analysis (consolidation zones, validation, etc.)
                chart_data = chart_data_by_tf.get(tf)
                print(f"       Chart data available: {chart_data is not None}")
                if chart_data:
                    print(f"       Chart data length: {len(chart_data.get('close', []))}")
                
                # Get LTF key levels (current timeframe)
                ltf_key_levels = get_key_levels_as_dict(swings, chart_data=chart_data)
                
                # Mark LTF levels with source indicator
                for level in ltf_key_levels:
                    if isinstance(level, dict):
                        level['source'] = f"ltf_{tf}"
                        level['is_ltf'] = True
                        level['is_htf'] = False
                
                # Get HTF key levels (higher timeframe) if available
                htf_key_levels = []
                htf_tf = htf_reference_map.get(tf)
                if htf_tf and htf_tf in swings_by_tf:
                    print(f"       Including HTF key levels from {htf_tf}")
                    htf_swings = swings_by_tf[htf_tf]
                    htf_chart_data = chart_data_by_tf.get(htf_tf)
                    if htf_swings:
                        htf_key_levels = get_key_levels_as_dict(htf_swings, chart_data=htf_chart_data)
                        # Mark HTF levels with source indicator
                        for level in htf_key_levels:
                            if isinstance(level, dict):
                                level['source'] = f"htf_{htf_tf}"
                                level['is_htf'] = True
                                level['is_ltf'] = False
                        print(f"       HTF {htf_tf}: {len(htf_key_levels)} key levels")
                
                # Combine LTF and HTF key levels
                combined_key_levels = ltf_key_levels + htf_key_levels
                
                key_levels_by_tf[tf] = combined_key_levels
                print(f"  [{tf}] SUCCESS: {len(combined_key_levels)} total key levels ({len(ltf_key_levels)} LTF + {len(htf_key_levels)} HTF)")
                
                # Log sample of key levels
                if combined_key_levels and len(combined_key_levels) > 0:
                    print(f"       Sample level: {combined_key_levels[0]}")
                    
            except Exception as e:
                import traceback
                error_traceback = traceback.format_exc()
                print(f"  [{tf}] ERROR in key levels detection: {str(e)}")
                print(f"       Traceback: {error_traceback}")
                # Set empty list on error
                key_levels_by_tf[tf] = []
        
        print("\n" + "="*80)
        print("PIPELINE COMPLETE")
        print("="*80 + "\n")
        
        # Stage 5: Market Structure Analysis - Generate unified analysis
        print(f"\n[STAGE 5] MARKET STRUCTURE ANALYSIS - Generating unified analysis...")
        
        # Get current price from most recent candle of request timeframe
        current_tf = request.current_timeframe or "1h"
        current_price = 0.0
        if current_tf in chart_data_by_tf and chart_data_by_tf[current_tf].get("close"):
            current_price = chart_data_by_tf[current_tf]["close"][-1]
        
        # Create unified market structure model
        market_model = UniversalMarketStructure(timeframe=current_tf, symbol=request.symbol)
        
        # Load all data into the model
        market_model.load_swings(swings_by_tf)
        
        # Load events - convert event objects to dicts
        events_dicts = [
            {
                "id": getattr(e, "event_id", f"event_{e.timestamp}"),
                "type": e.type,
                "direction": e.direction,
                "timestamp": e.timestamp,
                "timeframe": e.tf,
                "trigger_price": getattr(e, "trigger_price", None),
                "broken_level": getattr(e, "broken_price", None),
                "trigger_swing_id": getattr(e, "trigger_swing_id", None),
                "broken_swing_id": getattr(e, "broken_swing_id", None),
                "label": getattr(e, "label", None)
            }
            for e in events
        ]
        market_model.load_events(events_dicts)
        
        # Load phases - convert phase objects to dicts
        phases_dicts = {}
        for tf, phase_list in phases_by_tf.items():
            # Get last candle timestamp for this timeframe
            last_candle_timestamp = None
            if tf in chart_data_by_tf and chart_data_by_tf[tf].get("x"):
                last_candle_timestamp = chart_data_by_tf[tf]["x"][-1]
            
            phases_dicts[tf] = [
                {
                    "id": f"phase_{tf}_{i}",
                    "phase": getattr(p.phase, "value", str(p.phase)),
                    "label": getattr(getattr(p, "phase", None), "value", str(getattr(p, "phase", ""))),
                    "confidence": p.confidence,
                    "start_timestamp": p.start_timestamp,
                    # If end_timestamp is None (active phase), set it to last candle timestamp
                    "end_timestamp": p.end_timestamp if p.end_timestamp is not None else last_candle_timestamp,
                    "bos_count": getattr(p, "bos_count", 0),
                    "choch_count": getattr(p, "choch_count", 0),
                    "bullish_events": p.bullish_events,
                    "bearish_events": p.bearish_events,
                    "is_active": getattr(p, "is_active", False)
                }
                for i, p in enumerate(phase_list)
            ]
        market_model.load_phases(phases_dicts)
        
        # Load key levels
        market_model.load_key_levels(key_levels_by_tf)
        
        # Build context and generate analysis
        market_model.build_context(current_price)
        
        # Generate human-readable summary
        market_summary = market_model.generate_summary()
        detailed_analysis = market_model.generate_detailed_analysis()
        
        print(f"\n{'='*80}")
        print("MARKET STRUCTURE ANALYSIS")
        print(f"{'='*80}")
        print(f"\n{market_summary}\n")
        print(f"{'='*80}\n")

        # Stage 6: Price Proximity Tracking - Track structures and generate alerts
        print(f"\n[STAGE 6] PRICE PROXIMITY TRACKING - Initializing tracker...")
        
        tracking_stats = {"registry": {"total_structures": 0, "by_type": {}, "by_timeframe": {}}, "alerts": {"active_alerts": 0, "by_priority": {}}}
        formatted_alerts = []
        
        try:
            from backend.chart.tracking import IntegratedMarketTracker, ProximityConfig

            # Create tracker with default config
            tracker_config = ProximityConfig(
                critical_threshold=0.5,  # Alert when within 0.5%
                high_threshold=1.0,      # Alert when within 1%
                medium_threshold=2.0,    # Alert when within 2%
                low_threshold=5.0,       # Alert when within 5%
                alert_cooldown=300       # 5 minutes between same alert
            )

            tracker = IntegratedMarketTracker(tracker_config)

            # Register all swings from all timeframes
            total_registered_swings = 0
            for tf, swings in swings_by_tf.items():
                if swings:
                    count = tracker.register_swings(swings, tf)
                    total_registered_swings += count
                    print(f"  [{tf}] Registered {count} swing structures")

            # Register all events
            total_registered_events = 0
            if events_dicts:
                print(f"\n  📋 Events to register: {len(events_dicts)}")
                for event_dict in events_dicts:
                    tf = event_dict.get("timeframe", "1h")
                    trigger_price = event_dict.get("trigger_price")
                    broken_level = event_dict.get("broken_level")
                    event_type = event_dict.get("type", "?")
                    print(f"    - {event_type} ({tf}): trigger_price={trigger_price}, broken_level={broken_level}")
                    count = tracker.register_events([event_dict], tf)
                    total_registered_events += count
                print(f"  ✅ Registered {total_registered_events} event structures")
            else:
                print(f"  ⚠️ No events_dicts to register")

            # Update price and get alerts
            print(f"\n  💰 Current Price: ${current_price:.2f}")
            new_alerts = tracker.update_price(current_price, timeframes=list(timeframe_config.keys()))

            # Get tracking stats
            tracking_stats = tracker.get_stats()

            print(f"\n  📊 TRACKING SUMMARY:")
            print(f"     Total structures tracked: {tracking_stats['registry']['total_structures']}")
            print(f"     Active alerts: {tracking_stats['alerts']['active_alerts']}")
            print(f"     Alerts by priority: {tracking_stats['alerts']['by_priority']}")

            # Format alerts for response
            if new_alerts:
                print(f"\n  🔔 NEW ALERTS GENERATED:")
                for alert in new_alerts:
                    print(f"     [{alert.priority.value.upper()}] {alert.title}")
                    print(f"       Distance: {alert.distance_pct:.2f}% | Action: {alert.action_suggested}")

                    formatted_alerts.append({
                        "id": alert.id,
                        "priority": alert.priority.value,
                        "title": alert.title,
                        "message": alert.message,
                        "action": alert.action_suggested,
                        "implications": alert.implications,
                        "distance_pct": alert.distance_pct,
                        "structure_type": alert.structure.structure_type.value,
                        "structure_price": alert.structure.price,
                        "structure_label": alert.structure.label,
                        "structure_timeframe": alert.structure.timeframe,
                        "generated_at": alert.generated_at
                    })

            print(f"\n{'='*80}\n")
        except Exception as tracking_error:
            import traceback
            print(f"\n[STAGE 6 ERROR] Price Proximity Tracking failed:")
            print(traceback.format_exc())
            # Continue with empty tracking data

        # Format response
        return {
            "symbol": request.symbol,
            "timeframes_analyzed": list(timeframe_config.keys()),
            "candles_per_timeframe": {
                tf: len([c for c in swings if c]) for tf, swings in swings_by_tf.items()
            },
            "swings_by_timeframe": {
                tf: len(swings) for tf, swings in swings_by_tf.items()
            },
            "swings": {
                tf: [
                    {
                        "type": s.get("type"),
                        "price": s.get("price"),
                        "timestamp": s.get("timestamp"),
                        "index": s.get("index"),
                        "structure": s.get("structure"),
                        "swing_class": s.get("swing_class"),
                        "htf_level": s.get("htf_level"),
                        "htf_swing_id": s.get("htf_swing_id")
                    }
                    for s in swings
                ]
                for tf, swings in swings_by_tf.items()
            },
            "events": [
                {
                    "timeframe": e.tf,
                    "type": e.type,
                    "direction": e.direction,
                    "price": e.new_price,
                    "timestamp": e.timestamp,
                    "label": getattr(e, "label", None),
                    "event_id": getattr(e, "event_id", None),
                    "broken_swing_id": getattr(e, "broken_swing_id", None),
                    "broken_price": getattr(e, "broken_price", None),
                    "trigger_swing_id": getattr(e, "trigger_swing_id", None),
                    "trigger_price": getattr(e, "trigger_price", None)
                }
                for e in events
            ],
            "phases_by_timeframe": {
                tf: [
                    {
                        "phase": getattr(p.phase, "value", str(p.phase)),
                        "label": getattr(getattr(p, "phase", None), "value", str(getattr(p, "phase", ""))),
                        "confidence": p.confidence,
                        "start_timestamp": p.start_timestamp,
                        # If end_timestamp is None (active phase), extend to last candle timestamp
                        "end_timestamp": p.end_timestamp if p.end_timestamp is not None else (
                            chart_data_by_tf.get(tf, {}).get("x", [None])[-1] if chart_data_by_tf.get(tf, {}).get("x") else None
                        ),
                        "bullish_events": p.bullish_events,
                        "bearish_events": p.bearish_events,
                        "is_active": p.end_timestamp is None  # Mark if this is the currently active phase
                    }
                    for p in phases
                ]
                for tf, phases in phases_by_tf.items()
            },
            "swing_classification": {
                tf: {
                    "external": sum(1 for s in swings if s.get("swing_class") == "external"),
                    "internal": sum(1 for s in swings if s.get("swing_class") == "internal"),
                    "total": len(swings)
                }
                for tf, swings in swings_by_tf.items()
            },
            "key_levels_by_timeframe": key_levels_by_tf,
            "market_analysis": {
                "summary": market_summary,
                "detailed": detailed_analysis
            },
            "market_structure": detailed_analysis,  # Return the formatted analysis
            "volume_by_timeframe": {
                tf: [
                    {
                        "index": v.get("index"),
                        "volume": v.get("volume"),
                        "direction": v.get("direction"),
                        "volumeRatio": v.get("volumeRatio"),
                        "averageVolume": v.get("averageVolume"),
                        "timestamp": v.get("timestamp")
                    }
                    for v in volumes
                ]
                for tf, volumes in volume_by_tf.items()
            },
            "volatility_by_timeframe": {
                tf: [
                    {
                        "index": v.get("index"),
                        "atr": v.get("atr"),
                        "atrPct": v.get("atrPct"),
                        "volRatio": v.get("volRatio"),
                        "volRegime": v.get("volRegime"),
                        "timestamp": v.get("timestamp")
                    }
                    for v in volatilities
                ]
                for tf, volatilities in volatility_by_tf.items()
            },
            "proximity_tracking": {
                "stats": tracking_stats,
                "alerts": formatted_alerts,
                "total_structures_tracked": tracking_stats['registry']['total_structures'],
                "active_alert_count": tracking_stats['alerts']['active_alerts'],
                "alerts_by_priority": tracking_stats['alerts']['by_priority']
            }
        }

    except Exception as e:
        import traceback
        error_traceback = traceback.format_exc()
        print(f"Universal structure pipeline error:\n{error_traceback}")
        raise HTTPException(
            status_code=500,
            detail=f"Pipeline error: {str(e)}"
        )


# ============================================================================
# DEEP PHASE ANALYSIS ENDPOINT
# ============================================================================

class DeepPhaseAnalysisRequest(BaseModel):
    """Request model for deep phase analysis"""
    symbol: str = "BTCUSDT"
    current_timeframe: str = "1h"
    periods: int = 500
    source: Optional[str] = None
    max_drill_depth: int = 2  # How many timeframes to drill down
    include_history: bool = True  # Include previous phases


@router.post("/deep-phase-analysis")
async def deep_phase_analysis_endpoint(request: DeepPhaseAnalysisRequest):
    """
    Deep Phase Analysis - Comprehensive hierarchical phase analysis.
    
    This endpoint provides a thorough analysis of market phases by:
    1. Analyzing the current phase with all swings and events
    2. Classifying internal structure (trending/consolidating/expanding/contracting)
    3. Identifying internal vs external swings
    4. Classifying event significance (phase-defining, continuation, reversal warning)
    5. Drilling down to lower timeframes within each phase's time range
    6. Building HTF context for multi-timeframe alignment
    
    Returns a hierarchical structure with nested phases showing the complete
    market structure across timeframes.
    """
    try:
        from backend.chart import chart_data_fetcher
        from backend.chart.scanners.universal_structure.swing_scanner import detect_swing_structure
        from backend.chart.scanners.universal_structure.swing_resolver import (
            SwingResolver, SwingResolverConfig, classify_swings_internal_external
        )
        from backend.chart.scanners.universal_structure.phase_analyzer import PhaseAnalyzer, PhaseAnalyzerConfig
        from backend.chart.scanners.key_levels_structure.key_levels_resolver import get_key_levels_as_dict
        from backend.chart.scanners.universal_structure.deep_phase_analyzer import DeepPhaseAnalyzer
        from backend.chart.scanners.universal_structure import get_htf_for_timeframe
        
        current_tf = request.current_timeframe or '1h'
        
        # Fetch all timeframes for comprehensive analysis
        all_timeframes = ['1m', '5m', '15m', '30m', '1h', '4h', '1d', '1w', '1M', '3M']
        
        # Build timeframe config with appropriate lookback periods
        timeframe_lookbacks = {
            '1m': 200, '5m': 300, '15m': 400, '30m': 400,
            '1h': 500, '4h': 400, '1d': 300, '1w': 200,
            '1M': 100, '3M': 50
        }
        
        timeframe_config = {}
        for tf in all_timeframes:
            timeframe_config[tf] = min(request.periods or timeframe_lookbacks.get(tf, 300), timeframe_lookbacks.get(tf, 300))
        
        swings_by_tf = {}
        chart_data_by_tf = {}
        
        # Fetch data in parallel
        import asyncio
        
        async def fetch_tf_data(tf, lookback):
            ohlcv = await chart_data_fetcher.fetch_ohlcv_data(
                symbol=request.symbol,
                timeframe=tf,
                lookback=lookback,
                source=request.source,
            )
            return tf, ohlcv
        
        tasks = [fetch_tf_data(tf, lookback) for tf, lookback in timeframe_config.items()]
        results = await asyncio.gather(*tasks)
        
        for tf, ohlcv in results:
            chart_data = {
                "x": [candle["timestamp"] for candle in ohlcv],
                "open": [float(candle["open"]) for candle in ohlcv],
                "high": [float(candle["high"]) for candle in ohlcv],
                "low": [float(candle["low"]) for candle in ohlcv],
                "close": [float(candle["close"]) for candle in ohlcv],
                "volume": [float(candle.get("volume", 0.0)) for candle in ohlcv],
            }
            chart_data_by_tf[tf] = chart_data
            swings = detect_swing_structure(chart_data, tf, sensitivity_factor=1.0)
            swings_by_tf[tf] = swings
        
        # Classify swings (internal/external)
        for tf, swings in swings_by_tf.items():
            htf_ref = get_htf_for_timeframe(tf)
            htf_swings = swings_by_tf.get(htf_ref, []) if htf_ref else []
            classified_swings = classify_swings_internal_external(
                swings=swings, htf_swings=htf_swings, timeframe=tf,
                price_tolerance_pct=0.5, chart_data=chart_data_by_tf.get(tf), use_horizontal_scan=True
            )
            swings_by_tf[tf] = classified_swings
        
        # Event detection
        swing_resolver = SwingResolver(SwingResolverConfig(detect_bos=True, detect_choch=True, verbose=False))
        for tf, swings in swings_by_tf.items():
            if len(swings) >= 3:
                swing_resolver.process_scan({tf: swings}, chart_data_by_tf={tf: chart_data_by_tf.get(tf, {})})
        events = swing_resolver.all_events
        
        # Phase analysis
        phase_analyzer = PhaseAnalyzer(PhaseAnalyzerConfig())
        phases_by_tf = phase_analyzer.analyze(events, swings_by_tf=swings_by_tf, chart_data_by_tf=chart_data_by_tf)
        
        # Key levels
        key_levels_by_tf = {}
        for tf, swings in swings_by_tf.items():
            key_levels_by_tf[tf] = get_key_levels_as_dict(swings, chart_data_by_tf.get(tf))
        
        # Get current price
        current_price = chart_data_by_tf.get(current_tf, {}).get("close", [0])[-1] if chart_data_by_tf.get(current_tf, {}).get("close") else 0
        
        # Run deep phase analysis
        deep_analyzer = DeepPhaseAnalyzer(
            max_drill_depth=request.max_drill_depth,
            min_phase_duration_candles=10,
            verbose=False
        )
        
        deep_analysis = deep_analyzer.analyze(
            symbol=request.symbol,
            base_timeframe=current_tf,
            current_price=current_price,
            phases_by_tf=phases_by_tf,
            swings_by_tf=swings_by_tf,
            events=events,
            chart_data_by_tf=chart_data_by_tf,
            key_levels_by_tf=key_levels_by_tf
        )
        
        print(f"[Deep Phase Analysis] Complete for {request.symbol} @ {current_tf}")
        print(f"  Current phase: {deep_analysis.current_phase.phase_type if deep_analysis.current_phase else 'None'}")
        print(f"  Market bias: {deep_analysis.market_bias}")
        print(f"  Alignment score: {deep_analysis.alignment_score:.2f}")
        
        return deep_analysis.to_dict()
        
    except Exception as e:
        import traceback
        print(f"Deep phase analysis error:\n{traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=f"Deep phase analysis error: {str(e)}")