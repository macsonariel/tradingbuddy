"""Pattern schemas - Candlestick and chart pattern models."""

from dataclasses import dataclass, field
from typing import Optional, List
from enum import Enum


class PatternStrength(str, Enum):
    """Strength/reliability of a pattern."""
    WEAK = "weak"           # Low confidence
    MODERATE = "moderate"   # Medium confidence
    STRONG = "strong"       # High confidence


class CandlestickType(str, Enum):
    """Types of candlestick patterns."""
    # Single candle patterns
    DOJI = "doji"                       # Indecision
    HAMMER = "hammer"                   # Bullish reversal
    INVERTED_HAMMER = "inverted_hammer" # Bullish reversal
    HANGING_MAN = "hanging_man"         # Bearish reversal
    SHOOTING_STAR = "shooting_star"     # Bearish reversal
    MARUBOZU = "marubozu"               # Strong momentum
    
    # Two candle patterns
    ENGULFING_BULLISH = "engulfing_bullish"
    ENGULFING_BEARISH = "engulfing_bearish"
    PIERCING = "piercing"               # Bullish
    DARK_CLOUD = "dark_cloud"           # Bearish
    TWEEZER_TOP = "tweezer_top"         # Bearish reversal
    TWEEZER_BOTTOM = "tweezer_bottom"   # Bullish reversal
    HARAMI_BULLISH = "harami_bullish"
    HARAMI_BEARISH = "harami_bearish"
    
    # Three candle patterns
    MORNING_STAR = "morning_star"       # Bullish reversal
    EVENING_STAR = "evening_star"       # Bearish reversal
    THREE_WHITE_SOLDIERS = "three_white_soldiers"
    THREE_BLACK_CROWS = "three_black_crows"
    THREE_INSIDE_UP = "three_inside_up"
    THREE_INSIDE_DOWN = "three_inside_down"
    
    # Other
    PIN_BAR = "pin_bar"                 # Rejection candle


@dataclass
class CandlestickPattern:
    """A detected candlestick pattern.
    
    Candlestick patterns are visual representations of market psychology
    at a specific point in time.
    """
    id: str
    pattern_type: CandlestickType
    direction: str                  # "bullish", "bearish", "neutral"
    
    # Location
    index: int                      # Start index (first candle of pattern)
    timestamp: int
    end_index: int                  # Last candle of pattern
    
    # Pattern details
    candle_count: int = 1           # Number of candles in pattern
    strength: PatternStrength = PatternStrength.MODERATE
    
    # Key price levels
    pattern_high: float = 0.0       # Highest point of pattern
    pattern_low: float = 0.0        # Lowest point of pattern
    
    # Context
    at_support: bool = False        # Pattern formed at support
    at_resistance: bool = False     # Pattern formed at resistance
    with_volume: bool = False       # Pattern confirmed by volume
    
    # Scoring
    reliability: float = 0.5        # 0-1 based on historical success
    
    @property
    def is_reversal(self) -> bool:
        """True if this is a reversal pattern."""
        reversal_types = {
            CandlestickType.HAMMER, CandlestickType.INVERTED_HAMMER,
            CandlestickType.HANGING_MAN, CandlestickType.SHOOTING_STAR,
            CandlestickType.ENGULFING_BULLISH, CandlestickType.ENGULFING_BEARISH,
            CandlestickType.MORNING_STAR, CandlestickType.EVENING_STAR,
            CandlestickType.TWEEZER_TOP, CandlestickType.TWEEZER_BOTTOM,
            CandlestickType.PIN_BAR,
        }
        return self.pattern_type in reversal_types
    
    @property
    def is_continuation(self) -> bool:
        """True if this is a continuation pattern."""
        continuation_types = {
            CandlestickType.THREE_WHITE_SOLDIERS,
            CandlestickType.THREE_BLACK_CROWS,
            CandlestickType.MARUBOZU,
        }
        return self.pattern_type in continuation_types


class ChartPatternType(str, Enum):
    """Types of chart patterns."""
    # Reversal patterns
    DOUBLE_TOP = "double_top"
    DOUBLE_BOTTOM = "double_bottom"
    TRIPLE_TOP = "triple_top"
    TRIPLE_BOTTOM = "triple_bottom"
    HEAD_SHOULDERS = "head_shoulders"
    INVERSE_HEAD_SHOULDERS = "inverse_head_shoulders"
    
    # Continuation patterns
    ASCENDING_TRIANGLE = "ascending_triangle"
    DESCENDING_TRIANGLE = "descending_triangle"
    SYMMETRICAL_TRIANGLE = "symmetrical_triangle"
    FLAG_BULLISH = "flag_bullish"
    FLAG_BEARISH = "flag_bearish"
    PENNANT = "pennant"
    WEDGE_RISING = "wedge_rising"
    WEDGE_FALLING = "wedge_falling"
    
    # Range patterns
    RECTANGLE = "rectangle"
    CHANNEL_UP = "channel_up"
    CHANNEL_DOWN = "channel_down"


@dataclass
class ChartPattern:
    """A detected chart pattern.
    
    Chart patterns are larger structures formed over multiple candles
    that indicate potential future price movement.
    """
    id: str
    pattern_type: ChartPatternType
    direction: str                  # Expected breakout direction
    status: str = "forming"         # "forming", "complete", "broken", "failed"
    
    # Location
    start_index: int = 0
    end_index: int = 0
    start_timestamp: int = 0
    end_timestamp: int = 0
    
    # Pattern boundaries
    pattern_high: float = 0.0
    pattern_low: float = 0.0
    neckline: Optional[float] = None    # For H&S patterns
    
    # Key points (swing IDs that form the pattern)
    swing_ids: List[str] = field(default_factory=list)
    
    # Breakout info
    breakout_level: float = 0.0         # Level that confirms breakout
    target_price: float = 0.0           # Measured move target
    stop_level: float = 0.0             # Invalidation level
    
    # Metrics
    strength: PatternStrength = PatternStrength.MODERATE
    completion_pct: float = 0.0         # 0-1 how complete the pattern is
    
    # Context
    timeframe: str = ""
    
    @property
    def is_reversal(self) -> bool:
        """True if this is a reversal pattern."""
        return self.pattern_type in {
            ChartPatternType.DOUBLE_TOP, ChartPatternType.DOUBLE_BOTTOM,
            ChartPatternType.TRIPLE_TOP, ChartPatternType.TRIPLE_BOTTOM,
            ChartPatternType.HEAD_SHOULDERS, ChartPatternType.INVERSE_HEAD_SHOULDERS,
        }
    
    @property
    def is_continuation(self) -> bool:
        """True if this is a continuation pattern."""
        return self.pattern_type in {
            ChartPatternType.FLAG_BULLISH, ChartPatternType.FLAG_BEARISH,
            ChartPatternType.PENNANT,
            ChartPatternType.ASCENDING_TRIANGLE, ChartPatternType.DESCENDING_TRIANGLE,
        }
    
    @property
    def risk_reward(self) -> float:
        """Calculate risk/reward ratio based on target and stop."""
        if self.stop_level == 0 or self.breakout_level == 0:
            return 0.0
        risk = abs(self.breakout_level - self.stop_level)
        reward = abs(self.target_price - self.breakout_level)
        return reward / risk if risk > 0 else 0.0

