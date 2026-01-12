"""Trendline Liquidity Detector - Delegates to Core Engine.

REFACTORED: This module now delegates trendline liquidity detection 
to the Core engine's trend liquidity detection.

PA Engine adds:
- Trendline-specific liquidity classification
- PA-specific schema conversion
"""
from typing import List, Optional

from backend.chart.engines.price_action_engine.engine.schemas import SwingPoint, LiquidityPool
from backend.chart.engines.price_action_engine.engine.utils import generate_id


def _convert_pa_swing_to_core(swing: SwingPoint):
    """Convert PA SwingPoint to Core SwingPoint format."""
    from backend.chart.engines.core.schemas.swing import SwingPoint as CoreSwing
    return CoreSwing(
        id=swing.id,
        index=swing.index() if callable(swing.index) else swing.index,
        timestamp=swing.timestamp() if callable(swing.timestamp) else swing.timestamp,
        price=swing.price() if callable(swing.price) else swing.price,
        kind=swing.kind if isinstance(swing.kind, str) else swing.kind.value if hasattr(swing.kind, 'value') else str(swing.kind),
        strength=getattr(swing, 'strength', 0.5),
        label=getattr(swing, 'label', ''),
        timeframe=getattr(swing, 'timeframe', ''),
        degree=getattr(swing, 'degree', 'internal'),
    )


def _convert_core_pool_to_pa(core_pool) -> LiquidityPool:
    """Convert Core LiquidityPool to PA LiquidityPool format."""
    # Map Core's pool_type to PA's type field
    pool_type = getattr(core_pool, 'pool_type', 'trend')
    side = getattr(core_pool, 'side', '')
    
    # Classify as trendline type based on side
    if 'buy' in side.lower():
        pa_type = 'trendline_highs'
    else:
        pa_type = 'trendline_lows'
    
    return LiquidityPool(
        id=core_pool.id,
        type=pa_type,
        price=core_pool.price,
        swing_ids=getattr(core_pool, 'swing_ids', []),
        touch_count=len(getattr(core_pool, 'swing_ids', [])),
        strength=getattr(core_pool, 'strength', 0.5),
        first_timestamp=getattr(core_pool, 'timestamp', 0),
        last_timestamp=getattr(core_pool, 'timestamp', 0),
        timeframe=core_pool.timeframe,
    )


class TrendlineLiquidityDetector:
    """Detect liquidity along trendlines by delegating to Core engine.
    
    This class acts as an adapter, using Core's LiquidityDetector.detect_trend_liquidity
    and converting its output to PA Engine's schema format.
    
    PA Engine specific features:
    - Trendline-specific type classification
    """
    
    def detect(
        self,
        swings: List[SwingPoint],
        timeframe: str,
        structure_breaks: Optional[List] = None
    ) -> List[LiquidityPool]:
        """Detect trendline liquidity pools using Core engine.
        
        Converts PA swings to Core format, runs Core's trend liquidity detector,
        then converts results back to PA format.
        """
        from backend.chart.engines.core.detectors.liquidity_detector import LiquidityDetector as CoreLiquidityDetector
        
        if len(swings) < 2:
            return []
        
        # Convert PA swings to Core swings
        core_swings = [_convert_pa_swing_to_core(s) for s in swings]
        
        # Run Core's trend liquidity detector
        core_detector = CoreLiquidityDetector()
        
        # If no structure breaks provided, just return empty (need context for trend)
        if not structure_breaks:
            return []
        
        core_pools = core_detector.detect_trend_liquidity(core_swings, structure_breaks, timeframe)
        
        # Convert to PA format
        pa_pools = [_convert_core_pool_to_pa(pool) for pool in core_pools]
        
        return pa_pools


def detect_trendline_liquidity(
    swings: List[SwingPoint],
    timeframe: str,
    structure_breaks: Optional[List] = None
) -> List[LiquidityPool]:
    """Functional API for trendline liquidity detection."""
    detector = TrendlineLiquidityDetector()
    return detector.detect(swings, timeframe, structure_breaks)
