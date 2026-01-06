"""Core Package - Universal Market Structure Analysis.

This is the shared foundation for ALL analysis engines.
Uses neutral terminology - concept-specific names are mapped
in their respective engine packages.

Structure:
- schemas/: Data models (SwingPoint, StructureBreak, etc.)
- detectors/: Fact detection (no interpretation)
- pipeline/: Orchestration and data flow
- universal_interpreter/: State machine and narrative

Canonical Naming:
- External/Internal (not macro/micro)
- StructureBreak (not BOS)
- CharacterChange (not CHoCH)
- ImpulseLeg/CorrectiveLeg (not displacement/pullback)
- TrendingStructure/RangingStructure
"""

# Import schemas first (no dependencies)
from backend.chart.engines.core.schemas import (
    # Base
    Candle, MarketSnapshot,
    # Swings
    SwingPoint, SwingDegree, SwingKind,
    # Structure
    StructureBreak, CharacterChange, StructureEvent,
    # Legs
    Leg, LegType, ImpulseLeg, CorrectiveLeg,
    # States
    StructuralState, TrendingStructure, RangingStructure,
    TransitionalStructure, ExpandingStructure, ContractingStructure,
    # Liquidity
    LiquidityPool, LiquiditySweep, FairValueGap,
    # Range
    PriceRange, ProtectedLevel,
)

# Import detectors (depends on schemas)
from backend.chart.engines.core.detectors import (
    detect_swings, score_swings, classify_swings,
    detect_structure_events, detect_legs, track_levels,
    detect_liquidity, detect_fvgs, detect_ranges,
)

# Import pipeline (depends on detectors and schemas)
from backend.chart.engines.core.pipeline import (
    Pipeline, run_pipeline, run_legacy_pipeline, AnalysisResult,
    StructureSkeleton, build_skeleton,
    StructuralSection, SectionType,
)

# Import universal_interpreter separately (complex dependencies)
# Use lazy loading to avoid circular imports
def get_interpreter():
    """Get the UniversalInterpreter class (lazy load)."""
    from backend.chart.engines.core.universal_interpreter import UniversalInterpreter
    return UniversalInterpreter

__all__ = [
    # Models
    "Candle", "MarketSnapshot",
    "SwingPoint", "SwingDegree", "SwingKind",
    "StructureBreak", "CharacterChange", "StructureEvent",
    "Leg", "LegType", "ImpulseLeg", "CorrectiveLeg",
    "StructuralState", "TrendingStructure", "RangingStructure",
    "TransitionalStructure", "ExpandingStructure", "ContractingStructure",
    "LiquidityPool", "LiquiditySweep", "FairValueGap",
    "PriceRange", "ProtectedLevel",
    # Detectors
    "detect_swings", "score_swings", "classify_swings",
    "detect_structure_events", "detect_legs", "track_levels",
    "detect_liquidity", "detect_fvgs", "detect_ranges",
    # Pipeline (new 8-layer)
    "Pipeline", "run_pipeline", "run_legacy_pipeline", "AnalysisResult",
    "StructureSkeleton", "build_skeleton",
    "StructuralSection", "SectionType",
    # Interpreter (lazy)
    "get_interpreter",
]

