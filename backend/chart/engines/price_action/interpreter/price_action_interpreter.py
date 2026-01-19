"""Price Action Interpreter - Translates patterns into market states.

Similar to Core Engine's interpreter, this translates Price Action
patterns into actionable market states and signals.
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
from enum import Enum

from backend.chart.engines.price_action.detectors.single_candle_patterns import (
    SingleCandlePattern,
    SingleCandleType,
)
from backend.chart.engines.price_action.analyzers.pattern_analyzer import PatternAnalysis


class PriceActionState(str, Enum):
    """Market state from price action perspective."""
    STRONG_BULLISH = "strong_bullish"
    BULLISH = "bullish"
    WEAK_BULLISH = "weak_bullish"
    NEUTRAL = "neutral"
    WEAK_BEARISH = "weak_bearish"
    BEARISH = "bearish"
    STRONG_BEARISH = "strong_bearish"
    REVERSAL_BULLISH = "reversal_bullish"    # Potential bullish reversal
    REVERSAL_BEARISH = "reversal_bearish"    # Potential bearish reversal
    INDECISION = "indecision"                # Market indecision


@dataclass
class PriceActionSignal:
    """A trading signal from price action analysis."""
    signal_type: str            # "entry", "exit", "warning", "reversal"
    direction: str              # "bullish", "bearish", "neutral"
    strength: float             # 0-1 confidence
    source_pattern: str         # Pattern that generated this signal
    message: str                # Human-readable message
    index: int                  # Candle index
    timestamp: int = 0


@dataclass
class InterpretationResult:
    """Result of price action interpretation."""
    state: PriceActionState
    state_strength: float           # 0-1 confidence in state
    
    # Signals
    signals: List[PriceActionSignal] = field(default_factory=list)
    primary_signal: Optional[PriceActionSignal] = None
    
    # Context
    trend_alignment: str = "neutral"  # "aligned", "counter", "neutral"
    sr_context: str = "none"          # "at_support", "at_resistance", "between", "none"
    
    # Summary
    bias: str = "neutral"
    action_suggested: str = "wait"    # "buy", "sell", "wait", "close_long", "close_short"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for API response."""
        return {
            "state": self.state.value,
            "state_strength": self.state_strength,
            "signal_count": len(self.signals),
            "primary_signal": {
                "type": self.primary_signal.signal_type,
                "direction": self.primary_signal.direction,
                "message": self.primary_signal.message,
            } if self.primary_signal else None,
            "bias": self.bias,
            "action_suggested": self.action_suggested,
            "trend_alignment": self.trend_alignment,
            "sr_context": self.sr_context,
        }


class PriceActionInterpreter:
    """Interprets price action patterns into market states and signals."""
    
    def __init__(self):
        self.signals: List[PriceActionSignal] = []
    
    def interpret(
        self,
        pattern_analysis: PatternAnalysis,
        current_trend: str = "neutral",
        current_price: float = 0,
        nearest_support: float = None,
        nearest_resistance: float = None,
    ) -> InterpretationResult:
        """Interpret pattern analysis into actionable state.
        
        Args:
            pattern_analysis: Result from PatternAnalyzer
            current_trend: Current market trend ("bullish", "bearish", "neutral")
            current_price: Current price for S/R context
            nearest_support: Nearest support level
            nearest_resistance: Nearest resistance level
            
        Returns:
            InterpretationResult with state and signals
        """
        self.signals = []
        
        # Determine S/R context
        sr_context = self._get_sr_context(
            current_price, nearest_support, nearest_resistance
        )
        
        # Generate signals from patterns
        self._generate_signals(pattern_analysis, sr_context, current_trend)
        
        # Determine market state
        state, state_strength = self._determine_state(
            pattern_analysis, current_trend, sr_context
        )
        
        # Determine trend alignment
        trend_alignment = self._check_trend_alignment(
            pattern_analysis.dominant_signal, current_trend
        )
        
        # Get primary signal (most important)
        primary_signal = self._get_primary_signal()
        
        # Determine suggested action
        action = self._suggest_action(state, primary_signal, sr_context)
        
        return InterpretationResult(
            state=state,
            state_strength=state_strength,
            signals=self.signals,
            primary_signal=primary_signal,
            trend_alignment=trend_alignment,
            sr_context=sr_context,
            bias=pattern_analysis.dominant_signal,
            action_suggested=action,
        )
    
    def _get_sr_context(
        self,
        price: float,
        support: float,
        resistance: float,
    ) -> str:
        """Determine S/R context for current price."""
        if not price:
            return "none"
        
        tolerance_pct = 0.01  # 1%
        
        if support and abs(price - support) / price < tolerance_pct:
            return "at_support"
        if resistance and abs(price - resistance) / price < tolerance_pct:
            return "at_resistance"
        if support and resistance:
            return "between"
        return "none"
    
    def _generate_signals(
        self,
        analysis: PatternAnalysis,
        sr_context: str,
        trend: str,
    ):
        """Generate trading signals from patterns."""
        # Signals from recent single patterns
        if analysis.recent_single:
            p = analysis.recent_single
            signal = self._pattern_to_signal(p, sr_context, trend)
            if signal:
                self.signals.append(signal)
        
        # Signals from key patterns
        for kp in analysis.key_patterns:
            if kp["importance"] == "high":
                signal = PriceActionSignal(
                    signal_type="entry" if kp["signal"] != "neutral" else "warning",
                    direction=kp["signal"],
                    strength=0.7 if kp.get("at_sr") else 0.6,
                    source_pattern=kp["pattern"],
                    message=kp.get("meaning", f"{kp['pattern']} pattern detected"),
                    index=kp["index"],
                )
                self.signals.append(signal)
        
        # Reversal signals at S/R
        if sr_context == "at_support" and analysis.dominant_signal == "bullish":
            self.signals.append(PriceActionSignal(
                signal_type="reversal",
                direction="bullish",
                strength=0.7,
                source_pattern="sr_confluence",
                message="Bullish patterns at support - potential reversal zone",
                index=analysis.recent_single.index if analysis.recent_single else 0,
            ))
        
        if sr_context == "at_resistance" and analysis.dominant_signal == "bearish":
            self.signals.append(PriceActionSignal(
                signal_type="reversal",
                direction="bearish",
                strength=0.7,
                source_pattern="sr_confluence",
                message="Bearish patterns at resistance - potential reversal zone",
                index=analysis.recent_single.index if analysis.recent_single else 0,
            ))
    
    def _pattern_to_signal(
        self,
        pattern: SingleCandlePattern,
        sr_context: str,
        trend: str,
    ) -> Optional[PriceActionSignal]:
        """Convert a single pattern to a signal."""
        # High-confidence reversal patterns
        reversal_patterns = {
            SingleCandleType.HAMMER,
            SingleCandleType.SHOOTING_STAR,
            SingleCandleType.DOJI_GRAVESTONE,
        }
        
        # Continuation patterns
        continuation_patterns = {
            SingleCandleType.MARUBOZU_BULLISH,
            SingleCandleType.MARUBOZU_BEARISH,
        }
        
        signal_type = "entry"
        strength = pattern.strength
        
        # Boost for reversal patterns at S/R
        if pattern.pattern_type in reversal_patterns:
            signal_type = "reversal"
            if (pattern.signal == "bullish" and sr_context == "at_support") or \
               (pattern.signal == "bearish" and sr_context == "at_resistance"):
                strength = min(strength + 0.2, 1.0)
        
        # Strong continuation signals
        if pattern.pattern_type in continuation_patterns:
            signal_type = "entry"
            if (pattern.signal == "bullish" and trend == "bullish") or \
               (pattern.signal == "bearish" and trend == "bearish"):
                strength = min(strength + 0.15, 1.0)
        
        # Only generate signals for significant patterns
        if strength < 0.4:
            return None
        
        return PriceActionSignal(
            signal_type=signal_type,
            direction=pattern.signal,
            strength=strength,
            source_pattern=pattern.pattern_type.value,
            message=pattern.meaning,
            index=pattern.index,
            timestamp=pattern.timestamp,
        )
    
    def _determine_state(
        self,
        analysis: PatternAnalysis,
        trend: str,
        sr_context: str,
    ) -> tuple[PriceActionState, float]:
        """Determine overall price action state."""
        bullish = analysis.bullish_count
        bearish = analysis.bearish_count
        total = bullish + bearish + analysis.neutral_count
        
        if total == 0:
            return PriceActionState.NEUTRAL, 0.0
        
        bullish_ratio = bullish / total
        bearish_ratio = bearish / total
        
        # Check for strong signals
        has_strong_bullish = any(
            p.reliability >= 0.7 and p.signal == "bullish"
            for p in analysis.single_patterns[:5]
        )
        has_strong_bearish = any(
            p.reliability >= 0.7 and p.signal == "bearish"
            for p in analysis.single_patterns[:5]
        )
        
        # Determine state
        if bullish_ratio > 0.7 and has_strong_bullish:
            return PriceActionState.STRONG_BULLISH, bullish_ratio
        
        if bearish_ratio > 0.7 and has_strong_bearish:
            return PriceActionState.STRONG_BEARISH, bearish_ratio
        
        if bullish_ratio > 0.6:
            if sr_context == "at_support":
                return PriceActionState.REVERSAL_BULLISH, bullish_ratio
            return PriceActionState.BULLISH, bullish_ratio
        
        if bearish_ratio > 0.6:
            if sr_context == "at_resistance":
                return PriceActionState.REVERSAL_BEARISH, bearish_ratio
            return PriceActionState.BEARISH, bearish_ratio
        
        if bullish_ratio > 0.4:
            return PriceActionState.WEAK_BULLISH, bullish_ratio
        
        if bearish_ratio > 0.4:
            return PriceActionState.WEAK_BEARISH, bearish_ratio
        
        # High neutral = indecision
        if analysis.neutral_count > (bullish + bearish):
            return PriceActionState.INDECISION, analysis.neutral_count / total
        
        return PriceActionState.NEUTRAL, 0.5
    
    def _check_trend_alignment(
        self,
        pattern_signal: str,
        market_trend: str,
    ) -> str:
        """Check if patterns align with market trend."""
        if pattern_signal == "neutral" or market_trend == "neutral":
            return "neutral"
        
        if pattern_signal == market_trend:
            return "aligned"
        
        return "counter"
    
    def _get_primary_signal(self) -> Optional[PriceActionSignal]:
        """Get the most important signal."""
        if not self.signals:
            return None
        
        # Sort by strength
        return max(self.signals, key=lambda s: s.strength)
    
    def _suggest_action(
        self,
        state: PriceActionState,
        signal: Optional[PriceActionSignal],
        sr_context: str,
    ) -> str:
        """Suggest action based on state and signals."""
        if not signal or signal.strength < 0.5:
            return "wait"
        
        # Strong states suggest action
        if state == PriceActionState.STRONG_BULLISH:
            return "buy"
        if state == PriceActionState.STRONG_BEARISH:
            return "sell"
        
        # Reversal states at S/R
        if state == PriceActionState.REVERSAL_BULLISH and sr_context == "at_support":
            return "buy"
        if state == PriceActionState.REVERSAL_BEARISH and sr_context == "at_resistance":
            return "sell"
        
        # Signal-based
        if signal.signal_type == "entry":
            if signal.direction == "bullish" and signal.strength >= 0.6:
                return "buy"
            if signal.direction == "bearish" and signal.strength >= 0.6:
                return "sell"
        
        return "wait"

