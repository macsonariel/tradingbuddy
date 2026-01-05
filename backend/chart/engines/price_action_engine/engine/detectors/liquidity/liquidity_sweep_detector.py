"""Liquidity Sweep Detector - detect sweep events

DETECTOR CONTRACT:
- FACT DETECTION ONLY
- NO interpretation
- NO phase decisions
"""
from dataclasses import dataclass
from typing import List, Optional

from backend.chart.engines.price_action_engine.engine.schemas import Candle, LiquidityPool, LiquiditySweep
from backend.chart.engines.price_action_engine.engine.utils import generate_id


@dataclass
class SweepDetectorConfig:
    """Configuration for sweep detection."""
    min_sweep_percent: float = 0.0005
    reversal_bars: int = 3


class LiquiditySweepDetector:
    """Detect liquidity sweep events.
    
    CONTRACT: DETECT ONLY
    - Input: Candles + LiquidityPools
    - Output: LiquiditySweep list
    - NO interpretation
    """
    
    def __init__(self, config: Optional[SweepDetectorConfig] = None):
        self.config = config or SweepDetectorConfig()
    
    def detect(
        self,
        candles: List[Candle],
        pools: List[LiquidityPool],
        timeframe: str
    ) -> List[LiquiditySweep]:
        """Detect liquidity sweeps."""
        sweeps: List[LiquiditySweep] = []
        
        for pool in pools:
            if pool.swept:
                continue
            
            sweep = self._check_sweep(candles, pool, timeframe)
            if sweep:
                sweeps.append(sweep)
        
        return sweeps
    
    def _check_sweep(
        self,
        candles: List[Candle],
        pool: LiquidityPool,
        timeframe: str
    ) -> Optional[LiquiditySweep]:
        """Check if a pool has been swept."""
        for i, candle in enumerate(candles):
            threshold = pool.price * self.config.min_sweep_percent
            
            if pool.type == "equal_highs":
                if candle.high > pool.price + threshold:
                    sweep_depth = (candle.high - pool.price) / pool.price
                    reversed_val = self._check_reversal(candles, i, "down")
                    
                    return LiquiditySweep(
                        id=generate_id("sw"),
                        pool_id=pool.id,
                        sweep_type="stop_hunt" if reversed_val else "breakout",
                        direction="up",
                        pool_price=pool.price,
                        sweep_price=candle.high,
                        sweep_depth=round(sweep_depth, 5),
                        index=i,
                        timestamp=candle.timestamp,
                        timeframe=timeframe,
                        reversed=reversed_val,
                        reversal_confirmed=reversed_val
                    )
                    
            elif pool.type == "equal_lows":
                if candle.low < pool.price - threshold:
                    sweep_depth = (pool.price - candle.low) / pool.price
                    reversed_val = self._check_reversal(candles, i, "up")
                    
                    return LiquiditySweep(
                        id=generate_id("sw"),
                        pool_id=pool.id,
                        sweep_type="stop_hunt" if reversed_val else "breakout",
                        direction="down",
                        pool_price=pool.price,
                        sweep_price=candle.low,
                        sweep_depth=round(sweep_depth, 5),
                        index=i,
                        timestamp=candle.timestamp,
                        timeframe=timeframe,
                        reversed=reversed_val,
                        reversal_confirmed=reversed_val
                    )
        
        return None
    
    def _check_reversal(
        self,
        candles: List[Candle],
        sweep_index: int,
        expected_direction: str
    ) -> bool:
        """Check if price reversed after sweep."""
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
