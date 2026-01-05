"""Equal Level Detector - detect equal highs/lows

DETECTOR CONTRACT:
- FACT DETECTION ONLY
- NO interpretation
- NO phase decisions
"""
from dataclasses import dataclass
from typing import List, Optional

from backend.chart.engines.price_action_engine.engine.schemas import SwingPoint, LiquidityPool
from backend.chart.engines.price_action_engine.engine.utils import generate_id


@dataclass
class EqualLevelConfig:
    """Configuration for equal level detection."""
    tolerance_percent: float = 0.001
    min_touches: int = 2


class EqualLevelDetector:
    """Detect equal highs and equal lows.
    
    CONTRACT: DETECT ONLY
    - Input: SwingPoints
    - Output: LiquidityPool list
    - NO interpretation
    """
    
    def __init__(self, config: Optional[EqualLevelConfig] = None):
        self.config = config or EqualLevelConfig()
    
    def detect(
        self,
        swings: List[SwingPoint],
        timeframe: str
    ) -> List[LiquidityPool]:
        """Detect equal highs and lows."""
        pools: List[LiquidityPool] = []
        
        # Detect equal highs
        highs = [s for s in swings if s.kind == "high" and s.valid]
        pools.extend(self._find_equal_levels(highs, "equal_highs", timeframe))
        
        # Detect equal lows
        lows = [s for s in swings if s.kind == "low" and s.valid]
        pools.extend(self._find_equal_levels(lows, "equal_lows", timeframe))
        
        return pools
    
    def _find_equal_levels(
        self,
        swings: List[SwingPoint],
        pool_type: str,
        timeframe: str
    ) -> List[LiquidityPool]:
        """Find clusters of equal price levels."""
        if len(swings) < self.config.min_touches:
            return []
        
        pools: List[LiquidityPool] = []
        sorted_swings = sorted(swings, key=lambda s: s.price)
        
        # Group by similar price
        groups: List[List[SwingPoint]] = []
        current_group: List[SwingPoint] = [sorted_swings[0]]
        
        for i in range(1, len(sorted_swings)):
            group_avg = sum(s.price for s in current_group) / len(current_group)
            threshold = group_avg * self.config.tolerance_percent
            
            if abs(sorted_swings[i].price - group_avg) <= threshold:
                current_group.append(sorted_swings[i])
            else:
                if len(current_group) >= self.config.min_touches:
                    groups.append(current_group)
                current_group = [sorted_swings[i]]
        
        if len(current_group) >= self.config.min_touches:
            groups.append(current_group)
        
        # Create pools from groups
        for group in groups:
            avg_price = sum(s.price for s in group) / len(group)
            avg_strength = sum(s.strength for s in group) / len(group)
            swing_ids = [s.id for s in group]
            
            pools.append(LiquidityPool(
                id=generate_id("lp"),
                type=pool_type,
                price=avg_price,
                swing_ids=swing_ids,
                touch_count=len(group),
                strength=min(1.0, avg_strength * len(group) / 2),
                first_timestamp=min(s.timestamp for s in group),
                last_timestamp=max(s.timestamp for s in group),
                timeframe=timeframe
            ))
        
        return pools


def detect_equal_levels(
    swings: List[SwingPoint],
    timeframe: str,
    config: Optional[EqualLevelConfig] = None
) -> List[LiquidityPool]:
    """Functional API for equal level detection."""
    detector = EqualLevelDetector(config)
    return detector.detect(swings, timeframe)
