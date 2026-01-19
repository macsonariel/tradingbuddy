"""Pattern Analyzer - High-level pattern analysis.

Combines single and multi-candle patterns with context to provide
actionable pattern analysis.
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any

from backend.chart.engines.core.schemas import Candle, SwingPoint
from backend.chart.engines.price_action.detectors.single_candle_patterns import (
    SingleCandlePattern,
    SingleCandleType,
    detect_single_candle_patterns,
)
from backend.chart.engines.price_action.detectors.candlestick_detector import (
    CandlestickPattern,
    detect_candlestick_patterns,
)


@dataclass
class PatternCluster:
    """A cluster of related patterns at a price level."""
    price_level: float
    patterns: List[SingleCandlePattern] = field(default_factory=list)
    dominant_signal: str = "neutral"
    cluster_strength: float = 0.0


@dataclass
class PatternAnalysis:
    """Complete pattern analysis result."""
    # All detected patterns
    single_patterns: List[SingleCandlePattern] = field(default_factory=list)
    multi_patterns: List[CandlestickPattern] = field(default_factory=list)
    
    # Recent significant patterns
    recent_single: Optional[SingleCandlePattern] = None
    recent_multi: Optional[CandlestickPattern] = None
    
    # Pattern clusters at key levels
    clusters: List[PatternCluster] = field(default_factory=list)
    
    # Summary
    bullish_count: int = 0
    bearish_count: int = 0
    neutral_count: int = 0
    dominant_signal: str = "neutral"
    signal_strength: float = 0.0
    
    # Key findings
    key_patterns: List[Dict[str, Any]] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for API response."""
        from dataclasses import asdict
        
        return {
            "single_pattern_count": len(self.single_patterns),
            "multi_pattern_count": len(self.multi_patterns),
            "bullish_count": self.bullish_count,
            "bearish_count": self.bearish_count,
            "neutral_count": self.neutral_count,
            "dominant_signal": self.dominant_signal,
            "signal_strength": self.signal_strength,
            "recent_single": asdict(self.recent_single) if self.recent_single else None,
            "recent_multi": asdict(self.recent_multi) if self.recent_multi else None,
            "key_patterns": self.key_patterns,
            "cluster_count": len(self.clusters),
        }


class PatternAnalyzer:
    """Analyzer that combines pattern detection with context analysis."""
    
    def __init__(self, lookback_single: int = 20, lookback_multi: int = 50):
        """Initialize pattern analyzer.
        
        Args:
            lookback_single: How many recent candles to analyze for single patterns
            lookback_multi: How many candles for multi-candle patterns
        """
        self.lookback_single = lookback_single
        self.lookback_multi = lookback_multi
    
    def analyze(
        self,
        candles: List[Candle],
        sr_levels: List[float] = None,
        swings: List[SwingPoint] = None,
        zone_start_index: Optional[int] = None,
        zone_end_index: Optional[int] = None,
    ) -> PatternAnalysis:
        """Perform complete pattern analysis.
        
        Args:
            candles: Candle data
            sr_levels: Support/resistance levels for context
            swings: Swing points for additional context
            zone_start_index: If provided, only include patterns at or after this index
            zone_end_index: If provided, only include patterns at or before this index
            
        Returns:
            PatternAnalysis with all findings
        """
        if not candles:
            return PatternAnalysis()
        
        # Detect patterns
        single_patterns = detect_single_candle_patterns(candles, sr_levels)
        multi_patterns = detect_candlestick_patterns(candles)
        
        # Filter patterns to active zone if bounds provided
        if zone_start_index is not None or zone_end_index is not None:
            start_idx = zone_start_index if zone_start_index is not None else 0
            end_idx = zone_end_index if zone_end_index is not None else len(candles) - 1
            
            single_patterns = [
                p for p in single_patterns
                if start_idx <= p.index <= end_idx
            ]
            multi_patterns = [
                p for p in multi_patterns
                if start_idx <= p.index <= end_idx
            ]
        
        # Get recent patterns
        recent_single = single_patterns[0] if single_patterns else None
        recent_multi = multi_patterns[0] if multi_patterns else None
        
        # Count by signal
        bullish = sum(1 for p in single_patterns if p.signal == "bullish")
        bearish = sum(1 for p in single_patterns if p.signal == "bearish")
        neutral = sum(1 for p in single_patterns if p.signal == "neutral")
        
        # Add multi-pattern counts
        bullish += sum(1 for p in multi_patterns if p.direction == "bullish")
        bearish += sum(1 for p in multi_patterns if p.direction == "bearish")
        neutral += sum(1 for p in multi_patterns if p.direction == "neutral")
        
        # Determine dominant signal
        total = bullish + bearish + neutral
        if total > 0:
            if bullish > bearish and bullish > neutral:
                dominant = "bullish"
                strength = bullish / total
            elif bearish > bullish and bearish > neutral:
                dominant = "bearish"
                strength = bearish / total
            else:
                dominant = "neutral"
                strength = neutral / total
        else:
            dominant = "neutral"
            strength = 0.0
        
        # Find pattern clusters at key levels
        clusters = self._find_clusters(single_patterns, sr_levels)
        
        # Identify key patterns (high reliability + good context)
        key_patterns = self._identify_key_patterns(
            single_patterns, multi_patterns, sr_levels
        )
        
        return PatternAnalysis(
            single_patterns=single_patterns,
            multi_patterns=multi_patterns,
            recent_single=recent_single,
            recent_multi=recent_multi,
            clusters=clusters,
            bullish_count=bullish,
            bearish_count=bearish,
            neutral_count=neutral,
            dominant_signal=dominant,
            signal_strength=strength,
            key_patterns=key_patterns,
        )
    
    def _find_clusters(
        self,
        patterns: List[SingleCandlePattern],
        sr_levels: List[float],
    ) -> List[PatternCluster]:
        """Find clusters of patterns at price levels."""
        if not sr_levels or not patterns:
            return []
        
        clusters = []
        tolerance_pct = 0.01  # 1% tolerance
        
        for level in sr_levels:
            tolerance = level * tolerance_pct
            
            # Find patterns near this level
            nearby = [
                p for p in patterns
                if abs(p.close_price - level) < tolerance or
                   abs(p.high_price - level) < tolerance or
                   abs(p.low_price - level) < tolerance
            ]
            
            if len(nearby) >= 2:
                # Determine dominant signal
                bullish = sum(1 for p in nearby if p.signal == "bullish")
                bearish = sum(1 for p in nearby if p.signal == "bearish")
                
                if bullish > bearish:
                    dominant = "bullish"
                elif bearish > bullish:
                    dominant = "bearish"
                else:
                    dominant = "neutral"
                
                # Calculate cluster strength
                strength = sum(p.strength for p in nearby) / len(nearby)
                
                clusters.append(PatternCluster(
                    price_level=level,
                    patterns=nearby,
                    dominant_signal=dominant,
                    cluster_strength=strength,
                ))
        
        return clusters
    
    def _identify_key_patterns(
        self,
        single_patterns: List[SingleCandlePattern],
        multi_patterns: List[CandlestickPattern],
        sr_levels: List[float],
    ) -> List[Dict[str, Any]]:
        """Identify the most significant patterns."""
        key_patterns = []
        
        # High reliability single patterns
        for p in single_patterns[:10]:  # Recent patterns
            if p.reliability >= 0.65 or p.strength >= 0.7:
                importance = "high" if p.reliability >= 0.7 else "medium"
                
                key_patterns.append({
                    "type": "single",
                    "pattern": p.pattern_type.value,
                    "signal": p.signal,
                    "meaning": p.meaning,
                    "index": p.index,
                    "importance": importance,
                    "at_sr": p.at_support or p.at_resistance,
                })
        
        # Strong multi-candle patterns
        for p in multi_patterns[:5]:
            if p.strength.value == "strong":
                key_patterns.append({
                    "type": "multi",
                    "pattern": p.pattern_type.value,
                    "signal": p.direction,
                    "index": p.index,
                    "importance": "high",
                    "candle_count": p.candle_count,
                })
        
        return key_patterns


def analyze_patterns(
    candles: List[Candle],
    sr_levels: List[float] = None,
    swings: List[SwingPoint] = None,
    zone_start_index: Optional[int] = None,
    zone_end_index: Optional[int] = None,
) -> PatternAnalysis:
    """Convenience function to analyze patterns.
    
    Args:
        candles: Candle data
        sr_levels: S/R levels for context
        swings: Swing points for context
        zone_start_index: If provided, only include patterns at or after this index
        zone_end_index: If provided, only include patterns at or before this index
        
    Returns:
        PatternAnalysis with complete analysis
    """
    analyzer = PatternAnalyzer()
    return analyzer.analyze(candles, sr_levels, swings, zone_start_index, zone_end_index)

