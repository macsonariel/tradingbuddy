"""Market Context Awareness.

Answers: "Where are we in time and price?"

Contains:
- Timeframe awareness
- Session (Asia/London/NY)
- HTF/LTF alignment
- Volatility regime

Interpreter decisions depend on context.
"""
from dataclasses import dataclass, field
from typing import Optional, List
from enum import Enum, auto
from datetime import datetime, timezone


class TradingSession(Enum):
    """Major trading sessions."""
    ASIA = auto()          # 00:00 - 08:00 UTC
    LONDON = auto()        # 07:00 - 16:00 UTC
    NEW_YORK = auto()      # 12:00 - 21:00 UTC
    LONDON_CLOSE = auto()  # 15:00 - 17:00 UTC (overlap)
    OFF_HOURS = auto()     # Outside major sessions


class VolatilityRegime(Enum):
    """Volatility conditions."""
    LOW = auto()       # Quiet market
    NORMAL = auto()    # Average conditions
    HIGH = auto()      # Elevated volatility
    EXTREME = auto()   # News/event driven


class TimeframeType(Enum):
    """Timeframe classification."""
    SCALPING = auto()   # 1m, 5m
    INTRADAY = auto()   # 15m, 1h
    SWING = auto()      # 4h, 1d
    POSITION = auto()   # 1w, 1M


@dataclass
class MarketContext:
    """Current market context."""
    
    # Time context
    timestamp: int = 0
    timeframe: str = "1h"
    session: TradingSession = TradingSession.OFF_HOURS
    
    # Price context
    current_price: float = 0.0
    daily_high: float = 0.0
    daily_low: float = 0.0
    atr: float = 0.0
    
    # Volatility
    volatility: VolatilityRegime = VolatilityRegime.NORMAL
    volume_relative: float = 1.0  # Relative to average
    
    # Alignment
    htf_bias: str = "neutral"  # bullish, bearish, neutral
    ltf_bias: str = "neutral"
    aligned: bool = False
    
    # Proximity to levels
    near_resistance: bool = False
    near_support: bool = False
    in_premium: bool = False
    in_discount: bool = False
    
    def to_dict(self) -> dict:
        return {
            'timestamp': self.timestamp,
            'timeframe': self.timeframe,
            'session': self.session.name,
            'current_price': self.current_price,
            'volatility': self.volatility.name,
            'volume_relative': round(self.volume_relative, 2),
            'htf_bias': self.htf_bias,
            'ltf_bias': self.ltf_bias,
            'aligned': self.aligned,
            'near_resistance': self.near_resistance,
            'near_support': self.near_support,
            'in_premium': self.in_premium,
            'in_discount': self.in_discount
        }


class ContextAnalyzer:
    """Analyzes and maintains market context."""
    
    # Session hours (UTC)
    SESSION_HOURS = {
        TradingSession.ASIA: (0, 8),
        TradingSession.LONDON: (7, 16),
        TradingSession.NEW_YORK: (12, 21),
        TradingSession.LONDON_CLOSE: (15, 17),
    }
    
    # Timeframe classifications
    TIMEFRAME_TYPES = {
        '1m': TimeframeType.SCALPING,
        '5m': TimeframeType.SCALPING,
        '15m': TimeframeType.INTRADAY,
        '30m': TimeframeType.INTRADAY,
        '1h': TimeframeType.INTRADAY,
        '4h': TimeframeType.SWING,
        '1d': TimeframeType.SWING,
        '1w': TimeframeType.POSITION,
        '1M': TimeframeType.POSITION,
    }
    
    def __init__(self):
        self.context = MarketContext()
    
    def update_time(self, timestamp: int):
        """Update time-based context."""
        self.context.timestamp = timestamp
        self.context.session = self._determine_session(timestamp)
    
    def update_price(
        self,
        current: float,
        daily_high: float,
        daily_low: float,
        atr: float
    ):
        """Update price context."""
        self.context.current_price = current
        self.context.daily_high = daily_high
        self.context.daily_low = daily_low
        self.context.atr = atr
        
        # Premium/discount zones
        daily_range = daily_high - daily_low
        if daily_range > 0:
            position = (current - daily_low) / daily_range
            self.context.in_premium = position > 0.7
            self.context.in_discount = position < 0.3
    
    def update_volatility(self, current_atr: float, avg_atr: float, volume_ratio: float):
        """Update volatility regime."""
        self.context.volume_relative = volume_ratio
        
        atr_ratio = current_atr / avg_atr if avg_atr > 0 else 1.0
        
        if atr_ratio < 0.5:
            self.context.volatility = VolatilityRegime.LOW
        elif atr_ratio < 1.5:
            self.context.volatility = VolatilityRegime.NORMAL
        elif atr_ratio < 2.5:
            self.context.volatility = VolatilityRegime.HIGH
        else:
            self.context.volatility = VolatilityRegime.EXTREME
    
    def update_alignment(self, htf_bias: str, ltf_bias: str):
        """Update HTF/LTF alignment."""
        self.context.htf_bias = htf_bias
        self.context.ltf_bias = ltf_bias
        self.context.aligned = (htf_bias == ltf_bias and htf_bias != "neutral")
    
    def update_levels(self, near_resistance: bool, near_support: bool):
        """Update proximity to key levels."""
        self.context.near_resistance = near_resistance
        self.context.near_support = near_support
    
    def get_context_score(self) -> float:
        """Calculate overall context favorability.
        
        Returns:
            Score 0.0 - 1.0 (higher = better conditions)
        """
        score = 0.5  # Base
        
        # Session bonus
        if self.context.session in {TradingSession.LONDON, TradingSession.NEW_YORK}:
            score += 0.1
        
        # Alignment bonus
        if self.context.aligned:
            score += 0.2
        
        # Volatility
        if self.context.volatility == VolatilityRegime.NORMAL:
            score += 0.1
        elif self.context.volatility == VolatilityRegime.EXTREME:
            score -= 0.1
        
        # Volume
        if 0.8 < self.context.volume_relative < 1.5:
            score += 0.1
        
        return max(0.0, min(1.0, score))
    
    def _determine_session(self, timestamp: int) -> TradingSession:
        """Determine current trading session."""
        dt = datetime.fromtimestamp(timestamp / 1000, tz=timezone.utc)
        hour = dt.hour
        
        # Check sessions in priority order
        for session, (start, end) in self.SESSION_HOURS.items():
            if start <= hour < end:
                return session
        
        return TradingSession.OFF_HOURS
    
    def get_timeframe_type(self, timeframe: str) -> TimeframeType:
        """Get timeframe classification."""
        return self.TIMEFRAME_TYPES.get(timeframe, TimeframeType.INTRADAY)
