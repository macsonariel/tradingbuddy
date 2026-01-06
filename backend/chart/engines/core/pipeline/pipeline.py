"""Core Pipeline - 8-Layer Analysis Orchestration.

Layers:
1. Structure Skeleton - External structure frame
2. Structural Sections - Segment by structure
3. Internal Structure - Per-section internals
4. Events - Structure breaks, sweeps, shifts
5. Market State - State machine
6. Importance Scoring - Score elements
7. Interpretation - Generate meaning
8. Visualization - Apply limits and styling

This pipeline refactors the original linear detection into
a hierarchical, context-aware analysis system.
"""
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field

from backend.chart.engines.core.schemas import (
    Candle, SwingPoint, Leg, StructureBreak, CharacterChange,
    ProtectedLevel, PriceRange, LiquidityPool, LiquiditySweep,
    FairValueGap, MarketSnapshot
)
from backend.chart.engines.core.detectors import (
    detect_swings, score_swings, classify_swings,
    detect_structure_events, detect_legs, track_levels,
    detect_liquidity, detect_fvgs, detect_ranges
)
from backend.chart.engines.core.pipeline.skeleton import StructureSkeleton, build_skeleton
from backend.chart.engines.core.pipeline.sections import (
    StructuralSection, SectionType, segment_by_structure, get_current_section
)
from backend.chart.engines.core.universal_interpreter.state_machine import (
    MarketState, MarketBias, MarketPhase, StateSnapshot
)
from backend.chart.engines.core.importance import ImportanceScore, LifecycleState
from backend.chart.engines.core.importance.scorer import ImportanceScorer
from backend.chart.engines.core.importance.selector import (
    select_elements, filter_included, SelectedElement, get_visual_style
)


@dataclass
class AnalysisResult:
    """Complete result from 8-layer pipeline."""
    # Metadata
    symbol: str
    timeframe: str
    timestamp: int
    current_price: float
    
    # Layer 1: Structure Skeleton
    skeleton: StructureSkeleton = None
    
    # Layer 2: Structural Sections
    sections: List[StructuralSection] = field(default_factory=list)
    current_section: StructuralSection = None
    
    # Layer 5: Market State
    market_state: MarketState = MarketState.NEUTRAL
    market_bias: MarketBias = MarketBias.NEUTRAL
    market_phase: MarketPhase = MarketPhase.ACCUMULATION
    state_confidence: float = 0.0
    state_reason: str = ""
    
    # Layer 6: Scored Elements (top N per category)
    scored_elements: List[SelectedElement] = field(default_factory=list)
    
    # Raw data (for compatibility)
    snapshot: MarketSnapshot = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "symbol": self.symbol,
            "timeframe": self.timeframe,
            "timestamp": self.timestamp,
            "current_price": self.current_price,
            
            # Skeleton
            "skeleton": self.skeleton.to_dict() if self.skeleton else None,
            
            # Sections
            "sections": [s.to_dict() for s in self.sections],
            "current_section": self.current_section.to_dict() if self.current_section else None,
            
            # State
            "market_state": self.market_state.name if self.market_state else None,
            "market_bias": self.market_bias.name if self.market_bias else None,
            "market_phase": self.market_phase.name if self.market_phase else None,
            "state_confidence": self.state_confidence,
            "state_reason": self.state_reason,
            
            # Scored elements (only included ones)
            "important_elements": [
                {
                    "type": e.score.element_type,
                    "score": e.score.final_score,
                    "explanation": e.score.one_sentence,
                    "visual": e.visual,
                }
                for e in self.scored_elements if e.included
            ],
        }


class Pipeline:
    """8-Layer Analysis Pipeline.
    
    Execution order:
    1. Detect raw elements (swings, legs, structure, etc.)
    2. Build skeleton (Layer 1)
    3. Segment into sections (Layer 2)
    4. Analyze internal structure (Layer 3 - within sections)
    5. Collect events (Layer 4)
    6. Determine market state (Layer 5)
    7. Score by importance (Layer 6)
    8. Select and style (Layer 7-8)
    """
    
    def run(
        self,
        candles: List[Candle],
        symbol: str,
        timeframe: str
    ) -> AnalysisResult:
        """Run the full 8-layer analysis pipeline."""
        if not candles:
            return self._empty_result(symbol, timeframe)
        
        # ============================================================
        # RAW DETECTION (Pre-Layer - gather all data)
        # ============================================================
        
        # Stage 1: Swings
        swings = detect_swings(candles, timeframe)
        swings = score_swings(candles, swings)
        swings = classify_swings(swings)
        
        # Stage 2: Legs
        legs = detect_legs(candles, swings, timeframe)
        
        # Stage 3: Structure events
        structure_breaks, character_changes = detect_structure_events(
            candles, swings, timeframe
        )
        
        # Stage 4: Levels
        protected_levels = track_levels(
            swings, structure_breaks, candles, timeframe
        )
        
        # Stage 5: Liquidity
        pools, sweeps = detect_liquidity(candles, swings, timeframe)
        
        # Stage 6: Imbalances
        fvgs = detect_fvgs(candles, timeframe)
        
        # Stage 7: Ranges
        ranges = detect_ranges(candles, timeframe)
        
        # ============================================================
        # LAYER 1: Structure Skeleton
        # ============================================================
        skeleton = build_skeleton(swings, legs)
        
        # ============================================================
        # LAYER 2: Structural Sections
        # ============================================================
        sections = segment_by_structure(
            skeleton, legs, swings, structure_breaks, character_changes
        )
        current_section = get_current_section(sections)
        
        # ============================================================
        # LAYER 3: Internal Structure (per section)
        # Already populated by segment_by_structure
        # ============================================================
        
        # ============================================================
        # LAYER 4: Events
        # Already collected (structure_breaks, character_changes, sweeps)
        # ============================================================
        
        # ============================================================
        # LAYER 5: Market State
        # ============================================================
        market_state, market_bias, market_phase, state_confidence, state_reason = (
            self._determine_market_state(skeleton, sections, structure_breaks, character_changes)
        )
        
        # ============================================================
        # LAYER 6: Importance Scoring
        # ============================================================
        
        # Calculate ATR for proximity scoring
        atr = self._calculate_atr(candles)
        
        # Collect all scorable elements
        all_elements = []
        all_elements.extend(swings)
        all_elements.extend(protected_levels)
        all_elements.extend(fvgs)
        all_elements.extend(structure_breaks)
        all_elements.extend(character_changes)
        all_elements.extend(pools)
        
        # Score all elements
        scorer = ImportanceScorer(atr=atr)
        current_leg_index = len(legs) - 1 if legs else 0
        
        scored = scorer.score_all(
            elements=all_elements,
            skeleton=skeleton,
            current_section=current_section,
            market_state=market_state,
            market_bias=market_bias,
            current_price=candles[-1].close,
            current_leg_index=current_leg_index
        )
        
        # ============================================================
        # LAYER 7-8: Selection and Visualization
        # ============================================================
        selected = select_elements(scored)
        
        # Create legacy snapshot for compatibility
        external_high = next(
            (s for s in swings if s.kind == "high" and s.degree == "external"),
            None
        )
        external_low = next(
            (s for s in swings if s.kind == "low" and s.degree == "external"),
            None
        )
        
        snapshot = MarketSnapshot(
            symbol=symbol,
            timeframe=timeframe,
            timestamp=candles[-1].timestamp,
            current_price=candles[-1].close,
            swings=swings,
            external_high=external_high,
            external_low=external_low,
            structure_breaks=structure_breaks,
            character_changes=character_changes,
            legs=legs,
            protected_levels=protected_levels,
            ranges=ranges,
            liquidity_pools=pools,
            recent_sweeps=sweeps,
            fair_value_gaps=fvgs,
            bias=skeleton.structural_bias
        )
        
        return AnalysisResult(
            symbol=symbol,
            timeframe=timeframe,
            timestamp=candles[-1].timestamp,
            current_price=candles[-1].close,
            skeleton=skeleton,
            sections=sections,
            current_section=current_section,
            market_state=market_state,
            market_bias=market_bias,
            market_phase=market_phase,
            state_confidence=state_confidence,
            state_reason=state_reason,
            scored_elements=selected,
            snapshot=snapshot,
        )
    
    def _determine_market_state(
        self,
        skeleton: StructureSkeleton,
        sections: List[StructuralSection],
        structure_breaks: List[StructureBreak],
        character_changes: List[CharacterChange]
    ) -> tuple:
        """Determine current market state from structure."""
        
        # Default values
        state = MarketState.NEUTRAL
        bias = MarketBias.NEUTRAL
        phase = MarketPhase.ACCUMULATION
        confidence = 0.5
        reason = ""
        
        # No data
        if not sections:
            return state, bias, phase, confidence, "No sections detected"
        
        current_section = sections[-1]
        
        # Determine bias from skeleton
        if skeleton.structural_bias == "bullish":
            bias = MarketBias.BULLISH
        elif skeleton.structural_bias == "bearish":
            bias = MarketBias.BEARISH
        
        # Determine state from current section
        if current_section.section_type == SectionType.IMPULSE:
            state = MarketState.CONTINUATION
            confidence = 0.8
            reason = f"In {current_section.direction} impulse section"
            
        elif current_section.section_type == SectionType.CORRECTION:
            state = MarketState.PULLBACK
            confidence = 0.7
            reason = f"In {current_section.direction} correction/pullback"
            
        elif current_section.section_type == SectionType.TRANSITION:
            state = MarketState.STRUCTURE_SHIFT
            confidence = 0.85
            reason = "CHoCH detected - structure shifting"
            
        elif current_section.section_type == SectionType.RANGE:
            state = MarketState.RANGING
            confidence = 0.6
            reason = "Consolidating in range"
        
        # Check for recent CHoCH (overrides)
        if character_changes:
            recent_choch = character_changes[-1]
            state = MarketState.STRUCTURE_SHIFT
            confidence = 0.9
            direction = "bullish" if recent_choch.direction == "up" else "bearish"
            reason = f"Recent CHoCH - {direction} structure shift"
            
            if direction == "bullish":
                bias = MarketBias.BULLISH
            else:
                bias = MarketBias.BEARISH
        
        # Determine phase
        if bias == MarketBias.BULLISH:
            if state == MarketState.CONTINUATION:
                phase = MarketPhase.MARKUP
            else:
                phase = MarketPhase.ACCUMULATION
        elif bias == MarketBias.BEARISH:
            if state == MarketState.CONTINUATION:
                phase = MarketPhase.MARKDOWN
            else:
                phase = MarketPhase.DISTRIBUTION
        
        return state, bias, phase, confidence, reason
    
    def _calculate_atr(self, candles: List[Candle], period: int = 14) -> float:
        """Calculate Average True Range."""
        if len(candles) < 2:
            return 100  # Default
        
        trs = []
        for i in range(1, len(candles)):
            high = candles[i].high
            low = candles[i].low
            prev_close = candles[i - 1].close
            
            tr = max(
                high - low,
                abs(high - prev_close),
                abs(low - prev_close)
            )
            trs.append(tr)
        
        if not trs:
            return 100
        
        # Simple average of last N TRs
        recent_trs = trs[-period:] if len(trs) >= period else trs
        return sum(recent_trs) / len(recent_trs)
    
    def _empty_result(self, symbol: str, timeframe: str) -> AnalysisResult:
        """Return empty result."""
        return AnalysisResult(
            symbol=symbol,
            timeframe=timeframe,
            timestamp=0,
            current_price=0.0
        )


def run_pipeline(
    candles: List[Candle],
    symbol: str,
    timeframe: str
) -> AnalysisResult:
    """Functional API for running new pipeline."""
    pipeline = Pipeline()
    return pipeline.run(candles, symbol, timeframe)


# Legacy API - returns MarketSnapshot for backward compatibility
def run_legacy_pipeline(
    candles: List[Candle],
    symbol: str,
    timeframe: str
) -> MarketSnapshot:
    """Run pipeline and return legacy MarketSnapshot."""
    result = run_pipeline(candles, symbol, timeframe)
    return result.snapshot
