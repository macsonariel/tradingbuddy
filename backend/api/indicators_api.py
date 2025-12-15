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

# Import Python detection modules
from testing.indicators.swing_detection import detect_swing_structure
from testing.indicators.phase_detection import detect_market_phases
from testing.indicators.momentum_detection import calculate_momentum
from testing.indicators.volume_detection import calculate_volume_analysis, VolumeConfig
from testing.indicators.ema_indicator import calculate_double_ema, EMAConfig
from testing.indicators.consolidation_zones import calculate_consolidation_zones, ConsolidationConfig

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
    detectMicro: bool = True  # Default to True - always detect micro swings from current TF


class PhaseDetectionRequest(BaseModel):
    """Phase detection request model"""
    chartData: ChartDataRequest  # Required - chart data with OHLCV
    emaData: Optional[Dict[str, Any]] = None  # Optional - EMA data with ema1 and ema2 arrays
    consolidationZones: Optional[Dict[str, Any]] = None  # Optional - consolidation zones with zones array
    options: Optional[Dict[str, Any]] = None


class MomentumDetectionRequest(BaseModel):
    """Momentum detection request model"""
    chartData: ChartDataRequest
    lookback: int = 5
    momentum_threshold: Optional[float] = None
    neutral_threshold: Optional[float] = None
    use_adaptive_thresholds: bool = True
    min_score: float = 0.3  # Minimum score to highlight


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
        # Macro swings = next higher TF, Micro swings = current TF
        swings = detect_swing_structure(
            chart_data=chart_data,
            timeframe=request.timeframe,
            is_higher_tf=request.isHigherTF,  # Deprecated but kept for compatibility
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
        raise HTTPException(status_code=500, detail=f"Swing detection error: {str(e)}")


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
        from testing.indicators.phase_detection import PhaseConfig, detect_market_phases
        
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
            print(f"Sample swings: {[{'keys': list(s.keys()) if isinstance(s, dict) else 'NOT_DICT', 'type': s.get('type', 'MISSING') if isinstance(s, dict) else 'N/A'} for s in swings[:3]]}")
            raise HTTPException(status_code=500, detail=f"Phase detection error: {error_msg}")
        except Exception as e:
            import traceback
            error_traceback = traceback.format_exc()
            print(f"Phase detection error traceback:\n{error_traceback}")
            print(f"Sample swings: {[{'keys': list(s.keys()) if isinstance(s, dict) else 'NOT_DICT'} for s in swings[:3]]}")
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
        
        # Call Python momentum detection
        momentum_results = calculate_momentum(
            chart_data,
            lookback=request.lookback,
            momentum_threshold=request.momentum_threshold,
            neutral_threshold=request.neutral_threshold,
            use_swings=False,  # Use candlestick data
            use_adaptive_thresholds=request.use_adaptive_thresholds,
            use_signed_score=False,
            use_sigmoid_scaling=True,
            chart_data=chart_data
        )
        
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


@router.get("/health")
async def health_check():
    """Health check for indicators API"""
    return {"status": "healthy", "service": "indicators-api"}

