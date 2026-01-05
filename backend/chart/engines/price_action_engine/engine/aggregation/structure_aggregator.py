"""Structure Aggregator - combine structure facts (NO BIAS)."""
from typing import List

from ..schemas import StructureBreak, ProtectedLevel


class StructureAggregator:
    """Aggregate structure information.
    
    NO BIAS - only combines facts.
    """
    
    def aggregate_breaks(
        self,
        htf_breaks: List[StructureBreak],
        ltf_breaks: List[StructureBreak]
    ) -> List[StructureBreak]:
        """Aggregate structure breaks from multiple timeframes."""
        all_breaks = htf_breaks + ltf_breaks
        return sorted(all_breaks, key=lambda b: b.break_timestamp)
    
    def aggregate_levels(
        self,
        htf_levels: List[ProtectedLevel],
        ltf_levels: List[ProtectedLevel]
    ) -> List[ProtectedLevel]:
        """Aggregate protected levels from multiple timeframes."""
        all_levels = htf_levels + ltf_levels
        return sorted(all_levels, key=lambda l: l.timestamp)
    
    def get_unbroken_levels(
        self,
        levels: List[ProtectedLevel]
    ) -> List[ProtectedLevel]:
        """Get only unbroken protected levels."""
        return [l for l in levels if not l.broken]
