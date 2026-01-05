"""Liquidity Aggregator - combine liquidity facts (NO BIAS)."""
from typing import List

from ..schemas import LiquidityPool, LiquiditySweep


class LiquidityAggregator:
    """Aggregate liquidity information.
    
    NO BIAS - only combines facts.
    """
    
    def aggregate_pools(
        self,
        pools: List[LiquidityPool]
    ) -> List[LiquidityPool]:
        """Aggregate and deduplicate liquidity pools."""
        # Sort by price and remove duplicates
        unique_pools = {}
        for pool in pools:
            key = f"{pool.type}_{pool.price:.2f}"
            if key not in unique_pools or pool.strength > unique_pools[key].strength:
                unique_pools[key] = pool
        
        return list(unique_pools.values())
    
    def get_unswept_pools(
        self,
        pools: List[LiquidityPool]
    ) -> List[LiquidityPool]:
        """Get only unswept liquidity pools."""
        return [p for p in pools if not p.swept]
    
    def get_recent_sweeps(
        self,
        sweeps: List[LiquiditySweep],
        limit: int = 5
    ) -> List[LiquiditySweep]:
        """Get most recent sweeps."""
        sorted_sweeps = sorted(sweeps, key=lambda s: s.timestamp, reverse=True)
        return sorted_sweeps[:limit]
