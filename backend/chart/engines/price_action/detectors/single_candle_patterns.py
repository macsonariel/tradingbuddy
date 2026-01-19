"""Single Candlestick Pattern Detector.

Detects individual candle patterns that signal market sentiment:
- Doji (and Gravestone variation)
- Hammer
- Inverted Hammer
- Shooting Star
- Hanging Man
- Marubozu

Each pattern is detected with configurable thresholds and includes
context awareness (trend direction, volume, location at S/R).
"""

from dataclasses import dataclass
from typing import List, Optional, Tuple
from enum import Enum
import uuid

from backend.chart.engines.core.schemas import Candle


class SingleCandleType(str, Enum):
    """Types of single candlestick patterns."""
    # Doji variations
    DOJI = "doji"
    DOJI_GRAVESTONE = "doji_gravestone"
    
    # Hammer family
    HAMMER = "hammer"
    INVERTED_HAMMER = "inverted_hammer"
    
    # After-trend patterns
    SHOOTING_STAR = "shooting_star"
    HANGING_MAN = "hanging_man"
    
    # Strong conviction
    MARUBOZU_BULLISH = "marubozu_bullish"
    MARUBOZU_BEARISH = "marubozu_bearish"


@dataclass
class SingleCandlePattern:
    """A detected single candlestick pattern."""
    id: str
    pattern_type: SingleCandleType
    
    # Signal information
    signal: str                     # "bullish", "bearish", "neutral"
    meaning: str                    # Human-readable meaning
    
    # Location
    index: int
    timestamp: int
    
    # Candle metrics
    open_price: float
    close_price: float
    high_price: float
    low_price: float
    
    # Pattern metrics
    body_size: float                # Absolute body size
    body_percent: float             # Body as % of total range
    upper_wick: float               # Upper wick size
    lower_wick: float               # Lower wick size
    upper_wick_ratio: float         # Upper wick / body ratio
    lower_wick_ratio: float         # Lower wick / body ratio
    
    # Context
    trend_before: str = "neutral"   # Trend before this candle
    at_resistance: bool = False     # Near resistance level
    at_support: bool = False        # Near support level
    volume_condition: str = "average"  # "low", "average", "high"
    
    # Scoring
    strength: float = 0.5           # 0-1 pattern strength
    reliability: float = 0.5        # 0-1 historical reliability


class SingleCandleDetector:
    """Detector for single candlestick patterns.
    
    Thresholds are configurable for different market conditions.
    Default thresholds work well for crypto markets.
    """
    
    def __init__(
        self,
        doji_body_max_pct: float = 0.1,      # Max body size for doji (% of range)
        hammer_wick_min_ratio: float = 2.0,   # Min wick/body ratio for hammer
        hammer_body_max_pct: float = 0.33,    # Max body size for hammer (% of range)
        marubozu_body_min_pct: float = 0.9,   # Min body size for marubozu (% of range)
        trend_lookback: int = 5,              # Candles to check for trend
    ):
        self.doji_body_max_pct = doji_body_max_pct
        self.hammer_wick_min_ratio = hammer_wick_min_ratio
        self.hammer_body_max_pct = hammer_body_max_pct
        self.marubozu_body_min_pct = marubozu_body_min_pct
        self.trend_lookback = trend_lookback
        
        self.patterns: List[SingleCandlePattern] = []
    
    def detect(
        self,
        candles: List[Candle],
        sr_levels: List[float] = None,
    ) -> List[SingleCandlePattern]:
        """Detect all single candle patterns.
        
        Args:
            candles: Candle data to analyze
            sr_levels: Support/resistance levels for context
            
        Returns:
            List of detected patterns, most recent first
        """
        if len(candles) < 2:
            return []
        
        self.patterns = []
        
        for i in range(len(candles)):
            candle = candles[i]
            
            # Calculate candle metrics
            metrics = self._calculate_metrics(candle)
            if metrics['range'] < 1e-10:  # Skip flat candles
                continue
            
            # Determine trend before this candle
            trend = self._get_trend(candles, i)
            
            # Check proximity to S/R levels
            at_support, at_resistance = self._check_sr_proximity(
                candle, sr_levels
            ) if sr_levels else (False, False)
            
            # Detect patterns in order of specificity
            pattern = None
            
            # Check for Doji patterns first (most specific body requirement)
            pattern = self._detect_doji(candle, metrics, trend)
            
            # Check for Marubozu (strong conviction - opposite of doji)
            if not pattern:
                pattern = self._detect_marubozu(candle, metrics, trend)
            
            # Check for Hammer/Inverted Hammer (require trend context)
            if not pattern:
                pattern = self._detect_hammer(candle, metrics, trend)
            
            if not pattern:
                pattern = self._detect_inverted_hammer(candle, metrics, trend)
            
            # Check for Shooting Star / Hanging Man (trend reversal signals)
            if not pattern:
                pattern = self._detect_shooting_star(candle, metrics, trend)
            
            if not pattern:
                pattern = self._detect_hanging_man(candle, metrics, trend)
            
            # Add context and store
            if pattern:
                pattern.index = i
                pattern.timestamp = candle.timestamp
                pattern.trend_before = trend
                pattern.at_support = at_support
                pattern.at_resistance = at_resistance
                
                # Adjust strength based on context
                pattern.strength = self._calculate_strength(pattern)
                
                self.patterns.append(pattern)
        
        # Sort by index descending (most recent first)
        self.patterns.sort(key=lambda p: p.index, reverse=True)
        
        return self.patterns
    
    def _calculate_metrics(self, candle: Candle) -> dict:
        """Calculate all candle metrics."""
        total_range = candle.high - candle.low
        body = abs(candle.close - candle.open)
        upper_wick = candle.high - max(candle.open, candle.close)
        lower_wick = min(candle.open, candle.close) - candle.low
        
        # Prevent division by zero
        body_safe = max(body, 1e-10)
        range_safe = max(total_range, 1e-10)
        
        return {
            'range': total_range,
            'body': body,
            'body_pct': body / range_safe,
            'upper_wick': upper_wick,
            'lower_wick': lower_wick,
            'upper_wick_ratio': upper_wick / body_safe,
            'lower_wick_ratio': lower_wick / body_safe,
            'is_bullish': candle.close > candle.open,
            'is_bearish': candle.close < candle.open,
        }
    
    def _get_trend(self, candles: List[Candle], current_idx: int) -> str:
        """Determine the trend before current candle."""
        if current_idx < self.trend_lookback:
            return "neutral"
        
        start_idx = current_idx - self.trend_lookback
        start_close = candles[start_idx].close
        end_close = candles[current_idx - 1].close  # Candle before current
        
        change_pct = (end_close - start_close) / start_close if start_close > 0 else 0
        
        if change_pct > 0.01:  # 1% threshold
            return "bullish"
        elif change_pct < -0.01:
            return "bearish"
        return "neutral"
    
    def _check_sr_proximity(
        self,
        candle: Candle,
        levels: List[float],
        tolerance_pct: float = 0.005,  # 0.5%
    ) -> Tuple[bool, bool]:
        """Check if candle is near support or resistance."""
        at_support = False
        at_resistance = False
        
        for level in levels:
            tolerance = level * tolerance_pct
            
            # Support: level is below or at candle low
            if abs(candle.low - level) < tolerance:
                at_support = True
            
            # Resistance: level is above or at candle high
            if abs(candle.high - level) < tolerance:
                at_resistance = True
        
        return at_support, at_resistance
    
    def _generate_id(self, pattern_type: str, timestamp: int) -> str:
        """Generate unique pattern ID."""
        return f"scp_{pattern_type}_{timestamp}_{uuid.uuid4().hex[:6]}"
    
    # ========== PATTERN DETECTION METHODS ==========
    
    def _detect_doji(
        self,
        candle: Candle,
        metrics: dict,
        trend: str,
    ) -> Optional[SingleCandlePattern]:
        """Detect Doji patterns (open ≈ close, indicates indecision).
        
        Variations:
        - Standard Doji: Small body, wicks on both sides
        - Gravestone Doji: Small body at bottom, long upper wick, no lower wick
        """
        if metrics['body_pct'] > self.doji_body_max_pct:
            return None
        
        # Determine doji type
        has_long_upper = metrics['upper_wick'] > metrics['range'] * 0.3
        has_no_lower = metrics['lower_wick'] < metrics['range'] * 0.05
        
        # Gravestone Doji: Long upper wick, no lower wick
        if has_long_upper and has_no_lower:
            pattern_type = SingleCandleType.DOJI_GRAVESTONE
            signal = "bearish"
            meaning = "Gravestone Doji: Sellers pushed price down from highs, potential reversal from uptrend"
        
        # Standard Doji
        else:
            pattern_type = SingleCandleType.DOJI
            signal = "neutral"
            meaning = "Doji: Market indecision, potential trend pause or reversal"
        
        return SingleCandlePattern(
            id=self._generate_id(pattern_type.value, candle.timestamp),
            pattern_type=pattern_type,
            signal=signal,
            meaning=meaning,
            index=0,  # Set later
            timestamp=candle.timestamp,
            open_price=candle.open,
            close_price=candle.close,
            high_price=candle.high,
            low_price=candle.low,
            body_size=metrics['body'],
            body_percent=metrics['body_pct'],
            upper_wick=metrics['upper_wick'],
            lower_wick=metrics['lower_wick'],
            upper_wick_ratio=metrics['upper_wick_ratio'],
            lower_wick_ratio=metrics['lower_wick_ratio'],
            reliability=0.6,
        )
    
    def _detect_hammer(
        self,
        candle: Candle,
        metrics: dict,
        trend: str,
    ) -> Optional[SingleCandlePattern]:
        """Detect Hammer pattern.
        
        Characteristics:
        - Small body at top of range
        - Long lower wick (at least 2x body size)
        - Minimal or no upper wick
        - Appears after downtrend
        - Shows rejection of lower prices (bullish)
        """
        # Check body size
        if metrics['body_pct'] > self.hammer_body_max_pct:
            return None
        
        # Check wick ratios
        if metrics['lower_wick_ratio'] < self.hammer_wick_min_ratio:
            return None
        
        # Upper wick should be small
        if metrics['upper_wick'] > metrics['body'] * 0.5:
            return None
        
        # Body should be at top (close and open near high)
        body_position = (min(candle.open, candle.close) - candle.low) / metrics['range']
        if body_position < 0.6:  # Body should be in upper 40%
            return None
        
        # Best signal after downtrend
        if trend != "bearish":
            reliability = 0.5  # Less reliable without downtrend context
        else:
            reliability = 0.75
        
        return SingleCandlePattern(
            id=self._generate_id("hammer", candle.timestamp),
            pattern_type=SingleCandleType.HAMMER,
            signal="bullish",
            meaning="Hammer: Rejection of lower prices, potential bullish reversal. Buyers stepped in at lows.",
            index=0,
            timestamp=candle.timestamp,
            open_price=candle.open,
            close_price=candle.close,
            high_price=candle.high,
            low_price=candle.low,
            body_size=metrics['body'],
            body_percent=metrics['body_pct'],
            upper_wick=metrics['upper_wick'],
            lower_wick=metrics['lower_wick'],
            upper_wick_ratio=metrics['upper_wick_ratio'],
            lower_wick_ratio=metrics['lower_wick_ratio'],
            reliability=reliability,
        )
    
    def _detect_inverted_hammer(
        self,
        candle: Candle,
        metrics: dict,
        trend: str,
    ) -> Optional[SingleCandlePattern]:
        """Detect Inverted Hammer pattern.
        
        Characteristics:
        - Small body at bottom of range
        - Long upper wick (at least 2x body size)
        - Minimal or no lower wick
        - Appears after downtrend
        - Shows testing of higher prices (potential bullish)
        """
        # Check body size
        if metrics['body_pct'] > self.hammer_body_max_pct:
            return None
        
        # Check wick ratios
        if metrics['upper_wick_ratio'] < self.hammer_wick_min_ratio:
            return None
        
        # Lower wick should be small
        if metrics['lower_wick'] > metrics['body'] * 0.5:
            return None
        
        # Body should be at bottom
        body_position = (max(candle.open, candle.close) - candle.low) / metrics['range']
        if body_position > 0.4:  # Body should be in lower 40%
            return None
        
        # Best signal after downtrend
        if trend != "bearish":
            reliability = 0.45
        else:
            reliability = 0.65
        
        return SingleCandlePattern(
            id=self._generate_id("inverted_hammer", candle.timestamp),
            pattern_type=SingleCandleType.INVERTED_HAMMER,
            signal="bullish",
            meaning="Inverted Hammer: Buyers tested higher prices, potential bullish reversal if confirmed.",
            index=0,
            timestamp=candle.timestamp,
            open_price=candle.open,
            close_price=candle.close,
            high_price=candle.high,
            low_price=candle.low,
            body_size=metrics['body'],
            body_percent=metrics['body_pct'],
            upper_wick=metrics['upper_wick'],
            lower_wick=metrics['lower_wick'],
            upper_wick_ratio=metrics['upper_wick_ratio'],
            lower_wick_ratio=metrics['lower_wick_ratio'],
            reliability=reliability,
        )
    
    def _detect_shooting_star(
        self,
        candle: Candle,
        metrics: dict,
        trend: str,
    ) -> Optional[SingleCandlePattern]:
        """Detect Shooting Star pattern.
        
        Characteristics:
        - Small body at bottom of range
        - Long upper wick (at least 2x body size)
        - Minimal lower wick
        - MUST appear after uptrend (key difference from inverted hammer)
        - Shows rejection at higher levels (bearish)
        """
        # Must be after uptrend
        if trend != "bullish":
            return None
        
        # Check body size
        if metrics['body_pct'] > self.hammer_body_max_pct:
            return None
        
        # Check wick ratios
        if metrics['upper_wick_ratio'] < self.hammer_wick_min_ratio:
            return None
        
        # Lower wick should be small
        if metrics['lower_wick'] > metrics['body'] * 0.5:
            return None
        
        # Body should be at bottom
        body_position = (max(candle.open, candle.close) - candle.low) / metrics['range']
        if body_position > 0.4:
            return None
        
        return SingleCandlePattern(
            id=self._generate_id("shooting_star", candle.timestamp),
            pattern_type=SingleCandleType.SHOOTING_STAR,
            signal="bearish",
            meaning="Shooting Star: Rejection at higher levels after uptrend, potential bearish reversal.",
            index=0,
            timestamp=candle.timestamp,
            open_price=candle.open,
            close_price=candle.close,
            high_price=candle.high,
            low_price=candle.low,
            body_size=metrics['body'],
            body_percent=metrics['body_pct'],
            upper_wick=metrics['upper_wick'],
            lower_wick=metrics['lower_wick'],
            upper_wick_ratio=metrics['upper_wick_ratio'],
            lower_wick_ratio=metrics['lower_wick_ratio'],
            reliability=0.7,
        )
    
    def _detect_hanging_man(
        self,
        candle: Candle,
        metrics: dict,
        trend: str,
    ) -> Optional[SingleCandlePattern]:
        """Detect Hanging Man pattern.
        
        Characteristics:
        - Small body at top of range
        - Long lower wick (at least 2x body size)
        - Minimal upper wick
        - MUST appear after uptrend (key difference from hammer)
        - Shows potential weakness despite bounce (bearish warning)
        """
        # Must be after uptrend
        if trend != "bullish":
            return None
        
        # Check body size
        if metrics['body_pct'] > self.hammer_body_max_pct:
            return None
        
        # Check wick ratios
        if metrics['lower_wick_ratio'] < self.hammer_wick_min_ratio:
            return None
        
        # Upper wick should be small
        if metrics['upper_wick'] > metrics['body'] * 0.5:
            return None
        
        # Body should be at top
        body_position = (min(candle.open, candle.close) - candle.low) / metrics['range']
        if body_position < 0.6:
            return None
        
        return SingleCandlePattern(
            id=self._generate_id("hanging_man", candle.timestamp),
            pattern_type=SingleCandleType.HANGING_MAN,
            signal="bearish",
            meaning="Hanging Man: Despite bounce from lows, appears after uptrend showing potential weakness.",
            index=0,
            timestamp=candle.timestamp,
            open_price=candle.open,
            close_price=candle.close,
            high_price=candle.high,
            low_price=candle.low,
            body_size=metrics['body'],
            body_percent=metrics['body_pct'],
            upper_wick=metrics['upper_wick'],
            lower_wick=metrics['lower_wick'],
            upper_wick_ratio=metrics['upper_wick_ratio'],
            lower_wick_ratio=metrics['lower_wick_ratio'],
            reliability=0.6,  # Needs confirmation
        )
    
    def _detect_marubozu(
        self,
        candle: Candle,
        metrics: dict,
        trend: str,
    ) -> Optional[SingleCandlePattern]:
        """Detect Marubozu pattern.
        
        Characteristics:
        - Large body with little to no wicks
        - Shows strong directional conviction
        - Bullish: Opens at/near low, closes at/near high
        - Bearish: Opens at/near high, closes at/near low
        """
        # Body must be large
        if metrics['body_pct'] < self.marubozu_body_min_pct:
            return None
        
        if metrics['is_bullish']:
            pattern_type = SingleCandleType.MARUBOZU_BULLISH
            signal = "bullish"
            meaning = "Bullish Marubozu: Strong buying pressure, opened near low and closed near high."
        else:
            pattern_type = SingleCandleType.MARUBOZU_BEARISH
            signal = "bearish"
            meaning = "Bearish Marubozu: Strong selling pressure, opened near high and closed near low."
        
        # Higher reliability if in trend direction
        if (signal == "bullish" and trend == "bullish") or \
           (signal == "bearish" and trend == "bearish"):
            reliability = 0.8
        else:
            reliability = 0.7  # Counter-trend marubozu still strong
        
        return SingleCandlePattern(
            id=self._generate_id(pattern_type.value, candle.timestamp),
            pattern_type=pattern_type,
            signal=signal,
            meaning=meaning,
            index=0,
            timestamp=candle.timestamp,
            open_price=candle.open,
            close_price=candle.close,
            high_price=candle.high,
            low_price=candle.low,
            body_size=metrics['body'],
            body_percent=metrics['body_pct'],
            upper_wick=metrics['upper_wick'],
            lower_wick=metrics['lower_wick'],
            upper_wick_ratio=metrics['upper_wick_ratio'],
            lower_wick_ratio=metrics['lower_wick_ratio'],
            reliability=reliability,
        )
    
    def _calculate_strength(self, pattern: SingleCandlePattern) -> float:
        """Calculate pattern strength based on context."""
        strength = 0.5
        
        # Boost for S/R context
        if pattern.signal == "bullish" and pattern.at_support:
            strength += 0.2
        elif pattern.signal == "bearish" and pattern.at_resistance:
            strength += 0.2
        
        # Boost for trend alignment (reversal patterns)
        if pattern.pattern_type in {
            SingleCandleType.HAMMER,
            SingleCandleType.INVERTED_HAMMER,
        } and pattern.trend_before == "bearish":
            strength += 0.15
        
        if pattern.pattern_type in {
            SingleCandleType.SHOOTING_STAR,
            SingleCandleType.HANGING_MAN,
            SingleCandleType.DOJI_GRAVESTONE,
        } and pattern.trend_before == "bullish":
            strength += 0.15
        
        # Cap at 1.0
        return min(strength, 1.0)


def detect_single_candle_patterns(
    candles: List[Candle],
    sr_levels: List[float] = None,
) -> List[SingleCandlePattern]:
    """Convenience function to detect single candle patterns.
    
    Args:
        candles: Candle data
        sr_levels: Support/resistance levels for context
        
    Returns:
        List of detected patterns, most recent first
    """
    detector = SingleCandleDetector()
    return detector.detect(candles, sr_levels)

