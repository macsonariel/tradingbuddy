"""Market Snapshot Builder - build final aggregated snapshot (NO BIAS)."""
from typing import List, Optional

from ..schemas import (
    Candle, MarketSnapshot, MultiTimeframeSnapshot,
    SwingPoint, StructureBreak, ProtectedLevel,
    PriceRange, LiquidityPool, LiquiditySweep, FairValueGap
)
from .structure_aggregator import StructureAggregator
from .liquidity_aggregator import LiquidityAggregator
from .range_aggregator import RangeAggregator

# Import event tracker from core
from backend.chart.engines.core.trackers import collect_recent_events


class MarketSnapshotBuilder:
    """Build final market snapshot.
    
    NO BIAS - only aggregates facts.
    """
    
    def __init__(self):
        self.structure_agg = StructureAggregator()
        self.liquidity_agg = LiquidityAggregator()
        self.range_agg = RangeAggregator()
    
    def build(
        self,
        symbol: str,
        timeframe: str,
        current_price: float,
        timestamp: int,
        swings: List[SwingPoint],
        structure_breaks: List[StructureBreak],
        protected_levels: List[ProtectedLevel],
        ranges: List[PriceRange],
        liquidity_pools: List[LiquidityPool],
        sweeps: List[LiquiditySweep],
        fvgs: List[FairValueGap],
        volatility_state: str = "normal",
        current_index: Optional[int] = None
    ) -> MarketSnapshot:
        """Build complete market snapshot."""
        # Get active range
        active_range = self.range_agg.get_active_range(ranges)
        in_range = active_range is not None
        
        # Determine value zone
        value_zone = self._determine_value_zone(current_price, active_range)
        
        # Collect recent events ("What just happened?")
        recent_events = collect_recent_events(
            structure_breaks=structure_breaks,
            character_changes=None,  # PA engine doesn't have separate CHoCH list
            sweeps=sweeps,
            fvgs=fvgs,
            max_events=10,
            current_index=current_index
        )
        
        return MarketSnapshot(
            symbol=symbol,
            timeframe=timeframe,
            timestamp=timestamp,
            current_price=current_price,
            swings=swings,
            structure_breaks=structure_breaks,
            protected_levels=protected_levels,
            ranges=ranges,
            active_range=active_range,
            liquidity_pools=liquidity_pools,
            recent_sweeps=self.liquidity_agg.get_recent_sweeps(sweeps),
            fair_value_gaps=fvgs,
            recent_events=recent_events,
            in_range=in_range,
            value_zone=value_zone,
            volatility_state=volatility_state
        )
    
    def _determine_value_zone(
        self,
        price: float,
        active_range: Optional[PriceRange]
    ) -> str:
        """Determine current value zone."""
        if not active_range:
            return "equilibrium"
        
        if price >= active_range.premium_zone:
            return "premium"
        elif price <= active_range.discount_zone:
            return "discount"
        return "equilibrium"
