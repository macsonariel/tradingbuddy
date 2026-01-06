"""Liquidity Detector - Detect liquidity pools and sweeps.

CONTRACT:
- FACT DETECTION ONLY
- NO interpretation
"""
from typing import List, Optional

from backend.chart.engines.core.schemas import SwingPoint, Candle, LiquidityPool, LiquiditySweep


def generate_id(prefix: str) -> str:
    import time
    import random
    return f"{prefix}_{int(time.time() * 1000) % 1000000}_{random.randint(100, 999)}"


class LiquidityDetector:
    """Detect liquidity pools and sweeps.
    
    Pools form at:
    - Equal highs (buy-side liquidity)
    - Equal lows (sell-side liquidity)
    
    Sweeps occur when price takes out a pool.
    """
    
    def __init__(self, equal_threshold_pct: float = 0.002):
        self.equal_threshold_pct = equal_threshold_pct
    
    def detect_pools(
        self,
        swings: List[SwingPoint],
        timeframe: str
    ) -> List[LiquidityPool]:
        """Detect liquidity pools at equal highs/lows."""
        pools: List[LiquidityPool] = []
        
        highs = [s for s in swings if s.kind == "high"]
        lows = [s for s in swings if s.kind == "low"]
        
        # Find equal highs (buy-side liquidity)
        pools.extend(self._find_equal_levels(highs, "buy_side", timeframe))
        
        # Find equal lows (sell-side liquidity)
        pools.extend(self._find_equal_levels(lows, "sell_side", timeframe))
        
        return pools
    
    def _find_equal_levels(
        self,
        swings: List[SwingPoint],
        liquidity_type: str,
        timeframe: str
    ) -> List[LiquidityPool]:
        """Find clusters of equal price levels."""
        if not swings:
            return []
        
        pools = []
        used_ids = set()
        
        for i, sw1 in enumerate(swings):
            if sw1.id in used_ids:
                continue
            
            cluster = [sw1]
            tolerance = sw1.price * self.equal_threshold_pct
            
            for sw2 in swings[i + 1:]:
                if sw2.id in used_ids:
                    continue
                if abs(sw2.price - sw1.price) <= tolerance:
                    cluster.append(sw2)
            
            if len(cluster) >= 2:
                # Found equal levels
                avg_price = sum(s.price for s in cluster) / len(cluster)
                pools.append(LiquidityPool(
                    id=generate_id("lp"),
                    price=avg_price,
                    kind=sw1.kind,
                    liquidity_type=liquidity_type,
                    swing_ids=[s.id for s in cluster],
                    timestamp=cluster[-1].timestamp,
                    index=cluster[-1].index,
                    timeframe=timeframe
                ))
                for s in cluster:
                    used_ids.add(s.id)
        
        return pools
    
    def detect_sweeps(
        self,
        candles: List[Candle],
        pools: List[LiquidityPool],
        timeframe: str
    ) -> List[LiquiditySweep]:
        """Detect when pools are swept."""
        sweeps: List[LiquiditySweep] = []
        
        for pool in pools:
            if pool.swept:
                continue
            
            for i, candle in enumerate(candles):
                if candle.timestamp <= pool.timestamp:
                    continue
                
                swept = False
                if pool.kind == "low" and candle.low < pool.price:
                    swept = True
                    depth = pool.price - candle.low
                elif pool.kind == "high" and candle.high > pool.price:
                    swept = True
                    depth = candle.high - pool.price
                
                if swept:
                    pool.swept = True
                    pool.sweep_timestamp = candle.timestamp
                    
                    sweeps.append(LiquiditySweep(
                        id=generate_id("sw"),
                        pool_id=pool.id,
                        sweep_price=candle.low if pool.kind == "low" else candle.high,
                        direction="down" if pool.kind == "low" else "up",
                        sweep_index=i,
                        sweep_timestamp=candle.timestamp,
                        depth=depth,
                        timeframe=timeframe
                    ))
                    break
        
        return sweeps


def detect_liquidity(
    candles: List[Candle],
    swings: List[SwingPoint],
    timeframe: str
) -> tuple:
    """Functional API for liquidity detection.
    
    Returns:
        Tuple of (pools, sweeps)
    """
    detector = LiquidityDetector()
    pools = detector.detect_pools(swings, timeframe)
    sweeps = detector.detect_sweeps(candles, pools, timeframe)
    return pools, sweeps
