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
from backend.chart.scanners.macro_swing_scanner import detect_swing_structure as detect_macro_swing_structure
from backend.chart.scanners.micro_swing_scanner import detect_swing_structure as detect_micro_swing_structure
# from backend.chart.scanners.evaluation.swing_detection_eval import evaluate_swings_with_quality  # Disabled per user request
from backend.chart.scanners.phase_scanner import detect_market_phases
from backend.chart.scanners.momentum_scanner import calculate_momentum
from backend.chart.scanners.volume_scanner import calculate_volume_analysis, VolumeConfig
from backend.chart.scanners.volatility_scanner import calculate_volatility_analysis, VolatilityConfig
from backend.chart.scanners.key_levels_scanner import detect_key_levels, KeyLevelsConfig
from backend.chart.scanners.events_scanner import detect_events, EventsConfig
from backend.chart.scanners.market_analysis import aggregate_market_analysis, MarketAnalysisConfig, print_market_analysis
from backend.chart.indicators.ema_indicator import calculate_double_ema, EMAConfig
from backend.chart.scanners.range_scanner import calculate_consolidation_zones, ConsolidationConfig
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


class PhaseDetectionRequest(BaseModel):
    """Phase detection request model"""
    chartData: ChartDataRequest  # Required - chart data with OHLCV
    emaData: Optional[Dict[str, Any]] = None  # Optional - EMA data with ema1 and ema2 arrays
    consolidationZones: Optional[Dict[str, Any]] = None  # Optional - consolidation zones with zones array
    options: Optional[Dict[str, Any]] = None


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


@router.post("/macro-swing-detection")
async def detect_macro_swings(request: SwingDetectionRequest):
    """
    Detect macro swing structure from chart data using macro_swing_scanner
    
    Args:
        request: SwingDetectionRequest with chartData, timeframe, isHigherTF, sensitivityFactor
    
    Returns:
        Array of macro swing objects with type, index, price, timestamp, structure, bos, choch, etc.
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
        
        # Call Python macro swing detection
        swings = detect_macro_swing_structure(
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
        import traceback
        error_traceback = traceback.format_exc()
        print(f"Macro swing detection error traceback:\n{error_traceback}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/micro-swing-detection")
async def detect_micro_swings(request: SwingDetectionRequest):
    """
    Detect micro swing structure from chart data using micro_swing_scanner
    
    Args:
        request: SwingDetectionRequest with chartData, timeframe, isHigherTF, sensitivityFactor
    
    Returns:
        Array of micro swing objects with type, index, price, timestamp, structure, bos, choch, etc.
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
        
        # Call Python micro swing detection
        swings = detect_micro_swing_structure(
            chart_data=chart_data,
            timeframe=request.timeframe,
            sensitivity_factor=request.sensitivityFactor
        )
        
        # Convert Python datetime objects to ISO strings if needed
        result = []
        for swing in swings:
            swing_dict = {}
            for key, value in swing.items():
                if key == "timestamp":
                    if isinstance(value, datetime):
                        swing_dict[key] = value.isoformat()
                    else:
                        swing_dict[key] = value
                elif key == "candle":
                    continue
                else:
                    swing_dict[key] = value
            result.append(swing_dict)
        
        return result
        
    except Exception as e:
        import traceback
        error_traceback = traceback.format_exc()
        print(f"Micro swing detection error traceback:\n{error_traceback}")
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
            sensitivity_factor=request.sensitivityFactor,
            detect_micro=request.detectMicro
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


@router.post("/phase-detection")
async def detect_phases(request: PhaseDetectionRequest):
    """
    Detect market phases from chart data using consolidation zones and EMAs
    
    Args:
        request: PhaseDetectionRequest with chartData, optional emaData, optional consolidationZones, and optional options
    
    Returns:
        Array of phase objects with type, startIndex, endIndex, confidence
    """
    try:
        from backend.chart.scanners.phase_scanner import PhaseConfig, detect_market_phases
        
        # Prepare chart data (required)
        chart_data = {
            "x": request.chartData.x,
            "open": request.chartData.open,
            "high": request.chartData.high,
            "low": request.chartData.low,
            "close": request.chartData.close,
            "volume": request.chartData.volume or []
        }
        
        # Prepare EMA data (optional)
        ema_data = request.emaData or {}
        
        # Prepare consolidation zones (optional)
        consolidation_zones = request.consolidationZones or {}
        
        # Create config from options
        options = request.options or {}
        config = PhaseConfig(
            verbose=options.get("verbose", False),
            smoothing_period=options.get("smoothing_period", 5),
            min_phase_length=options.get("min_phase_length", 3)
        )
        
        # Call Python phase detection
        try:
            if config.verbose:
                print(f"Phase detection - Chart data: {len(chart_data['close'])} candles")
                print(f"  EMA data: {'present' if ema_data else 'missing'}")
                print(f"  Consolidation zones: {len(consolidation_zones.get('zones', []))} zones")
            
            phase_results = detect_market_phases(
                chart_data=chart_data,
                ema_data=ema_data,
                consolidation_zones=consolidation_zones,
                config=config
            )
        except KeyError as ke:
            # Handle KeyError specifically
            error_msg = f"Missing key in phase detection: {ke}"
            print(f"Phase detection KeyError: {error_msg}")
            raise HTTPException(status_code=500, detail=f"Phase detection error: {error_msg}")
        except Exception as e:
            import traceback
            error_traceback = traceback.format_exc()
            print(f"Phase detection error traceback:\n{error_traceback}")
            raise HTTPException(status_code=500, detail=f"Phase detection error: {str(e)}")
        
        # The new Python module returns phases in the correct format already
        # Format: [{"type": "Accumulation", "startIndex": 10, "endIndex": 25, "confidence": 0.7, ...}]
        # We just need to map candle indices to swing indices for the frontend
        
        if not phase_results:
            return []
        
        # Validate phase results structure
        for i, phase_result in enumerate(phase_results):
            if not isinstance(phase_result, dict):
                raise HTTPException(status_code=500, detail=f"Phase result at index {i} is not a dictionary")
            if "type" not in phase_result:
                raise HTTPException(status_code=500, detail=f"Phase result at index {i} missing 'type' key. Keys: {list(phase_result.keys())}")
        
        # Phase results have startIndex and endIndex as candle indices
        # Just ensure they're valid and return the results
        converted_phases = []
        n_candles = len(chart_data["close"])
        
        for phase_result in phase_results:
            phase_type = phase_result.get("type", "Uptrend")
            start_candle_idx = phase_result.get("startIndex", 0)
            end_candle_idx = phase_result.get("endIndex", 0)
            confidence = phase_result.get("confidence", 0.7)
            
            # Ensure valid candle indices
            if (start_candle_idx >= 0 and end_candle_idx >= 0 and 
                start_candle_idx < n_candles and end_candle_idx < n_candles and 
                end_candle_idx >= start_candle_idx):
                phase_dict = {
                    "type": phase_type,
                    "startIndex": start_candle_idx,
                    "endIndex": end_candle_idx,
                    "confidence": float(confidence),
                    "layer": phase_result.get("layer", "candle")  # Candle-based detection
                }
                # Include strength and supportingSignals if available
                if "strength" in phase_result:
                    phase_dict["strength"] = float(phase_result["strength"])
                if "supportingSignals" in phase_result:
                    phase_dict["supportingSignals"] = phase_result["supportingSignals"]
                converted_phases.append(phase_dict)
        
        return converted_phases
        
    except Exception as e:
        import traceback
        error_traceback = traceback.format_exc()
        error_detail = f"Phase detection error: {str(e)}"
        # Log full traceback for debugging
        print(f"Phase detection error traceback:\n{error_traceback}")
        raise HTTPException(status_code=500, detail=error_detail)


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


class KeyLevelsDetectionRequest(BaseModel):
    """Key levels detection request model"""
    chartData: ChartDataRequest
    timeframe: str = "1h"
    lookback_period: int = 50
    consolidation_lookback: int = 20
    min_touches: int = 2
    price_tolerance: float = 0.002
    structural_swing_sensitivity: float = 1.0
    consolidation_distance_pct: float = 0.005  # 0.5% - distance threshold for consolidating nearby levels
    invalidate_broken_levels: bool = True  # Remove levels that are broken by price action
    respect_bounce_bars: int = 3  # Bars to look ahead for bounce after touch
    respect_min_bounce_pct: float = 0.001  # 0.1% minimum bounce to count as respect
    strength_decay_enabled: bool = True  # Enable strength decay for old levels
    strength_decay_period: int = 20  # Bars after which decay starts
    strength_decay_rate: float = 0.05  # Strength reduction per decay period
    min_strength_threshold: float = 0.2  # Minimum strength to keep a level


@router.post("/key-levels-detection")
async def detect_key_levels_endpoint(request: KeyLevelsDetectionRequest):
    """
    Detect key price levels (immediate support/resistance and structural highs/lows)
    
    Args:
        request: KeyLevelsDetectionRequest with chartData and configuration
    
    Returns:
        Dictionary with keyLevels containing immediateResistance, immediateSupport,
        structuralHigh, and structuralLow arrays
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
        config = KeyLevelsConfig(
            timeframe=request.timeframe,
            lookback_period=request.lookback_period,
            consolidation_lookback=request.consolidation_lookback,
            min_touches=request.min_touches,
            price_tolerance=request.price_tolerance,
            structural_swing_sensitivity=request.structural_swing_sensitivity,
            consolidation_distance_pct=request.consolidation_distance_pct,
            invalidate_broken_levels=request.invalidate_broken_levels,
            respect_bounce_bars=request.respect_bounce_bars,
            respect_min_bounce_pct=request.respect_min_bounce_pct,
            strength_decay_enabled=request.strength_decay_enabled,
            strength_decay_period=request.strength_decay_period,
            strength_decay_rate=request.strength_decay_rate,
            min_strength_threshold=request.min_strength_threshold
        )
        
        # Call Python key levels detection
        result = detect_key_levels(chart_data, config)
        
        return result
        
    except Exception as e:
        import traceback
        error_traceback = traceback.format_exc()
        print(f"Key levels detection error traceback:\n{error_traceback}")
        raise HTTPException(status_code=500, detail=f"Key levels detection error: {str(e)}")


class EventsDetectionRequest(BaseModel):
    """Events detection request model"""
    chartData: ChartDataRequest
    timeframe: str = "1h"
    swing_sensitivity: float = 1.0
    structure_break_lookback: int = 10
    range_break_attempt_lookback: int = 5
    momentum_shift_lookback: int = 5
    momentum_threshold: float = 0.02
    consolidation_lookback: int = 20
    min_consolidation_length: int = 5
    price_tolerance: float = 0.002


@router.post("/events-detection")
async def detect_events_endpoint(request: EventsDetectionRequest):
    """
    Detect trading events (structure breaks, range break attempts, momentum shifts)
    
    Args:
        request: EventsDetectionRequest with chartData and configuration
    
    Returns:
        Dictionary with events containing structureBreak, rangeBreakAttempt, momentumShift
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
        config = EventsConfig(
            timeframe=request.timeframe,
            swing_sensitivity=request.swing_sensitivity,
            structure_break_lookback=request.structure_break_lookback,
            range_break_attempt_lookback=request.range_break_attempt_lookback,
            momentum_shift_lookback=request.momentum_shift_lookback,
            momentum_threshold=request.momentum_threshold,
            consolidation_lookback=request.consolidation_lookback,
            min_consolidation_length=request.min_consolidation_length,
            price_tolerance=request.price_tolerance
        )
        
        # Call Python events detection
        result = detect_events(chart_data, config)
        
        return result
        
    except Exception as e:
        import traceback
        error_traceback = traceback.format_exc()
        print(f"Events detection error traceback:\n{error_traceback}")
        raise HTTPException(status_code=500, detail=f"Events detection error: {str(e)}")


class MarketAnalysisRequest(BaseModel):
    """Market analysis request model"""
    chartData: ChartDataRequest
    timeframe: str = "1h"
    events_recent_threshold: int = 3
    events_use_volume_for_range_confidence: bool = False
    key_levels_consolidation_distance_pct: float = 0.005
    key_levels_invalidate_broken_levels: bool = True
    key_levels_respect_bounce_bars: int = 3
    key_levels_respect_min_bounce_pct: float = 0.001
    key_levels_strength_decay_enabled: bool = True
    key_levels_strength_decay_period: int = 20
    key_levels_strength_decay_rate: float = 0.05
    key_levels_min_strength_threshold: float = 0.2
    momentum_lookback: int = 5
    volatility_vol_window: int = 20
    volatility_atr_window: int = 14
    volatility_regime_window: int = 100
    volume_lookback: int = 5
    volume_average_period: int = 20
    output_format: str = "json"  # "json", "detailed", "summary"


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


@router.post("/market-analysis")
async def market_analysis_endpoint(request: MarketAnalysisRequest):
    """
    Aggregate market analysis from all detection algorithms
    
    Combines:
    - Events Detection (structure breaks, range breaks, momentum shifts, range states)
    - Key Levels Detection (support/resistance, structural highs/lows)
    - Momentum Detection
    - Phase Detection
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
        from backend import data_fetcher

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
            ohlcv = await data_fetcher.fetch_ohlcv_data(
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
        from backend.api.data_fetcher import DataFetcher

        data_fetcher = DataFetcher()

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
            ohlcv = await data_fetcher.fetch_ohlcv_data(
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


@router.post("/universal-structure-pipeline")
async def universal_structure_pipeline_endpoint(request: UniversalMarketAnalysisRequest):
    """
    Run the universal structure pipeline: swing_scanner → event_scanner → phase_analyzer
    
    This demonstrates the three-stage architecture:
    1. swing_scanner.py - Detects raw swing points
    2. event_scanner.py - Detects BOS/CHoCH events from swings  
    3. phase_analyzer.py - Classifies market phases from events
    """
    try:
        from backend import data_fetcher
        from backend.chart.scanners.universal_structure.swing_scanner import detect_swing_structure
        from backend.chart.scanners.universal_structure.event_scanner import EventScanner, EventScannerConfig
        from backend.chart.scanners.universal_structure.phase_analyzer import PhaseAnalyzer, PhaseAnalyzerConfig
        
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
            ohlcv = await data_fetcher.fetch_ohlcv_data(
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
        
        # Stage 2: Event Scanner - Detect BOS/CHoCH
        print(f"\n[STAGE 2] EVENT SCANNER - Detecting structural events...")
        event_scanner = EventScanner(EventScannerConfig(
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
                events = event_scanner.process_scan(chunk_data, chart_data_by_tf={tf: chart_data_by_tf.get(tf, {})})
                # Events accumulate in scanner's internal state
            
            # Final scan with all data
            full_data = {tf: swings}
            tf_events = event_scanner.process_scan(full_data, chart_data_by_tf={tf: chart_data_by_tf.get(tf, {})})
        
        # Get all accumulated events from scanner
        events = event_scanner.all_events
        print(f"  Total events detected: {len(events)}")
        
        # Stage 3: Phase Analyzer - Classify market phases
        print(f"\n[STAGE 3] PHASE ANALYZER - Classifying market phases...")
        phase_analyzer = PhaseAnalyzer(PhaseAnalyzerConfig(
            lookback_window=5,
            confidence_threshold=0.6
        ))
        
        phases_by_tf = phase_analyzer.analyze(events)
        
        print("\n" + "="*80)
        print("PIPELINE COMPLETE")
        print("="*80 + "\n")
        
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
                        "structure": s.get("structure")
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
                        "end_timestamp": p.end_timestamp,
                        "bullish_events": p.bullish_events,
                        "bearish_events": p.bearish_events
                    }
                    for p in phases
                ]
                for tf, phases in phases_by_tf.items()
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


