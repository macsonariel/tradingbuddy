"""State Machine - Market State Definitions.

Pure enums and structural rules. Concept-agnostic.
These states represent universal market conditions that
any trading concept (ICT, SMC, PA) can map to.
"""
from enum import Enum, auto
from dataclasses import dataclass, field
from typing import Optional, List
from datetime import datetime


class MarketState(Enum):
    """Universal market states - concept agnostic."""
    
    # Neutral / Unclear
    NEUTRAL = auto()           # No clear direction or structure
    
    # Structure States
    STRUCTURE_SHIFT = auto()   # Structure has changed direction
    TREND_CONFIRMED = auto()   # Trend direction confirmed
    
    # Continuation States
    PULLBACK = auto()          # Price retracing against trend
    CONTINUATION = auto()      # Trend resuming after pullback
    
    # Exhaustion States
    EXHAUSTION = auto()        # Trend losing momentum
    REVERSAL_SETUP = auto()    # Potential reversal forming
    
    # Special States
    RANGING = auto()           # Sideways consolidation
    BREAKOUT = auto()          # Breaking out of range
    
    @property
    def is_bullish_context(self) -> bool:
        """Check if state typically occurs in bullish context."""
        return self in {
            MarketState.TREND_CONFIRMED,
            MarketState.CONTINUATION,
            MarketState.BREAKOUT
        }
    
    @property
    def is_transitional(self) -> bool:
        """Check if state represents a transitional phase."""
        return self in {
            MarketState.STRUCTURE_SHIFT,
            MarketState.PULLBACK,
            MarketState.EXHAUSTION,
            MarketState.REVERSAL_SETUP
        }


class MarketBias(Enum):
    """Directional bias derived from state."""
    BULLISH = auto()
    BEARISH = auto()
    NEUTRAL = auto()


class MarketPhase(Enum):
    """Higher-level market phase."""
    ACCUMULATION = auto()   # Building positions
    MARKUP = auto()         # Trending up
    DISTRIBUTION = auto()   # Distributing positions
    MARKDOWN = auto()       # Trending down


@dataclass
class StateSnapshot:
    """Immutable snapshot of interpreter state at a point in time."""
    state: MarketState
    bias: MarketBias
    phase: MarketPhase
    timestamp: int
    confidence: float = 0.5
    reason: str = ""
    
    def to_dict(self) -> dict:
        return {
            'state': self.state.name,
            'bias': self.bias.name,
            'phase': self.phase.name,
            'timestamp': self.timestamp,
            'confidence': self.confidence,
            'reason': self.reason
        }


@dataclass
class StateHistory:
    """Tracks state changes over time."""
    snapshots: List[StateSnapshot] = field(default_factory=list)
    max_history: int = 100
    
    def add(self, snapshot: StateSnapshot):
        """Add a new state snapshot."""
        self.snapshots.append(snapshot)
        if len(self.snapshots) > self.max_history:
            self.snapshots = self.snapshots[-self.max_history:]
    
    @property
    def current(self) -> Optional[StateSnapshot]:
        """Get current state snapshot."""
        return self.snapshots[-1] if self.snapshots else None
    
    @property
    def previous(self) -> Optional[StateSnapshot]:
        """Get previous state snapshot."""
        return self.snapshots[-2] if len(self.snapshots) > 1 else None
    
    def time_in_current_state(self, current_timestamp: int) -> int:
        """Get milliseconds spent in current state."""
        if not self.current:
            return 0
        return current_timestamp - self.current.timestamp
