"""Swing Schema - swing point data contract

DATA CONTRACT ONLY - NO LOGIC
"""
from dataclasses import dataclass
from enum import Enum
from typing import Optional


class SwingKind(Enum):
    """Type of swing point."""
    HIGH = "high"
    LOW = "low"


class SwingDegree(Enum):
    """Classification by timeframe significance."""
    INTERNAL = "internal"   # LTF swings (minor)
    EXTERNAL = "external"   # HTF swings (major)


class SwingLabel(Enum):
    """Swing pattern classification."""
    HH = "HH"   # Higher High
    HL = "HL"   # Higher Low
    LH = "LH"   # Lower High
    LL = "LL"   # Lower Low


@dataclass
class SwingPoint:
    """A detected swing point (pivot high or low)."""
    id: str
    index: int              # Bar index in series
    timestamp: int          # Unix timestamp
    price: float
    kind: str               # "high" | "low"
    degree: str             # "internal" | "external"
    strength: float         # 0–1 quality score
    label: Optional[str] = None  # HH, HL, LH, LL
    valid: bool = True
    timeframe: Optional[str] = None
