"""Equal Level Detector - Delegates to Core Engine.

REFACTORED: This module now delegates equal level detection to the Core engine
(range liquidity detection) to ensure consistent liquidity detection across all engines.

PA Engine adds:
- Custom tolerance and touch count configuration
- PA-specific schema conversion
"""
from dataclasses import dataclass
from typing import List, Optional

from backend.chart.engines.price_action_engine.engine.schemas import SwingPoint, LiquidityPool
from backend.chart.engines.price_action_engine.engine.utils import generate_id


@dataclass
class EqualLevelConfig:
    """Configuration for equal level detection.
    
    PA Engine specific config that maps to Core's range liquidity detection.
    """
    tolerance_percent: float = 0.001  # Max price difference for equal levels
    min_touches: int = 2              # Minimum touches to form a cluster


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
    pool_type = getattr(core_pool, 'pool_type', 'range')
    if pool_type == 'range':
        # Determine if equal_highs or equal_lows based on side
        side = getattr(core_pool, 'side', '')
        pool_type = 'equal_highs' if 'buy' in side.lower() else 'equal_lows'
    
    return LiquidityPool(
        id=core_pool.id,
        type=pool_type,
        price=core_pool.price,
        swing_ids=getattr(core_pool, 'swing_ids', []),
        touch_count=getattr(core_pool, 'touch_count', len(getattr(core_pool, 'swing_ids', []))),
        strength=getattr(core_pool, 'strength', 0.5),
        first_timestamp=getattr(core_pool, 'timestamp', 0),
        last_timestamp=getattr(core_pool, 'timestamp', 0),
        timeframe=core_pool.timeframe,
    )


class EqualLevelDetector:
    """Detect equal highs and equal lows by delegating to Core engine.
    
    This class acts as an adapter, using Core's LiquidityDetector.detect_range_liquidity
    and converting its output to PA Engine's schema format.
    
    PA Engine specific features:
    - Configurable tolerance percentage
    - Minimum touch count filtering
    """
    
    def __init__(self, config: Optional[EqualLevelConfig] = None):
        self.config = config or EqualLevelConfig()
    
    def detect(
        self,
        swings: List[SwingPoint],
        timeframe: str
    ) -> List[LiquidityPool]:
        """Detect equal highs and lows using Core engine.
        
        Converts PA swings to Core format, runs Core's range liquidity detector,
        then converts results back to PA format.
        """
        from backend.chart.engines.core.detectors.liquidity_detector import LiquidityDetector as CoreLiquidityDetector
        from backend.chart.engines.core.detectors.liquidity_detector import LiquidityConfig
        
        if len(swings) < self.config.min_touches:
            return []
        
        # Filter valid swings only
        valid_swings = [s for s in swings if getattr(s, 'valid', True)]
        if len(valid_swings) < self.config.min_touches:
            return []
        
        # Convert PA swings to Core swings
        core_swings = [_convert_pa_swing_to_core(s) for s in valid_swings]
        
        # Run Core's range liquidity detector (equal levels)
        core_config = LiquidityConfig(
            equal_threshold_pct=self.config.tolerance_percent,
            min_touch_count=self.config.min_touches
        )
        core_detector = CoreLiquidityDetector(config=core_config)
        core_pools = core_detector.detect_range_liquidity(core_swings, timeframe)
        
        # Convert to PA format
        pa_pools = [_convert_core_pool_to_pa(pool) for pool in core_pools]
        
        return pa_pools


def detect_equal_levels(
    swings: List[SwingPoint],
    timeframe: str,
    config: Optional[EqualLevelConfig] = None
) -> List[LiquidityPool]:
    """Functional API for equal level detection."""
    detector = EqualLevelDetector(config)
    return detector.detect(swings, timeframe)
