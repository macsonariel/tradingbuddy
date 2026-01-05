"""Structure Break Schema - BOS/CHoCH data contract

DATA CONTRACT ONLY - NO LOGIC
"""
from dataclasses import dataclass
from enum import Enum
from typing import Optional


class StructureBreakType(Enum):
    """Types of structure breaks."""
    BOS = "BOS"         # Break of Structure (continuation)
    CHOCH = "CHoCH"     # Change of Character (reversal)


class StructureDirection(Enum):
    """Direction of structure break."""
    UP = "up"
    DOWN = "down"


@dataclass
class StructureBreak:
    """A structure break event (BOS or CHoCH)."""
    id: str
    type: str               # "BOS" | "CHoCH"
    direction: str          # "up" | "down"
    level: float            # Price level that was broken
    break_price: float      # Price at break
    swing_id: str           # ID of swing that created this level
    break_index: int        # Bar index where break occurred
    break_timestamp: int
    strength: float         # 0–1 significance score
    timeframe: str
    confirmed: bool = True
