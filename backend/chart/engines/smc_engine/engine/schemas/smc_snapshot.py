"""SMC Snapshot - complete SMC analysis state."""
from dataclasses import dataclass, field
from typing import List, Optional

from backend.chart.engines.smc_engine.engine.schemas.order_block import OrderBlock
from backend.chart.engines.smc_engine.engine.schemas.breaker_block import BreakerBlock
from backend.chart.engines.smc_engine.engine.schemas.mitigation_block import MitigationBlock
from backend.chart.engines.smc_engine.engine.schemas.inducement import Inducement
from backend.chart.engines.smc_engine.engine.schemas.kill_zone import KillZone
from backend.chart.engines.smc_engine.engine.schemas.ote_zone import OTEZone


@dataclass
class SMCSnapshot:
    """Complete SMC analysis snapshot.
    
    Contains all detected SMC elements for a given timeframe.
    """
    symbol: str
    timeframe: str
    timestamp: int
    current_price: float
    
    # Order Blocks
    order_blocks: List[OrderBlock] = field(default_factory=list)
    fresh_order_blocks: List[OrderBlock] = field(default_factory=list)
    
    # Breaker Blocks  
    breaker_blocks: List[BreakerBlock] = field(default_factory=list)
    
    # Mitigation Blocks
    mitigation_blocks: List[MitigationBlock] = field(default_factory=list)
    
    # Inducement
    inducements: List[Inducement] = field(default_factory=list)
    active_inducements: List[Inducement] = field(default_factory=list)
    
    # Kill Zones
    kill_zones: List[KillZone] = field(default_factory=list)
    active_kill_zone: Optional[KillZone] = None
    
    # OTE Zones
    ote_zones: List[OTEZone] = field(default_factory=list)
    active_ote: Optional[OTEZone] = None
    
    @property
    def bullish_obs(self) -> List[OrderBlock]:
        """Get bullish (demand) order blocks."""
        return [ob for ob in self.order_blocks if ob.direction == 'bullish']
    
    @property
    def bearish_obs(self) -> List[OrderBlock]:
        """Get bearish (supply) order blocks."""
        return [ob for ob in self.order_blocks if ob.direction == 'bearish']
    
    @property
    def in_kill_zone(self) -> bool:
        """Check if currently in a kill zone."""
        return self.active_kill_zone is not None
    
    @property
    def has_active_ote(self) -> bool:
        """Check if there's an active OTE zone."""
        return self.active_ote is not None
