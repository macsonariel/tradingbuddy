"""Session Schema - trading session boundaries

DATA CONTRACT ONLY - NO LOGIC
"""
from dataclasses import dataclass
from enum import Enum
from typing import Optional


class SessionType(Enum):
    """Trading session types."""
    ASIA = "asia"
    LONDON = "london"
    NEW_YORK = "new_york"
    OVERLAP = "overlap"


@dataclass
class Session:
    """Trading session boundaries."""
    type: SessionType
    start_hour: int         # UTC hour
    end_hour: int           # UTC hour
    start_timestamp: Optional[int] = None
    end_timestamp: Optional[int] = None


@dataclass
class SessionContext:
    """Current session context."""
    current_session: SessionType
    time_in_session: float  # Minutes since session start
    session_high: float
    session_low: float
