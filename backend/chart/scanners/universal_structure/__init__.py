"""
Universal Structure Pipeline
============================

Three-stage pipeline for swing detection, structure labeling, and event detection.

Modules:
- swing_scanner: Raw swing detection (id, type, price, timestamp)
- swing_resolver: Structure labeling (HH/HL/LH/LL) + Events (BOS/CHoCH) + Internal/External classification
- phase_analyzer: Market phase detection

Usage:
    from backend.chart.scanners.universal_structure import (
        detect_swing_structure,  # Stage 1: Raw swings
        label_swing_structures,  # Stage 2a: Structure labels
        detect_structure_events, # Stage 2b: BOS/CHoCH events
        classify_swings_internal_external,  # Stage 2c: Internal/external classification
        get_htf_for_timeframe,   # Helper: Get HTF reference for a timeframe
    )
"""

from .swing_scanner import detect_swing_structure
from .swing_resolver import (
    label_swing_structures,
    detect_structure_events,
    classify_swings_internal_external,
    get_htf_for_timeframe,
    HTF_REFERENCE_MAP,
    HTF_PHASE_DISPLAY_MAP,
    SwingClass,
)
from .deep_phase_analyzer import (
    DeepPhaseAnalyzer,
    DeepPhaseAnalysis,
    PhaseDetail,
    SwingDetail,
    EventDetail,
    PhaseMetrics,
    StructureType,
    SwingClassification,
    EventSignificance,
    LTF_DRILL_DOWN_MAP,
    get_ltf_for_drilldown,
    # Warnings system
    MarketWarning,
    WarningsAnalysis,
    WarningSeverity,
    WarningType,
)

__all__ = [
    "detect_swing_structure",
    "label_swing_structures",
    "detect_structure_events",
    "classify_swings_internal_external",
    "get_htf_for_timeframe",
    "HTF_REFERENCE_MAP",
    "HTF_PHASE_DISPLAY_MAP",
    "SwingClass",
    # Deep phase analyzer exports
    "DeepPhaseAnalyzer",
    "DeepPhaseAnalysis",
    "PhaseDetail",
    "SwingDetail",
    "EventDetail",
    "PhaseMetrics",
    "StructureType",
    "SwingClassification",
    "EventSignificance",
    "LTF_DRILL_DOWN_MAP",
    "get_ltf_for_drilldown",
    # Warnings system exports
    "MarketWarning",
    "WarningsAnalysis",
    "WarningSeverity",
    "WarningType",
]
