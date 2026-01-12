"""Liquidity Sweep Detector - Delegates to Core Engine.

REFACTORED: This module now delegates sweep detection to the Core engine
to ensure consistent liquidity sweep detection across all engines.

PA Engine adds:
- Reversal confirmation logic
- Custom sweep type classification (stop_hunt vs breakout)
- PA-specific schema conversion
"""
from dataclasses import dataclass
from typing import List, Optional

from backend.chart.engines.price_action_engine.engine.schemas import Candle, LiquidityPool, LiquiditySweep
from backend.chart.engines.price_action_engine.engine.utils import generate_id


@dataclass
class SweepDetectorConfig:
    """Configuration for sweep detection.
    
    PA Engine specific config for sweep classification.
    """
    min_sweep_percent: float = 0.0005  # Minimum sweep depth as percentage
    reversal_bars: int = 3              # Bars to check for reversal confirmation


def _convert_pa_candle_to_core(candle: Candle):
    """Convert PA Candle to Core Candle format."""
    from backend.chart.engines.core.schemas.candle import Candle as CoreCandle
    return CoreCandle(
        timestamp=candle.timestamp() if callable(candle.timestamp) else candle.timestamp,
        open=candle.open() if callable(candle.open) else candle.open,
        high=candle.high() if callable(candle.high) else candle.high,
        low=candle.low() if callable(candle.low) else candle.low,
        close=candle.close() if callable(candle.close) else candle.close,
        volume=candle.volume() if callable(candle.volume) else getattr(candle, 'volume', 0.0),
    )


def _convert_pa_pool_to_core(pool: LiquidityPool):
    """Convert PA LiquidityPool to Core LiquidityPool format."""
    from backend.chart.engines.core.schemas.liquidity import LiquidityPool as CorePool, LiquiditySide, LiquidityPoolType
    
    # Map PA type to Core side
    if pool.type == "equal_highs":
        side = LiquiditySide.BUY_SIDE.value
    elif pool.type == "equal_lows":
        side = LiquiditySide.SELL_SIDE.value
    else:
        side = LiquiditySide.BUY_SIDE.value if "high" in pool.type.lower() else LiquiditySide.SELL_SIDE.value
    
    return CorePool(
        id=pool.id,
        price=pool.price,
        side=side,
        pool_type=LiquidityPoolType.RANGE.value,
        swing_ids=getattr(pool, 'swing_ids', []),
        swing_degree=getattr(pool, 'swing_degree', 'external'),
        touch_count=getattr(pool, 'touch_count', 1),
        strength=getattr(pool, 'strength', 0.5),
        timestamp=getattr(pool, 'first_timestamp', 0),
        index=0,
        timeframe=pool.timeframe,
        swept=getattr(pool, 'swept', False),
    )


def _convert_core_sweep_to_pa(core_sweep, pool: LiquidityPool, sweep_type: str) -> LiquiditySweep:
    """Convert Core LiquiditySweep to PA LiquiditySweep format."""
    return LiquiditySweep(
        id=core_sweep.id,
        pool_id=core_sweep.pool_id,
        sweep_type=sweep_type,
        direction=core_sweep.direction,
        pool_price=pool.price,
        sweep_price=core_sweep.sweep_price,
        sweep_depth=round(getattr(core_sweep, 'depth', 0) / pool.price if pool.price > 0 else 0, 5),
        index=getattr(core_sweep, 'sweep_index', 0),
        timestamp=core_sweep.sweep_timestamp,
        timeframe=core_sweep.timeframe,
        reversed=getattr(core_sweep, 'rejected', False),
        reversal_confirmed=getattr(core_sweep, 'rejected', False),
    )


class LiquiditySweepDetector:
    """Detect liquidity sweep events by delegating to Core engine.
    
    This class acts as an adapter, using Core's LiquidityDetector.detect_sweeps
    and converting its output to PA Engine's schema format.
    
    PA Engine specific features:
    - Sweep type classification (stop_hunt vs breakout)
    - Reversal confirmation with configurable bar count
    """
    
    def __init__(self, config: Optional[SweepDetectorConfig] = None):
        self.config = config or SweepDetectorConfig()
    
    def detect(
        self,
        candles: List[Candle],
        pools: List[LiquidityPool],
        timeframe: str
    ) -> List[LiquiditySweep]:
        """Detect liquidity sweeps using Core engine.
        
        Converts PA data to Core format, runs Core's sweep detector,
        then converts results back to PA format with sweep classification.
        """
        from backend.chart.engines.core.detectors.liquidity_detector import LiquidityDetector as CoreLiquidityDetector
        
        if not pools:
            return []
        
        # Convert PA candles to Core candles
        core_candles = [_convert_pa_candle_to_core(c) for c in candles]
        
        # Convert PA pools to Core pools
        core_pools = [_convert_pa_pool_to_core(p) for p in pools if not getattr(p, 'swept', False)]
        
        if not core_pools:
            return []
        
        # Run Core's sweep detector
        core_detector = CoreLiquidityDetector()
        core_sweeps = core_detector.detect_sweeps(core_candles, core_pools, timeframe)
        
        # Convert to PA format with sweep classification
        pa_sweeps = []
        pool_map = {p.id: p for p in pools}
        
        for core_sweep in core_sweeps:
            pool = pool_map.get(core_sweep.pool_id)
            if not pool:
                continue
            
            # Apply PA-specific reversal confirmation
            sweep_index = getattr(core_sweep, 'sweep_index', 0)
            expected_dir = "up" if core_sweep.direction == "down" else "down"
            reversed_confirmed = self._check_reversal(candles, sweep_index, expected_dir)
            
            # Classify sweep type based on reversal
            sweep_type = "stop_hunt" if reversed_confirmed else "breakout"
            
            pa_sweep = _convert_core_sweep_to_pa(core_sweep, pool, sweep_type)
            pa_sweep.reversed = reversed_confirmed
            pa_sweep.reversal_confirmed = reversed_confirmed
            
            pa_sweeps.append(pa_sweep)
        
        return pa_sweeps
    
    def _check_reversal(
        self,
        candles: List[Candle],
        sweep_index: int,
        expected_direction: str
    ) -> bool:
        """Check if price reversed after sweep (PA-specific logic)."""
        if sweep_index + self.config.reversal_bars >= len(candles):
            return False
        
        sweep_candle = candles[sweep_index]
        next_candles = candles[sweep_index + 1:sweep_index + 1 + self.config.reversal_bars]
        
        if expected_direction == "up":
            return any(c.close > sweep_candle.close for c in next_candles)
        else:
            return any(c.close < sweep_candle.close for c in next_candles)


def detect_liquidity_sweeps(
    candles: List[Candle],
    pools: List[LiquidityPool],
    timeframe: str,
    config: Optional[SweepDetectorConfig] = None
) -> List[LiquiditySweep]:
    """Functional API for sweep detection."""
    detector = LiquiditySweepDetector(config)
    return detector.detect(candles, pools, timeframe)
