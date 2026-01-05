"""Range Aggregator - combine range facts (NO BIAS)."""
from typing import List, Optional

from ..schemas import PriceRange


class RangeAggregator:
    """Aggregate range information.
    
    NO BIAS - only combines facts.
    """
    
    def aggregate_ranges(
        self,
        htf_ranges: List[PriceRange],
        ltf_ranges: List[PriceRange]
    ) -> List[PriceRange]:
        """Aggregate ranges from multiple timeframes."""
        all_ranges = htf_ranges + ltf_ranges
        return sorted(all_ranges, key=lambda r: r.start_timestamp)
    
    def get_active_range(
        self,
        ranges: List[PriceRange]
    ) -> Optional[PriceRange]:
        """Get the currently active range."""
        active = [r for r in ranges if r.active]
        if not active:
            return None
        # Return most recent active range
        return max(active, key=lambda r: r.start_timestamp)
    
    def get_overlapping_ranges(
        self,
        htf_ranges: List[PriceRange],
        ltf_ranges: List[PriceRange]
    ) -> List[PriceRange]:
        """Get LTF ranges that overlap with HTF ranges."""
        overlapping = []
        
        for ltf in ltf_ranges:
            for htf in htf_ranges:
                # Check overlap
                if ltf.high >= htf.low and ltf.low <= htf.high:
                    overlapping.append(ltf)
                    break
        
        return overlapping
