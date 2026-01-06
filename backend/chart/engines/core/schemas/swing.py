"""Swing - Swing point data models with External/Internal classification."""
from dataclasses import dataclass, field
from typing import Optional, Literal
from enum import Enum


class SwingKind(str, Enum):
    """Type of swing point."""
    HIGH = "high"
    LOW = "low"


class SwingDegree(str, Enum):
    """Swing degree - defines structural significance.
    
    - EXTERNAL: Defines the structural boundary (box ceiling/floor)
    - INTERNAL: Inside the current structural box
    """
    EXTERNAL = "external"
    INTERNAL = "internal"


@dataclass
class SwingPoint:
    """A swing point (turning point) in price action.
    
    Swings are turning point FACTS. They do not interpret trend.
    
    Key Fields:
    - kind: HIGH or LOW
    - degree: EXTERNAL (structural boundary) or INTERNAL (inside box)
    - label: HH, HL, LH, LL (set by classifier)
    
    External swings define the "box" - the structural range.
    Internal swings form inside that box and don't change structure on their own.
    """
    id: str
    index: int                      # Candle index
    timestamp: int                  # Unix timestamp (ms)
    price: float
    kind: str                       # "high" or "low"
    degree: str = "internal"        # "external" or "internal"
    strength: float = 0.0           # 0.0 - 1.0 prominence score
    label: Optional[str] = None     # HH, HL, LH, LL
    valid: bool = True              # False if invalidated
    timeframe: str = ""
    
    def __post_init__(self):
        """Validate kind and degree values."""
        if self.kind not in ("high", "low"):
            raise ValueError(f"Invalid kind: {self.kind}")
        if self.degree not in ("external", "internal"):
            raise ValueError(f"Invalid degree: {self.degree}")
    
    @property
    def is_external(self) -> bool:
        """True if this swing defines structural boundary."""
        return self.degree == "external"
    
    @property
    def is_internal(self) -> bool:
        """True if this swing is inside structural box."""
        return self.degree == "internal"
    
    @property
    def is_high(self) -> bool:
        return self.kind == "high"
    
    @property
    def is_low(self) -> bool:
        return self.kind == "low"


# Convenience type aliases
ExternalSwing = SwingPoint  # When degree="external"
InternalSwing = SwingPoint  # When degree="internal"
