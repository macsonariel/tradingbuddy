"""Timeframe Schema - timeframe metadata

DATA CONTRACT ONLY - NO LOGIC
"""
from dataclasses import dataclass
from enum import Enum
from typing import Optional


class TimeframeEnum(Enum):
    """Supported chart timeframes."""
    M1 = "1m"
    M5 = "5m"
    M15 = "15m"
    M30 = "30m"
    H1 = "1h"
    H4 = "4h"
    D1 = "1d"
    W1 = "1w"
    MN = "1M"


# Timeframe hierarchy for multi-timeframe analysis
TIMEFRAME_HIERARCHY = {
    "1m": "5m",
    "5m": "15m",
    "15m": "1h",
    "30m": "1h",
    "1h": "4h",
    "4h": "1d",
    "1d": "1w",
    "1w": "1M",
    "1M": None,
}


@dataclass
class TimeframeContext:
    """Context for a specific timeframe including its parent (HTF)."""
    timeframe: str
    parent_timeframe: Optional[str] = None

    def __post_init__(self):
        if self.parent_timeframe is None:
            self.parent_timeframe = TIMEFRAME_HIERARCHY.get(self.timeframe)

    @property
    def has_parent(self) -> bool:
        return self.parent_timeframe is not None

    @property
    def is_htf(self) -> bool:
        """Check if this is a higher timeframe (4h+)."""
        htf_list = ["4h", "1d", "1w", "1M"]
        return self.timeframe in htf_list
