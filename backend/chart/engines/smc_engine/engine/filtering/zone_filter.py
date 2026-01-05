"""Zone Filter - configurable filtering for SMC zones.

Provides backend filtering while preserving full data
for frontend adjustment.
"""
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Any, Optional
from backend.chart.engines.smc_engine.engine.schemas import OrderBlock


@dataclass
class ZoneFilterConfig:
    """Configuration for zone filtering."""
    min_confidence: float = 40.0       # Minimum confidence score (0-100)
    only_fresh: bool = False           # Only show unmitigated zones
    max_distance_pct: float = 10.0     # Max % distance from current price (0 = no limit)
    max_zones_per_type: int = 10       # Max zones per type (0 = no limit)
    max_age_candles: int = 0           # Max candle age (0 = no limit)
    min_touches: int = 0               # Minimum touches
    max_touches: int = 0               # Maximum touches (0 = no limit)
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class FilterResult:
    """Result of filtering operation."""
    filtered: List[Any]        # Zones that passed the filter
    excluded: List[Any]        # Zones that were filtered out
    total_count: int           # Total before filtering
    filtered_count: int        # Count after filtering
    filter_stats: Dict[str, int]  # Why zones were excluded
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'filtered': self.filtered,
            'excluded_count': len(self.excluded),
            'total_count': self.total_count,
            'filtered_count': self.filtered_count,
            'filter_stats': self.filter_stats
        }


class ZoneFilter:
    """Filters SMC zones based on configurable criteria."""
    
    def __init__(self, config: Optional[ZoneFilterConfig] = None):
        self.config = config or ZoneFilterConfig()
    
    def filter_order_blocks(
        self,
        order_blocks: List[OrderBlock],
        current_price: float,
        current_index: int
    ) -> FilterResult:
        """Filter Order Blocks based on config.
        
        Returns both filtered and excluded zones for frontend tracking.
        """
        filtered = []
        excluded = []
        stats = {
            'low_confidence': 0,
            'mitigated': 0,
            'too_far': 0,
            'too_old': 0,
            'touch_limit': 0,
            'count_limit': 0
        }
        
        # Sort by confidence for top-N limiting
        sorted_obs = sorted(
            order_blocks, 
            key=lambda ob: getattr(ob, 'strength', 0.5),
            reverse=True
        )
        
        demand_count = 0
        supply_count = 0
        
        for ob in sorted_obs:
            excluded_reason = None
            
            # Confidence filter
            confidence = getattr(ob, 'strength', 0.5) * 100
            if confidence < self.config.min_confidence:
                excluded_reason = 'low_confidence'
            
            # Freshness filter
            elif self.config.only_fresh and ob.status != 'fresh':
                excluded_reason = 'mitigated'
            
            # Distance filter
            elif self.config.max_distance_pct > 0:
                distance_pct = abs(ob.midpoint - current_price) / current_price * 100
                if distance_pct > self.config.max_distance_pct:
                    excluded_reason = 'too_far'
            
            # Age filter
            elif self.config.max_age_candles > 0:
                age = current_index - ob.index
                if age > self.config.max_age_candles:
                    excluded_reason = 'too_old'
            
            # Touch limit filter
            elif self.config.max_touches > 0 and ob.touches > self.config.max_touches:
                excluded_reason = 'touch_limit'
            elif self.config.min_touches > 0 and ob.touches < self.config.min_touches:
                excluded_reason = 'touch_limit'
            
            # Count limit per type
            elif self.config.max_zones_per_type > 0:
                if ob.direction == 'bullish':
                    if demand_count >= self.config.max_zones_per_type:
                        excluded_reason = 'count_limit'
                    else:
                        demand_count += 1
                else:
                    if supply_count >= self.config.max_zones_per_type:
                        excluded_reason = 'count_limit'
                    else:
                        supply_count += 1
            
            if excluded_reason:
                excluded.append(ob)
                stats[excluded_reason] += 1
            else:
                filtered.append(ob)
        
        return FilterResult(
            filtered=filtered,
            excluded=excluded,
            total_count=len(order_blocks),
            filtered_count=len(filtered),
            filter_stats=stats
        )
    
    def filter_generic(
        self,
        items: List[Any],
        key_func: callable = lambda x: x,
        max_items: int = 0
    ) -> FilterResult:
        """Generic filter for other zone types."""
        if max_items > 0 and len(items) > max_items:
            filtered = items[:max_items]
            excluded = items[max_items:]
        else:
            filtered = items
            excluded = []
        
        return FilterResult(
            filtered=filtered,
            excluded=excluded,
            total_count=len(items),
            filtered_count=len(filtered),
            filter_stats={'count_limit': len(excluded)}
        )


# Default filter presets
FILTER_PRESETS = {
    'minimal': ZoneFilterConfig(
        min_confidence=70,
        only_fresh=True,
        max_distance_pct=5,
        max_zones_per_type=3
    ),
    'balanced': ZoneFilterConfig(
        min_confidence=50,
        only_fresh=False,
        max_distance_pct=10,
        max_zones_per_type=5
    ),
    'detailed': ZoneFilterConfig(
        min_confidence=30,
        only_fresh=False,
        max_distance_pct=20,
        max_zones_per_type=10
    ),
    'all': ZoneFilterConfig(
        min_confidence=0,
        only_fresh=False,
        max_distance_pct=0,
        max_zones_per_type=0
    )
}
