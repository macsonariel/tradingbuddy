"""Enums used across the engine."""
from enum import Enum


class Trend(Enum):
    """Market trend."""
    BULLISH = "bullish"
    BEARISH = "bearish"
    NEUTRAL = "neutral"


class ValueZone(Enum):
    """Value zone classification."""
    PREMIUM = "premium"
    DISCOUNT = "discount"
    EQUILIBRIUM = "equilibrium"


class VolatilityState(Enum):
    """Volatility state."""
    EXPANDING = "expanding"
    CONTRACTING = "contracting"
    NORMAL = "normal"


class Alignment(Enum):
    """HTF/LTF alignment."""
    ALIGNED = "aligned"
    DIVERGENT = "divergent"
    NEUTRAL = "neutral"
