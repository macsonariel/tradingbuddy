"""Price Action Pipeline - Orchestrates price action analysis.

Integrates:
- Single candlestick pattern detection (doji, hammer, etc.)
- Multi-candle pattern detection (engulfing, morning star, etc.)
- Pattern analysis and clustering
- Pattern interpretation into signals
- Volume analysis
- Shared price behavior indicators
- Core Engine data (S/R, structure, FVGs, MTF)
"""

from typing import List, Optional, Dict, Any
from dataclasses import asdict

from backend.chart.engines.core.schemas import Candle, MarketSnapshot
from backend.chart.engines.core.pipeline import Pipeline as CorePipeline

from backend.chart.engines.price_action.schemas import (
    PriceActionSnapshot,
    CandlestickPattern,
    ChartPattern,
    VolumeProfile,
)
from backend.chart.engines.price_action.schemas.snapshot import (
    PriceBehavior,
    MultiTimeframeContext,
)
from backend.chart.engines.price_action.detectors import (
    detect_candlestick_patterns,
    detect_single_candle_patterns,
)
from backend.chart.engines.price_action.analyzers import analyze_patterns
from backend.chart.engines.price_action.interpreter import PriceActionInterpreter
from backend.chart.engines.indicators.volume import analyze_volume
from backend.chart.engines.indicators.momentum import calculate_momentum
from backend.chart.engines.indicators.price_behavior import detect_rejections, detect_compression


class PriceActionPipeline:
    """Pipeline for Price Action analysis.
    
    This pipeline:
    1. Runs Core Engine analysis (or accepts existing)
    2. Detects candlestick patterns
    3. Detects chart patterns (TODO)
    4. Analyzes volume
    5. Analyzes price behavior
    6. Combines everything into PriceActionSnapshot
    """
    
    def __init__(self):
        self.core_pipeline = CorePipeline()
    
    def run(
        self,
        candles: List[Candle],
        symbol: str = "UNKNOWN",
        timeframe: str = "1h",
        htf_swings: List = None,
        core_snapshot: MarketSnapshot = None,
    ) -> PriceActionSnapshot:
        """Run the Price Action analysis pipeline.
        
        Args:
            candles: Raw candle data
            symbol: Trading symbol
            timeframe: Timeframe string
            htf_swings: Higher timeframe swings for MTF analysis
            core_snapshot: Optional pre-computed Core Engine snapshot
            
        Returns:
            PriceActionSnapshot with complete analysis
        """
        if not candles:
            return self._empty_snapshot(symbol, timeframe)
        
        current_price = candles[-1].close
        timestamp = candles[-1].timestamp
        
        # ========== STAGE 1: Core Engine Analysis ==========
        # Either use provided snapshot or run Core Engine
        if core_snapshot is None:
            core_snapshot = self.core_pipeline.run(
                candles=candles,
                symbol=symbol,
                timeframe=timeframe,
                htf_swings=htf_swings,
            )
        
        # ========== STAGE 2: Single Candlestick Patterns ==========
        # Get S/R levels for pattern context
        sr_levels = []
        if core_snapshot.sr_zones:
            sr_levels = [z.midpoint for z in core_snapshot.sr_zones]
        
        # Get active zone bounds (zones are ordered most recent first, so [0] is active)
        zone_start_index = None
        zone_end_index = None
        if core_snapshot.drawing_zones:
            # The first zone is the active (most recent) one - zones are reversed
            active_zone = core_snapshot.drawing_zones[0]
            zone_start_index = getattr(active_zone, 'start_index', None)
            zone_end_index = getattr(active_zone, 'end_index', None)
            print(f"[PA Pipeline] Active zone: indices {zone_start_index} to {zone_end_index}")
        else:
            print(f"[PA Pipeline] No drawing_zones found in core_snapshot")
        
        single_candle_patterns = detect_single_candle_patterns(candles, sr_levels)
        single_before_filter = len(single_candle_patterns)
        
        # Filter single candle patterns to active zone
        if zone_start_index is not None and zone_end_index is not None:
            single_candle_patterns = [
                p for p in single_candle_patterns
                if zone_start_index <= p.index <= zone_end_index
            ]
            print(f"[PA Pipeline] Single patterns: {single_before_filter} -> {len(single_candle_patterns)} after zone filter")
        
        # ========== STAGE 3: Multi-Candlestick Patterns ==========
        candlestick_patterns = detect_candlestick_patterns(candles)
        multi_before_filter = len(candlestick_patterns)
        
        # Filter multi-candle patterns to active zone
        if zone_start_index is not None and zone_end_index is not None:
            candlestick_patterns = [
                p for p in candlestick_patterns
                if zone_start_index <= p.index <= zone_end_index
            ]
            print(f"[PA Pipeline] Multi patterns: {multi_before_filter} -> {len(candlestick_patterns)} after zone filter")
        
        recent_candlestick = candlestick_patterns[0] if candlestick_patterns else None
        
        # ========== STAGE 4: Pattern Analysis ==========
        pattern_analysis = analyze_patterns(candles, sr_levels, core_snapshot.swings, zone_start_index, zone_end_index)
        
        # ========== STAGE 5: Volume Analysis ==========
        volume_profile, volume_bars = analyze_volume(candles)
        
        # ========== STAGE 6: Price Behavior ==========
        # Get key levels from Core Engine S/R zones
        key_levels = []
        if core_snapshot.sr_zones:
            for zone in core_snapshot.sr_zones:
                key_levels.append(zone.midpoint)
        
        # Detect rejections at key levels
        rejections = detect_rejections(candles, key_levels)
        rejection_zones = self._find_rejection_zones(rejections)
        
        # Detect compression
        compression = detect_compression(candles)
        
        # Calculate momentum
        momentum = calculate_momentum(candles)
        
        # Count unfilled gaps
        unfilled_gaps_above = 0
        unfilled_gaps_below = 0
        for fvg in core_snapshot.fair_value_gaps:
            if not fvg.filled:
                midpoint = (fvg.high + fvg.low) / 2
                if midpoint > current_price:
                    unfilled_gaps_above += 1
                else:
                    unfilled_gaps_below += 1
        
        price_behavior = PriceBehavior(
            rejection_zones=rejection_zones,
            recent_rejections=len([r for r in rejections if r.index > len(candles) - 10]),
            momentum_direction=momentum.direction,
            momentum_strength=momentum.strength,
            momentum_divergence=momentum.has_divergence,
            unfilled_gaps_above=unfilled_gaps_above,
            unfilled_gaps_below=unfilled_gaps_below,
            is_compressed=compression.is_compressed,
            compression_bars=compression.compression_bars,
        )
        
        # ========== STAGE 7: Multi-Timeframe Context ==========
        # Extract from Core Engine's HTF classification
        mtf_context = self._build_mtf_context(core_snapshot, timeframe)
        
        # ========== STAGE 8: Find Nearest Levels ==========
        nearest_resistance, nearest_support = self._find_nearest_levels(
            current_price,
            core_snapshot.sr_zones,
            core_snapshot.protected_levels,
        )
        
        # ========== STAGE 9: Interpret Patterns ==========
        interpreter = PriceActionInterpreter()
        interpretation = interpreter.interpret(
            pattern_analysis=pattern_analysis,
            current_trend=core_snapshot.bias,
            current_price=current_price,
            nearest_support=nearest_support,
            nearest_resistance=nearest_resistance,
        )
        
        # ========== STAGE 10: Compute Overall Bias ==========
        bias, bias_strength = self._compute_bias(
            core_snapshot,
            candlestick_patterns,
            volume_profile,
            price_behavior,
        )
        
        # ========== STAGE 11: Generate Signals ==========
        signals = self._generate_signals(
            candlestick_patterns,
            volume_profile,
            price_behavior,
            bias,
        )
        
        # ========== BUILD SNAPSHOT ==========
        return PriceActionSnapshot(
            symbol=symbol,
            timeframe=timeframe,
            timestamp=timestamp,
            current_price=current_price,
            
            # Single candlestick patterns
            single_candle_patterns=single_candle_patterns,
            
            # Multi-candlestick patterns
            candlestick_patterns=candlestick_patterns,
            recent_candlestick=recent_candlestick,
            chart_patterns=[],  # TODO: Implement chart pattern detection
            
            # Pattern analysis
            pattern_analysis=pattern_analysis,
            
            # Interpretation
            interpretation=interpretation,
            
            # Volume
            volume_profile=volume_profile,
            volume_bars=volume_bars,
            price_behavior=price_behavior,
            
            # Imported from Core Engine
            swings=core_snapshot.swings,
            structure_breaks=core_snapshot.structure_breaks,
            character_changes=core_snapshot.character_changes,
            protected_levels=core_snapshot.protected_levels,
            sr_zones=core_snapshot.sr_zones,
            fair_value_gaps=core_snapshot.fair_value_gaps,
            mtf_context=mtf_context,
            
            # Combined analysis
            bias=bias,
            bias_strength=bias_strength,
            nearest_resistance=nearest_resistance,
            nearest_support=nearest_support,
            signals=signals,
        )
    
    def _empty_snapshot(self, symbol: str, timeframe: str) -> PriceActionSnapshot:
        """Return empty snapshot when no data available."""
        return PriceActionSnapshot(
            symbol=symbol,
            timeframe=timeframe,
            timestamp=0,
            current_price=0.0,
        )
    
    def _build_mtf_context(
        self,
        core_snapshot: MarketSnapshot,
        ltf_timeframe: str
    ) -> MultiTimeframeContext:
        """Build multi-timeframe context from Core Engine data."""
        # Get HTF timeframe from Core Engine's classification
        htf_timeframe = self._get_htf_timeframe(ltf_timeframe)
        
        # Determine HTF bias from external swings
        htf_bias = "neutral"
        if core_snapshot.external_high and core_snapshot.external_low:
            if core_snapshot.current_price > (core_snapshot.external_high.price + core_snapshot.external_low.price) / 2:
                htf_bias = "bullish"
            else:
                htf_bias = "bearish"
        
        # Determine LTF trend from recent structure
        ltf_trend = core_snapshot.bias
        
        # Check alignment
        if htf_bias == ltf_trend and htf_bias != "neutral":
            alignment = "aligned"
        elif htf_bias != "neutral" and ltf_trend != "neutral" and htf_bias != ltf_trend:
            alignment = "divergent"
        else:
            alignment = "neutral"
        
        return MultiTimeframeContext(
            htf_bias=htf_bias,
            htf_trend=htf_bias,  # Simplified
            ltf_trend=ltf_trend,
            alignment=alignment,
            htf_resistance=core_snapshot.external_high.price if core_snapshot.external_high else None,
            htf_support=core_snapshot.external_low.price if core_snapshot.external_low else None,
            htf_timeframe=htf_timeframe,
            ltf_timeframe=ltf_timeframe,
        )
    
    def _get_htf_timeframe(self, ltf: str) -> str:
        """Get the HTF for a given LTF."""
        htf_map = {
            "1m": "5m",
            "5m": "15m",
            "15m": "1h",
            "30m": "4h",
            "1h": "4h",
            "4h": "1d",
            "1d": "1w",
        }
        return htf_map.get(ltf, "4h")
    
    def _find_rejection_zones(self, rejections) -> List[float]:
        """Find price zones with multiple rejections."""
        if not rejections:
            return []
        
        # Group rejections by price level (with tolerance)
        zones = {}
        tolerance = 0.001  # 0.1% grouping
        
        for rej in rejections:
            found = False
            for zone_price in zones:
                if abs(rej.price_level - zone_price) / zone_price < tolerance:
                    zones[zone_price] += 1
                    found = True
                    break
            if not found:
                zones[rej.price_level] = 1
        
        # Return zones with multiple rejections
        return [price for price, count in zones.items() if count >= 2]
    
    def _compute_bias(
        self,
        core_snapshot: MarketSnapshot,
        candlestick_patterns: List[CandlestickPattern],
        volume_profile: VolumeProfile,
        price_behavior: PriceBehavior,
    ) -> tuple[str, float]:
        """Compute overall bias from all factors."""
        bullish_score = 0.0
        bearish_score = 0.0
        
        # Core Engine bias (weight: 0.3)
        if core_snapshot.bias == "bullish":
            bullish_score += 0.3
        elif core_snapshot.bias == "bearish":
            bearish_score += 0.3
        
        # Recent candlestick patterns (weight: 0.2)
        recent_patterns = [p for p in candlestick_patterns if p.index > len(core_snapshot.swings) - 5]
        for p in recent_patterns[:3]:  # Last 3 patterns
            if p.direction == "bullish":
                bullish_score += 0.07
            elif p.direction == "bearish":
                bearish_score += 0.07
        
        # Volume confirmation (weight: 0.2)
        if volume_profile.trend_confirmation == "bullish":
            bullish_score += 0.2
        elif volume_profile.trend_confirmation == "bearish":
            bearish_score += 0.2
        
        # Momentum (weight: 0.2)
        if price_behavior.momentum_direction == "bullish":
            bullish_score += 0.2 * price_behavior.momentum_strength
        elif price_behavior.momentum_direction == "bearish":
            bearish_score += 0.2 * price_behavior.momentum_strength
        
        # FVG imbalance (weight: 0.1)
        if price_behavior.unfilled_gaps_above > price_behavior.unfilled_gaps_below:
            bullish_score += 0.1  # Gaps above = price likely to fill (go up)
        elif price_behavior.unfilled_gaps_below > price_behavior.unfilled_gaps_above:
            bearish_score += 0.1
        
        # Determine bias
        if bullish_score > bearish_score + 0.1:
            return "bullish", bullish_score
        elif bearish_score > bullish_score + 0.1:
            return "bearish", bearish_score
        else:
            return "neutral", max(bullish_score, bearish_score)
    
    def _find_nearest_levels(
        self,
        current_price: float,
        sr_zones,
        protected_levels,
    ) -> tuple[Optional[float], Optional[float]]:
        """Find nearest resistance and support."""
        resistance = None
        support = None
        
        # Collect all levels
        levels = []
        for zone in sr_zones:
            levels.append(zone.midpoint)
        for level in protected_levels:
            if not level.broken:
                levels.append(level.price)
        
        # Find nearest
        above = [l for l in levels if l > current_price]
        below = [l for l in levels if l < current_price]
        
        if above:
            resistance = min(above)
        if below:
            support = max(below)
        
        return resistance, support
    
    def _generate_signals(
        self,
        candlestick_patterns: List[CandlestickPattern],
        volume_profile: VolumeProfile,
        price_behavior: PriceBehavior,
        bias: str,
    ) -> List[Dict[str, Any]]:
        """Generate trading signals based on analysis."""
        signals = []
        
        # Signal from strong reversal pattern at key level
        for pattern in candlestick_patterns[:5]:  # Recent patterns
            if pattern.is_reversal and pattern.strength.value == "strong":
                if pattern.at_support and pattern.direction == "bullish":
                    signals.append({
                        "type": "reversal",
                        "direction": "bullish",
                        "source": f"candlestick_{pattern.pattern_type.value}",
                        "confidence": 0.7 if pattern.with_volume else 0.5,
                        "message": f"Bullish {pattern.pattern_type.value} at support",
                    })
                elif pattern.at_resistance and pattern.direction == "bearish":
                    signals.append({
                        "type": "reversal",
                        "direction": "bearish",
                        "source": f"candlestick_{pattern.pattern_type.value}",
                        "confidence": 0.7 if pattern.with_volume else 0.5,
                        "message": f"Bearish {pattern.pattern_type.value} at resistance",
                    })
        
        # Signal from volume exhaustion
        if volume_profile.exhaustion_detected:
            signals.append({
                "type": "exhaustion",
                "direction": "neutral",  # Could reverse either way
                "source": "volume",
                "confidence": 0.6,
                "message": "Climactic volume detected - potential exhaustion",
            })
        
        # Signal from compression (breakout pending)
        if price_behavior.is_compressed and price_behavior.compression_bars >= 5:
            signals.append({
                "type": "pending_breakout",
                "direction": bias,  # Likely direction based on overall bias
                "source": "compression",
                "confidence": 0.5,
                "message": f"Price compressed for {price_behavior.compression_bars} bars - breakout imminent",
            })
        
        return signals


def run_price_action_pipeline(
    candles: List[Candle],
    symbol: str = "UNKNOWN",
    timeframe: str = "1h",
    htf_swings: List = None,
) -> PriceActionSnapshot:
    """Convenience function to run Price Action analysis.
    
    Args:
        candles: Raw candle data
        symbol: Trading symbol
        timeframe: Timeframe string
        htf_swings: Higher timeframe swings
        
    Returns:
        PriceActionSnapshot with complete analysis
    """
    pipeline = PriceActionPipeline()
    return pipeline.run(candles, symbol, timeframe, htf_swings)

