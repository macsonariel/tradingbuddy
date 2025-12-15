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
    swings: List[Dict[str, Any]]
    chartData: Optional[ChartDataRequest] = None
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
    Detect market phases from swing points
    
    Args:
        request: PhaseDetectionRequest with swings array, optional chartData, and optional options
    
    Returns:
        Array of phase objects with type, startIndex, endIndex, confidence
    """
    try:
        from testing.indicators.phase_detection import PhaseConfig, detect_market_phases
        
        # Prepare swings for phase detection
        swings = request.swings
        
        # Prepare chart data if provided
        chart_data = None
        if request.chartData:
            chart_data = {
                "x": request.chartData.x,
                "open": request.chartData.open,
                "high": request.chartData.high,
                "low": request.chartData.low,
                "close": request.chartData.close,
                "volume": request.chartData.volume or []
            }
        
        # Create config from options (basic phase detection)
        options = request.options or {}
        config = PhaseConfig(
            verbose=options.get("verbose", True)  # Enable verbose by default for debugging
        )
        
        # Call Python phase detection
        try:
            # Log first few swings for debugging
            if config.verbose:
                print(f"Phase detection - First 3 swings: {[{'index': s.get('index'), 'type': s.get('type'), 'structure': s.get('structure'), 'swingType': s.get('swingType')} for s in swings[:3]]}")
            
            phase_results = detect_market_phases(swings, chart_data=chart_data, config=config)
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
        
        # Phase results already have startIndex and endIndex as swing indices
        # (The phase detection works directly with swing indices)
        # Just ensure they're valid and return the results
        converted_phases = []
        for phase_result in phase_results:
            phase_type = phase_result.get("type", "Uptrend")
            start_swing_idx = phase_result.get("startIndex", 0)
            end_swing_idx = phase_result.get("endIndex", 0)
            confidence = phase_result.get("confidence", 0.7)
            
            # Ensure valid swing indices
            if (start_swing_idx >= 0 and end_swing_idx >= 0 and 
                start_swing_idx < len(swings) and end_swing_idx < len(swings) and 
                end_swing_idx >= start_swing_idx):
                phase_dict = {
                    "type": phase_type,
                    "startIndex": start_swing_idx,
                    "endIndex": end_swing_idx,
                    "confidence": float(confidence),
                    "layer": phase_result.get("layer", "macro")  # Preserve layer info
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


@router.get("/health")
async def health_check():
    """Health check for indicators API"""
    return {"status": "healthy", "service": "indicators-api"}

