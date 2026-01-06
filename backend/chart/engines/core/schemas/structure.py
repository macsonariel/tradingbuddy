"""Structure - Structure event data models.

Neutral Terms:
- StructureBreak = Continuation (BOS in SMC)
- CharacterChange = Reversal (CHoCH in SMC)
- FailedBreak = Fakeout, trap
"""
from dataclasses import dataclass
from typing import Optional, Literal
from enum import Enum


class StructureEventType(str, Enum):
    """Type of structure event."""
    BREAK = "break"             # Continuation (BOS)
    CHARACTER_CHANGE = "choch"  # Reversal (CHoCH)
    FAILED_BREAK = "failed"     # Fakeout


@dataclass
class StructureEvent:
    """Base class for structure events."""
    id: str
    event_type: str             # "break", "choch", "failed"
    direction: str              # "up" or "down"
    level: float                # Price level that was tested
    break_price: float          # Actual break price
    break_index: int            # Candle index of break
    break_timestamp: int        # Timestamp of break
    swing_id: str               # ID of swing that was broken
    strength: float = 0.0       # 0-1 strength score
    timeframe: str = ""
    
    @property
    def is_bullish(self) -> bool:
        return self.direction == "up"
    
    @property
    def is_bearish(self) -> bool:
        return self.direction == "down"


@dataclass
class StructureBreak(StructureEvent):
    """Structure Break - Continuation event.
    
    Neutral term for BOS (Break of Structure) in SMC.
    
    Occurs when:
    - Price breaks above a previous swing high (bullish)
    - Price breaks below a previous swing low (bearish)
    
    Indicates: Trend continuation
    """
    type: str = "BOS"  # For backward compatibility
    
    def __post_init__(self):
        self.event_type = "break"


@dataclass
class CharacterChange(StructureEvent):
    """Character Change - Reversal event.
    
    Neutral term for CHoCH (Change of Character) in SMC.
    
    Occurs when:
    - Bearish structure breaks above swing high
    - Bullish structure breaks below swing low
    
    Indicates: Potential trend reversal
    """
    type: str = "CHoCH"  # For backward compatibility
    
    def __post_init__(self):
        self.event_type = "choch"


@dataclass
class FailedBreak(StructureEvent):
    """Failed Break - Trap/Fakeout event.
    
    Also called: Spring, Upthrust, Fakeout
    
    Occurs when:
    - Price breaks a level but immediately reverses
    - Often a liquidity grab / stop hunt
    """
    type: str = "FAILED"
    
    def __post_init__(self):
        self.event_type = "failed"
