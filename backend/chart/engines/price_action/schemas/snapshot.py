"""PriceActionSnapshot - Complete price action analysis output."""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any, TYPE_CHECKING

from backend.chart.engines.price_action.schemas.patterns import (
    CandlestickPattern, ChartPattern
)
from backend.chart.engines.indicators.volume import VolumeProfile, VolumeBar
from backend.chart.engines.indicators.momentum import MomentumReading

if TYPE_CHECKING:
    from backend.chart.engines.price_action.detectors.single_candle_patterns import SingleCandlePattern
    from backend.chart.engines.price_action.analyzers.pattern_analyzer import PatternAnalysis
    from backend.chart.engines.price_action.interpreter.price_action_interpreter import InterpretationResult

# Import from Core Engine (reuse existing analysis)
from backend.chart.engines.core.schemas import (
    SwingPoint,
    StructureBreak,
    CharacterChange,
    FairValueGap,
    SRZone,
    ProtectedLevel,
)


@dataclass
class PriceBehavior:
    """Price behavior analysis - rejections, momentum, etc."""
    # Rejection analysis
    rejection_zones: List[float] = field(default_factory=list)
    recent_rejections: int = 0
    
    # Momentum
    momentum_direction: str = "neutral"  # "bullish", "bearish", "neutral"
    momentum_strength: float = 0.0       # 0-1 scale
    momentum_divergence: bool = False    # Price/momentum divergence
    
    # Gaps
    unfilled_gaps_above: int = 0
    unfilled_gaps_below: int = 0
    
    # Price compression
    is_compressed: bool = False          # Volatility squeeze
    compression_bars: int = 0


@dataclass
class MultiTimeframeContext:
    """Multi-timeframe alignment analysis.
    
    Imported from Core Engine's HTF classification.
    """
    htf_bias: str = "neutral"            # Higher timeframe bias
    htf_trend: str = "neutral"           # Higher timeframe trend
    ltf_trend: str = "neutral"           # Lower timeframe trend
    alignment: str = "neutral"           # "aligned", "divergent", "neutral"
    
    # Key HTF levels
    htf_resistance: Optional[float] = None
    htf_support: Optional[float] = None
    
    # Context
    htf_timeframe: str = ""
    ltf_timeframe: str = ""


@dataclass
class PriceActionSnapshot:
    """Complete Price Action analysis snapshot.
    
    Combines:
    - Candlestick patterns (own analysis)
    - Chart patterns (own analysis)
    - Volume analysis (own analysis)
    - Price behavior (from indicators)
    - Core Engine data (imported):
      - Market structure (swings, BOS, CHoCH)
      - Support/Resistance zones
      - Fair Value Gaps
      - Multi-timeframe context
    """
    # Identity
    symbol: str
    timeframe: str
    timestamp: int
    current_price: float
    
    # ========== OWN ANALYSIS ==========
    
    # Single candlestick patterns (doji, hammer, marubozu, etc.)
    single_candle_patterns: List[Any] = field(default_factory=list)  # List[SingleCandlePattern]
    
    # Multi-candlestick patterns (engulfing, morning star, etc.)
    candlestick_patterns: List[CandlestickPattern] = field(default_factory=list)
    recent_candlestick: Optional[CandlestickPattern] = None
    
    # Chart patterns (head & shoulders, triangles, etc.)
    chart_patterns: List[ChartPattern] = field(default_factory=list)
    active_chart_pattern: Optional[ChartPattern] = None
    
    # Pattern analysis (combined analysis of all patterns)
    pattern_analysis: Optional[Any] = None  # PatternAnalysis
    
    # Pattern interpretation (signals, state, suggested action)
    interpretation: Optional[Any] = None  # InterpretationResult
    
    # Volume analysis
    volume_profile: Optional[VolumeProfile] = None
    volume_bars: List[VolumeBar] = field(default_factory=list)
    
    # Price behavior
    price_behavior: Optional[PriceBehavior] = None
    
    # ========== IMPORTED FROM CORE ENGINE ==========
    
    # Market structure
    swings: List[SwingPoint] = field(default_factory=list)
    structure_breaks: List[StructureBreak] = field(default_factory=list)
    character_changes: List[CharacterChange] = field(default_factory=list)
    protected_levels: List[ProtectedLevel] = field(default_factory=list)
    
    # Support/Resistance
    sr_zones: List[SRZone] = field(default_factory=list)
    
    # Imbalances
    fair_value_gaps: List[FairValueGap] = field(default_factory=list)
    
    # Multi-timeframe
    mtf_context: Optional[MultiTimeframeContext] = None
    
    # ========== COMBINED ANALYSIS ==========
    
    # Overall bias
    bias: str = "neutral"                # "bullish", "bearish", "neutral"
    bias_strength: float = 0.0           # 0-1 confidence
    
    # Key levels
    nearest_resistance: Optional[float] = None
    nearest_support: Optional[float] = None
    
    # Trading signals
    signals: List[Dict[str, Any]] = field(default_factory=list)
    
    @property
    def has_bullish_patterns(self) -> bool:
        """True if recent patterns suggest bullish."""
        bullish = [p for p in self.candlestick_patterns if p.direction == "bullish"]
        return len(bullish) > 0
    
    @property
    def has_bearish_patterns(self) -> bool:
        """True if recent patterns suggest bearish."""
        bearish = [p for p in self.candlestick_patterns if p.direction == "bearish"]
        return len(bearish) > 0
    
    @property
    def volume_confirms_trend(self) -> bool:
        """True if volume confirms the current trend."""
        if not self.volume_profile:
            return False
        if self.bias == "bullish":
            return self.volume_profile.is_healthy_uptrend
        elif self.bias == "bearish":
            return self.volume_profile.is_healthy_downtrend
        return False
    
    @property
    def pattern_count(self) -> int:
        """Total number of detected patterns."""
        return len(self.candlestick_patterns) + len(self.chart_patterns)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for API response."""
        from dataclasses import asdict
        
        return {
            "symbol": self.symbol,
            "timeframe": self.timeframe,
            "timestamp": self.timestamp,
            "current_price": self.current_price,
            "bias": self.bias,
            "bias_strength": self.bias_strength,
            
            # Single candle patterns
            "single_candle_patterns": [asdict(p) for p in self.single_candle_patterns],
            "single_pattern_count": len(self.single_candle_patterns),
            
            # Multi-candle patterns
            "candlestick_patterns": [asdict(p) for p in self.candlestick_patterns],
            "chart_patterns": [asdict(p) for p in self.chart_patterns],
            "pattern_count": self.pattern_count,
            
            # Pattern analysis
            "pattern_analysis": self.pattern_analysis.to_dict() if self.pattern_analysis else None,
            
            # Interpretation
            "interpretation": self.interpretation.to_dict() if self.interpretation else None,
            
            # Volume
            "volume_profile": self.volume_profile.to_dict() if self.volume_profile else None,
            
            # Core Engine data counts
            "swing_count": len(self.swings),
            "bos_count": len(self.structure_breaks),
            "choch_count": len(self.character_changes),
            "sr_zone_count": len(self.sr_zones),
            "fvg_count": len(self.fair_value_gaps),
            
            # Levels
            "nearest_resistance": self.nearest_resistance,
            "nearest_support": self.nearest_support,
            
            # MTF
            "mtf_context": asdict(self.mtf_context) if self.mtf_context else None,
            
            # Signals
            "signals": self.signals,
        }

