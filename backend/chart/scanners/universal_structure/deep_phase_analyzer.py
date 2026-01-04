"""
Deep Phase Analyzer - Hierarchical Multi-Timeframe Phase Analysis
=================================================================

This module provides comprehensive phase analysis by drilling down through
timeframes to build a complete picture of market structure within each phase.

Key Features:
- For each phase, identify the internal structure (trending vs ranging)
- Capture all events (BOS/CHoCH) that occurred within the phase
- Classify swings as internal vs external
- Recursively analyze LTF data within the phase's time range
- Build a hierarchical structure showing phases within phases

Output Structure:
    DeepPhaseAnalysis:
        - current_phase: PhaseDetail
            - phase_type: uptrend/downtrend/ranging
            - time_range: (start, end)
            - structure_type: trending_up/trending_down/consolidating
            - swings_in_phase: [SwingDetail...]
            - events_in_phase: [EventDetail...]
            - internal_swings: [SwingDetail...]
            - external_swings: [SwingDetail...]
            - ltf_analysis: DeepPhaseAnalysis (recursive for lower timeframe)
        - phase_history: [PhaseDetail...] (previous phases)

Author: TradingBuddy
Version: 1.0
"""

from dataclasses import dataclass, field, asdict
from typing import Dict, List, Optional, Any, Tuple
from enum import Enum
from datetime import datetime
import logging

# Import confidence scoring module
from .confidence_scorer import (
    calculate_swing_confidence,
    calculate_event_confidence,
    ConfidenceConfig
)

logger = logging.getLogger(__name__)


# ============================================================================
# ENUMS
# ============================================================================

class StructureType(Enum):
    """Internal structure classification within a phase"""
    TRENDING_UP = "trending_up"         # HH + HL pattern
    TRENDING_DOWN = "trending_down"     # LH + LL pattern
    CONSOLIDATING = "consolidating"     # Mixed, range-bound
    EXPANDING = "expanding"             # Widening range (volatility increase)
    CONTRACTING = "contracting"         # Narrowing range (compression)
    UNKNOWN = "unknown"


class SwingClassification(Enum):
    """Swing point classification"""
    INTERNAL = "internal"    # Swings within the current structure
    EXTERNAL = "external"    # Swings that break/define structure


class EventSignificance(Enum):
    """How significant an event is within the phase"""
    PHASE_DEFINING = "phase_defining"   # Event that defines/creates the phase
    CONTINUATION = "continuation"       # Event that continues the trend
    REVERSAL_WARNING = "reversal_warning"  # Event suggesting potential reversal
    MINOR = "minor"                     # Less significant event


class WarningSeverity(Enum):
    """Severity level of market warnings"""
    CRITICAL = "critical"       # Immediate attention required - high probability setup/risk
    HIGH = "high"               # Important warning - should be considered in decision
    MEDIUM = "medium"           # Notable warning - factor into analysis
    LOW = "low"                 # Minor observation - awareness only
    INFO = "info"               # Informational note


class WarningType(Enum):
    """Types of market warnings"""
    # KEY LEVEL WARNINGS
    APPROACHING_MAJOR_RESISTANCE = "approaching_major_resistance"
    APPROACHING_MAJOR_SUPPORT = "approaching_major_support"
    AT_KEY_LEVEL = "at_key_level"
    BROKE_KEY_LEVEL = "broke_key_level"
    TESTING_HTF_LEVEL = "testing_htf_level"
    
    # STRUCTURE WARNINGS
    TREND_EXHAUSTION = "trend_exhaustion"
    STRUCTURE_WEAKENING = "structure_weakening"
    DIVERGENCE_DETECTED = "divergence_detected"
    MOMENTUM_LOSS = "momentum_loss"
    OVEREXTENDED = "overextended"
    
    # EVENT WARNINGS
    CHOCH_DETECTED = "choch_detected"
    MULTIPLE_BOS_FAILURES = "multiple_bos_failures"
    COUNTER_TREND_PRESSURE = "counter_trend_pressure"
    LIQUIDITY_SWEEP = "liquidity_sweep"
    
    # PATTERN WARNINGS
    RANGE_BREAKOUT_IMMINENT = "range_breakout_imminent"
    VOLATILITY_CONTRACTION = "volatility_contraction"
    VOLATILITY_EXPANSION = "volatility_expansion"
    CONSOLIDATION_BREAKDOWN = "consolidation_breakdown"
    
    # ALIGNMENT WARNINGS
    HTF_LTF_MISALIGNMENT = "htf_ltf_misalignment"
    MULTI_TF_CONFLUENCE = "multi_tf_confluence"
    CONFLICTING_SIGNALS = "conflicting_signals"


# ============================================================================
# DATA MODELS
# ============================================================================

@dataclass
class SwingDetail:
    """Detailed swing point information"""
    id: str
    swing_type: str  # "high" or "low"
    structure: str   # "HH", "HL", "LH", "LL", "EH", "EL"
    price: float
    timestamp: int
    index: int
    classification: SwingClassification = SwingClassification.INTERNAL
    is_protected: bool = False
    htf_aligned: bool = False  # Whether this swing aligns with HTF structure
    notes: str = ""

    # Recency and relevance tracking
    age_candles: int = 0              # How many candles ago this swing occurred
    recency_score: float = 1.0        # 0-1, higher = more recent (decays over time)
    price_distance_pct: float = 0.0   # Distance from current price as percentage
    price_distance_direction: str = "" # "above" or "below" current price
    priority_score: float = 0.0       # Combined score for prioritization
    is_current: bool = False          # True if this is one of the most recent/relevant

    # Confidence scoring based on technical strength
    confidence: float = 0.5           # 0-1, quality/reliability of this swing point

    def to_dict(self) -> Dict[str, Any]:
        return {
            **asdict(self),
            "classification": self.classification.value
        }


@dataclass
class EventDetail:
    """Detailed event information"""
    id: str
    event_type: str  # "BOS" or "CHoCH"
    direction: str   # "bullish" or "bearish"
    timestamp: int
    price: float
    trigger_price: Optional[float] = None
    broken_price: Optional[float] = None
    trigger_swing_id: Optional[str] = None
    broken_swing_id: Optional[str] = None
    significance: EventSignificance = EventSignificance.CONTINUATION
    notes: str = ""

    # Recency and relevance tracking
    age_candles: int = 0              # How many candles ago this event occurred
    recency_score: float = 1.0        # 0-1, higher = more recent (decays over time)
    events_ago: int = 0               # How many events ago (e.g., "5 events ago")
    price_distance_pct: float = 0.0   # Distance from current price as percentage
    price_distance_direction: str = "" # "above" or "below" current price
    priority_score: float = 0.0       # Combined score for prioritization (recency + significance + proximity)
    is_current: bool = False          # True if this is the most recent or highly relevant
    is_stale: bool = False            # True if this event is old and less relevant

    # Confidence scoring based on market influence
    confidence: float = 0.5           # 0-1, how strongly this event influenced market direction

    def to_dict(self) -> Dict[str, Any]:
        return {
            **asdict(self),
            "significance": self.significance.value
        }


@dataclass
class MarketWarning:
    """
    Represents a classified market warning with actionable implications.
    Warnings highlight key levels, events, and their potential meanings.
    """
    id: str
    warning_type: WarningType
    severity: WarningSeverity
    title: str                      # Short title for the warning
    description: str                # Detailed description
    implication: str                # What this could potentially mean for trading
    action_suggested: str           # Suggested trader action

    # Context
    price_level: Optional[float] = None      # Related price level if applicable
    timestamp: Optional[int] = None          # When this warning was generated/detected
    timeframe: str = ""                      # Which timeframe this warning relates to

    # Related data
    related_event_ids: List[str] = field(default_factory=list)
    related_swing_ids: List[str] = field(default_factory=list)
    related_levels: List[float] = field(default_factory=list)

    # Confidence and validity
    confidence: float = 0.5         # 0-1 confidence in this warning
    valid_until: Optional[int] = None  # Timestamp when this warning expires
    is_active: bool = True          # Whether this warning is still relevant

    # Recency and priority tracking
    age_candles: int = 0              # How many candles since this warning was generated
    recency_score: float = 1.0        # 0-1, decays over time
    price_distance_pct: float = 0.0   # Distance from current price as percentage
    price_distance_direction: str = "" # "above", "below", or "at" current price
    priority_score: float = 0.0       # Combined score: recency + severity + proximity
    is_current: bool = True           # True if this warning is still highly relevant
    is_stale: bool = False            # True if this warning is old/less relevant
    source_events_ago: int = 0        # If from an event, how many events ago

    def to_dict(self) -> Dict[str, Any]:
        return {
            **asdict(self),
            "warning_type": self.warning_type.value,
            "severity": self.severity.value
        }


@dataclass
class WarningsAnalysis:
    """Collection of warnings with summary statistics"""
    warnings: List[MarketWarning] = field(default_factory=list)
    critical_count: int = 0
    high_count: int = 0
    medium_count: int = 0
    low_count: int = 0
    
    # Grouped by type
    level_warnings: List[MarketWarning] = field(default_factory=list)
    structure_warnings: List[MarketWarning] = field(default_factory=list)
    event_warnings: List[MarketWarning] = field(default_factory=list)
    pattern_warnings: List[MarketWarning] = field(default_factory=list)
    alignment_warnings: List[MarketWarning] = field(default_factory=list)
    
    # Overall assessment
    overall_risk_level: str = "normal"  # "low", "normal", "elevated", "high", "critical"
    risk_summary: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "warnings": [w.to_dict() for w in self.warnings],
            "critical_count": self.critical_count,
            "high_count": self.high_count,
            "medium_count": self.medium_count,
            "low_count": self.low_count,
            "level_warnings": [w.to_dict() for w in self.level_warnings],
            "structure_warnings": [w.to_dict() for w in self.structure_warnings],
            "event_warnings": [w.to_dict() for w in self.event_warnings],
            "pattern_warnings": [w.to_dict() for w in self.pattern_warnings],
            "alignment_warnings": [w.to_dict() for w in self.alignment_warnings],
            "overall_risk_level": self.overall_risk_level,
            "risk_summary": self.risk_summary
        }


@dataclass
class PhaseMetrics:
    """Statistical metrics for a phase"""
    duration_seconds: int = 0
    duration_candles: int = 0
    
    # Price metrics
    highest_price: float = 0.0
    lowest_price: float = 0.0
    open_price: float = 0.0
    close_price: float = 0.0
    price_range: float = 0.0
    price_change_pct: float = 0.0
    
    # Swing metrics
    total_swings: int = 0
    hh_count: int = 0
    hl_count: int = 0
    lh_count: int = 0
    ll_count: int = 0
    internal_swing_count: int = 0
    external_swing_count: int = 0
    
    # Event metrics
    total_events: int = 0
    bos_count: int = 0
    choch_count: int = 0
    bullish_event_count: int = 0
    bearish_event_count: int = 0
    
    # Structure quality
    trend_strength: float = 0.0  # 0-1, how clean is the trend
    structure_integrity: float = 0.0  # 0-1, how well-defined is the structure
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class PhaseDetail:
    """
    Comprehensive phase information with all internal details.
    This is the core data structure for deep phase analysis.
    """
    # Identity
    id: str
    timeframe: str
    phase_type: str  # "mark-up", "mark-down", "range", "neutral"
    
    # Time range
    start_timestamp: int
    end_timestamp: Optional[int] = None
    is_active: bool = True
    
    # Confidence and detection
    confidence: float = 0.0
    detection_method: str = "events"  # "events", "swings", "hybrid"
    
    # Internal structure classification
    structure_type: StructureType = StructureType.UNKNOWN
    structure_description: str = ""
    
    # Swings within this phase
    swings_in_phase: List[SwingDetail] = field(default_factory=list)
    internal_swings: List[SwingDetail] = field(default_factory=list)
    external_swings: List[SwingDetail] = field(default_factory=list)
    
    # Events within this phase
    events_in_phase: List[EventDetail] = field(default_factory=list)
    phase_defining_events: List[EventDetail] = field(default_factory=list)
    continuation_events: List[EventDetail] = field(default_factory=list)
    reversal_warning_events: List[EventDetail] = field(default_factory=list)
    
    # Key levels within phase
    resistance_levels: List[float] = field(default_factory=list)
    support_levels: List[float] = field(default_factory=list)
    
    # Metrics
    metrics: PhaseMetrics = field(default_factory=PhaseMetrics)
    
    # LTF drill-down (recursive structure)
    ltf_timeframe: Optional[str] = None
    ltf_phases: List["PhaseDetail"] = field(default_factory=list)
    
    # WARNINGS - Key levels, events and their implications
    warnings: List[MarketWarning] = field(default_factory=list)
    
    # Summary
    summary: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "timeframe": self.timeframe,
            "phase_type": self.phase_type,
            "start_timestamp": self.start_timestamp,
            "end_timestamp": self.end_timestamp,
            "is_active": self.is_active,
            "confidence": self.confidence,
            "detection_method": self.detection_method,
            "structure_type": self.structure_type.value,
            "structure_description": self.structure_description,
            "swings_in_phase": [s.to_dict() for s in self.swings_in_phase],
            "internal_swings": [s.to_dict() for s in self.internal_swings],
            "external_swings": [s.to_dict() for s in self.external_swings],
            "events_in_phase": [e.to_dict() for e in self.events_in_phase],
            "phase_defining_events": [e.to_dict() for e in self.phase_defining_events],
            "continuation_events": [e.to_dict() for e in self.continuation_events],
            "reversal_warning_events": [e.to_dict() for e in self.reversal_warning_events],
            "resistance_levels": self.resistance_levels,
            "support_levels": self.support_levels,
            "metrics": self.metrics.to_dict(),
            "ltf_timeframe": self.ltf_timeframe,
            "ltf_phases": [p.to_dict() for p in self.ltf_phases],
            "warnings": [w.to_dict() for w in self.warnings],
            "summary": self.summary
        }


@dataclass
class DeepPhaseAnalysis:
    """
    Complete hierarchical phase analysis result.
    Contains the current active phase with full drill-down and phase history.
    """
    symbol: str
    analyzed_at: int  # Timestamp of analysis
    base_timeframe: str
    current_price: float
    
    # Current active phase with full detail
    current_phase: Optional[PhaseDetail] = None
    
    # Recent phase history (previous phases)
    phase_history: List[PhaseDetail] = field(default_factory=list)
    
    # Multi-timeframe context (HTF phases for context)
    htf_context: Dict[str, PhaseDetail] = field(default_factory=dict)
    
    # Overall market assessment
    market_bias: str = "neutral"  # "strongly_bullish", "bullish", "neutral", "bearish", "strongly_bearish"
    bias_confidence: float = 0.0
    alignment_score: float = 0.0  # How well LTF aligns with HTF
    
    # WARNINGS ANALYSIS - Aggregated warnings from all phases
    warnings_analysis: Optional[WarningsAnalysis] = None
    
    # Narrative summary
    summary: str = ""
    detailed_narrative: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "symbol": self.symbol,
            "analyzed_at": self.analyzed_at,
            "base_timeframe": self.base_timeframe,
            "current_price": self.current_price,
            "current_phase": self.current_phase.to_dict() if self.current_phase else None,
            "phase_history": [p.to_dict() for p in self.phase_history],
            "htf_context": {tf: p.to_dict() for tf, p in self.htf_context.items()},
            "market_bias": self.market_bias,
            "bias_confidence": self.bias_confidence,
            "alignment_score": self.alignment_score,
            "warnings_analysis": self.warnings_analysis.to_dict() if self.warnings_analysis else None,
            "summary": self.summary,
            "detailed_narrative": self.detailed_narrative
        }


# ============================================================================
# LTF MAPPING - For drilling down into phases
# ============================================================================

# Maps each timeframe to the next lower timeframe for drill-down analysis
LTF_DRILL_DOWN_MAP: Dict[str, str] = {
    "3M": "1M",
    "1M": "1w",
    "1w": "1d",
    "1d": "4h",
    "4h": "1h",
    "1h": "15m",
    "30m": "5m",
    "15m": "5m",
    "5m": "1m",
}

# Timeframe to seconds mapping
TIMEFRAME_SECONDS: Dict[str, int] = {
    "1m": 60,
    "5m": 300,
    "15m": 900,
    "30m": 1800,
    "1h": 3600,
    "4h": 14400,
    "1d": 86400,
    "1w": 604800,
    "1M": 2592000,
    "3M": 7776000,
}


def get_ltf_for_drilldown(timeframe: str) -> Optional[str]:
    """Get the lower timeframe for drilling down into a phase"""
    return LTF_DRILL_DOWN_MAP.get(timeframe)


def get_timeframe_seconds(timeframe: str) -> int:
    """Get the duration of one candle in seconds"""
    return TIMEFRAME_SECONDS.get(timeframe, 3600)


# ============================================================================
# RECENCY AND PRIORITY CALCULATION HELPERS
# ============================================================================

def calculate_recency_score(
    timestamp: int,
    current_timestamp: int,
    timeframe: str,
    decay_factor: float = 0.1
) -> Tuple[float, int]:
    """
    Calculate recency score based on how old an item is.

    Args:
        timestamp: When the item occurred (ms)
        current_timestamp: Current time (ms)
        timeframe: Timeframe for candle-based calculation
        decay_factor: How fast the score decays (higher = faster decay)

    Returns:
        Tuple of (recency_score 0-1, age_in_candles)
    """
    if not timestamp or not current_timestamp:
        return 1.0, 0

    # Ensure timestamps are integers (may come as strings from JSON)
    try:
        timestamp = int(timestamp)
        current_timestamp = int(current_timestamp)
    except (ValueError, TypeError):
        return 1.0, 0

    candle_duration_ms = get_timeframe_seconds(timeframe) * 1000
    age_ms = current_timestamp - timestamp
    age_candles = max(0, int(age_ms / candle_duration_ms))

    # Exponential decay: score = e^(-decay_factor * age_candles)
    import math
    recency_score = math.exp(-decay_factor * age_candles)
    recency_score = max(0.0, min(1.0, recency_score))  # Clamp to 0-1

    return recency_score, age_candles


def calculate_price_distance(
    item_price: float,
    current_price: float
) -> Tuple[float, str]:
    """
    Calculate distance from current price as percentage.

    Args:
        item_price: Price of the item (swing, event, level)
        current_price: Current market price

    Returns:
        Tuple of (distance_pct, direction "above"/"below"/"at")
    """
    if not item_price or not current_price:
        return 0.0, "at"
    
    # Ensure prices are floats (may come as strings from JSON)
    try:
        item_price = float(item_price)
        current_price = float(current_price)
    except (ValueError, TypeError):
        return 0.0, "at"
    
    if current_price == 0:
        return 0.0, "at"

    distance_pct = ((item_price - current_price) / current_price) * 100

    if abs(distance_pct) < 0.1:
        direction = "at"
    elif distance_pct > 0:
        direction = "above"
    else:
        direction = "below"

    return abs(distance_pct), direction


def calculate_priority_score(
    recency_score: float,
    significance_weight: float,
    price_proximity_score: float,
    severity_weight: float = 1.0
) -> float:
    """
    Calculate combined priority score for ranking items.

    Higher score = more important/relevant.

    Args:
        recency_score: 0-1, how recent (1 = most recent)
        significance_weight: 0-1, how significant (PHASE_DEFINING=1.0, CONTINUATION=0.6, etc)
        price_proximity_score: 0-1, how close to current price (1 = at price)
        severity_weight: 0-1, severity factor for warnings

    Returns:
        Combined priority score 0-1
    """
    # Weights for each factor
    RECENCY_WEIGHT = 0.4
    SIGNIFICANCE_WEIGHT = 0.3
    PROXIMITY_WEIGHT = 0.2
    SEVERITY_WEIGHT = 0.1

    priority = (
        RECENCY_WEIGHT * recency_score +
        SIGNIFICANCE_WEIGHT * significance_weight +
        PROXIMITY_WEIGHT * price_proximity_score +
        SEVERITY_WEIGHT * severity_weight
    )

    return max(0.0, min(1.0, priority))


def get_significance_weight(significance: EventSignificance) -> float:
    """Convert event significance to numeric weight"""
    weights = {
        EventSignificance.PHASE_DEFINING: 1.0,
        EventSignificance.REVERSAL_WARNING: 0.85,
        EventSignificance.CONTINUATION: 0.6,
        EventSignificance.MINOR: 0.3
    }
    return weights.get(significance, 0.5)


def get_severity_weight(severity: WarningSeverity) -> float:
    """Convert warning severity to numeric weight"""
    weights = {
        WarningSeverity.CRITICAL: 1.0,
        WarningSeverity.HIGH: 0.8,
        WarningSeverity.MEDIUM: 0.5,
        WarningSeverity.LOW: 0.3,
        WarningSeverity.INFO: 0.1
    }
    return weights.get(severity, 0.5)


def calculate_proximity_score(distance_pct: float, max_distance_pct: float = 10.0) -> float:
    """
    Convert price distance to proximity score.

    Args:
        distance_pct: Absolute distance as percentage
        max_distance_pct: Distance at which proximity = 0

    Returns:
        Proximity score 0-1 (1 = at price, 0 = far away)
    """
    if distance_pct >= max_distance_pct:
        return 0.0
    return 1.0 - (distance_pct / max_distance_pct)


# ============================================================================
# DEEP PHASE ANALYZER
# ============================================================================

class DeepPhaseAnalyzer:
    """
    Performs hierarchical phase analysis with LTF drill-down.
    
    For each phase detected:
    1. Identify all swings within the phase time range
    2. Classify swings as internal/external
    3. Identify all events within the phase
    4. Classify event significance
    5. Determine internal structure type (trending/consolidating)
    6. Recursively analyze LTF data within the phase time range
    7. Build comprehensive summary
    """
    
    def __init__(
        self,
        max_drill_depth: int = 2,  # How many timeframes to drill down
        min_phase_duration_candles: int = 10,  # Minimum candles for a phase to analyze
        verbose: bool = False,
        confidence_config: Optional[ConfidenceConfig] = None
    ):
        self.max_drill_depth = max_drill_depth
        self.min_phase_duration_candles = min_phase_duration_candles
        self.verbose = verbose
        self.logger = logger
        self.confidence_config = confidence_config or ConfidenceConfig(verbose=verbose)
    
    def analyze(
        self,
        symbol: str,
        base_timeframe: str,
        current_price: float,
        phases_by_tf: Dict[str, List[Any]],  # Phase objects from PhaseAnalyzer
        swings_by_tf: Dict[str, List[Dict[str, Any]]],
        events: List[Any],  # StructureEvent objects
        chart_data_by_tf: Dict[str, Dict[str, List]],
        key_levels_by_tf: Dict[str, List[Dict[str, Any]]] = None
    ) -> DeepPhaseAnalysis:
        """
        Perform deep phase analysis.
        
        Args:
            symbol: Trading symbol
            base_timeframe: The primary timeframe being analyzed
            current_price: Current market price
            phases_by_tf: Phases detected by PhaseAnalyzer, keyed by timeframe
            swings_by_tf: Swing points keyed by timeframe
            events: All structure events (BOS/CHoCH)
            chart_data_by_tf: OHLCV data keyed by timeframe
            key_levels_by_tf: Key levels keyed by timeframe (optional)
            
        Returns:
            DeepPhaseAnalysis with full hierarchical structure
        """
        analyzed_at = int(datetime.now().timestamp() * 1000)
        
        # Get phases for base timeframe
        base_phases = phases_by_tf.get(base_timeframe, [])
        
        if not base_phases:
            return DeepPhaseAnalysis(
                symbol=symbol,
                analyzed_at=analyzed_at,
                base_timeframe=base_timeframe,
                current_price=current_price,
                summary="No phases detected for analysis"
            )
        
        # Analyze current (most recent/active) phase in detail
        current_phase_raw = base_phases[-1] if base_phases else None
        current_phase_detail = None

        if current_phase_raw:
            current_phase_detail = self._analyze_phase_detail(
                phase=current_phase_raw,
                timeframe=base_timeframe,
                swings_by_tf=swings_by_tf,
                events=events,
                chart_data_by_tf=chart_data_by_tf,
                key_levels_by_tf=key_levels_by_tf,
                depth=0,
                current_price=current_price,
                current_timestamp=analyzed_at
            )

        # Analyze phase history (previous phases, less detail)
        phase_history = []
        for phase in base_phases[:-1][-5:]:  # Last 5 previous phases
            phase_detail = self._analyze_phase_detail(
                phase=phase,
                timeframe=base_timeframe,
                swings_by_tf=swings_by_tf,
                events=events,
                chart_data_by_tf=chart_data_by_tf,
                key_levels_by_tf=key_levels_by_tf,
                depth=self.max_drill_depth,  # No further drill-down for history
                current_price=current_price,
                current_timestamp=analyzed_at
            )
            phase_history.append(phase_detail)
        
        # Build HTF context
        htf_context = self._build_htf_context(
            base_timeframe=base_timeframe,
            phases_by_tf=phases_by_tf,
            swings_by_tf=swings_by_tf,
            events=events,
            chart_data_by_tf=chart_data_by_tf,
            current_price=current_price,
            current_timestamp=analyzed_at
        )
        
        # Calculate overall market bias
        market_bias, bias_confidence = self._calculate_market_bias(
            current_phase=current_phase_detail,
            htf_context=htf_context
        )
        
        # Calculate alignment score
        alignment_score = self._calculate_alignment_score(
            current_phase=current_phase_detail,
            htf_context=htf_context
        )
        
        # Generate summary
        summary = self._generate_summary(
            current_phase=current_phase_detail,
            market_bias=market_bias,
            alignment_score=alignment_score
        )
        
        detailed_narrative = self._generate_detailed_narrative(
            current_phase=current_phase_detail,
            phase_history=phase_history,
            htf_context=htf_context
        )
        
        # Get current timestamp from chart data
        current_timestamp = analyzed_at
        
        # Generate comprehensive warnings analysis
        warnings_analysis = self._generate_warnings_analysis(
            current_phase=current_phase_detail,
            phase_history=phase_history,
            htf_context=htf_context,
            current_price=current_price,
            current_timestamp=current_timestamp,
            market_bias=market_bias,
            alignment_score=alignment_score,
            timeframe=base_timeframe
        )
        
        return DeepPhaseAnalysis(
            symbol=symbol,
            analyzed_at=analyzed_at,
            base_timeframe=base_timeframe,
            current_price=current_price,
            current_phase=current_phase_detail,
            phase_history=phase_history,
            htf_context=htf_context,
            market_bias=market_bias,
            bias_confidence=bias_confidence,
            alignment_score=alignment_score,
            warnings_analysis=warnings_analysis,
            summary=summary,
            detailed_narrative=detailed_narrative
        )
    
    def _analyze_phase_detail(
        self,
        phase: Any,  # PhaseSegment object
        timeframe: str,
        swings_by_tf: Dict[str, List[Dict[str, Any]]],
        events: List[Any],
        chart_data_by_tf: Dict[str, Dict[str, List]],
        key_levels_by_tf: Dict[str, List[Dict[str, Any]]],
        depth: int = 0,
        current_price: float = 0.0,
        current_timestamp: int = 0
    ) -> PhaseDetail:
        """
        Analyze a single phase in comprehensive detail.
        
        Args:
            phase: Phase object from PhaseAnalyzer
            timeframe: Timeframe of this phase
            swings_by_tf: All swings by timeframe
            events: All events
            chart_data_by_tf: OHLCV data by timeframe
            key_levels_by_tf: Key levels by timeframe
            depth: Current drill-down depth
            
        Returns:
            PhaseDetail with full analysis
        """
        # Extract basic phase info
        phase_type = getattr(phase.phase, "value", str(phase.phase)) if hasattr(phase, "phase") else "unknown"
        start_ts = phase.start_timestamp if hasattr(phase, "start_timestamp") else 0
        end_ts = phase.end_timestamp if hasattr(phase, "end_timestamp") else None
        confidence = phase.confidence if hasattr(phase, "confidence") else 0.0
        is_active = end_ts is None
        
        # Normalize timestamps to milliseconds
        if start_ts > 0 and start_ts < 1e12:
            start_ts = int(start_ts * 1000)
        if end_ts is not None and end_ts > 0 and end_ts < 1e12:
            end_ts = int(end_ts * 1000)
        
        phase_id = f"{timeframe}_{phase_type}_{start_ts}"
        
        # Use LOWER timeframe swings for more granular data within the phase
        # e.g., for a 1d phase, look at 4h swings; for 4h phase, look at 1h swings
        swing_timeframe = LTF_DRILL_DOWN_MAP.get(timeframe, timeframe)
        
        # Debug: Log what we're looking for
        print(f"[DeepPhase] Analyzing {timeframe} {phase_type} phase:")
        print(f"  Phase time range: {start_ts} - {end_ts}")
        print(f"  Using {swing_timeframe} swings (LTF) for analysis within {timeframe} phase")
        print(f"  Available swings in {swing_timeframe}: {len(swings_by_tf.get(swing_timeframe, []))}")
        if swings_by_tf.get(swing_timeframe):
            sample_swing = swings_by_tf.get(swing_timeframe, [])[0]
            print(f"  Sample swing timestamp: {sample_swing.get('timestamp', 'N/A')}")
        
        # Get swings within phase time range (from LTF)
        swings_in_range = self._get_swings_in_range(
            swings_by_tf.get(swing_timeframe, []),
            start_ts,
            end_ts
        )
        
        # Classify swings
        internal_swings, external_swings = self._classify_swings(swings_in_range)

        # Get chart data for confidence scoring
        chart_data = chart_data_by_tf.get(timeframe, {})

        # Convert to SwingDetail objects with recency/priority/confidence tracking
        total_swings = len(swings_in_range)
        swings_detail = [
            self._swing_to_detail(
                s, None, current_price, current_timestamp, timeframe, total_swings, i, chart_data
            ) for i, s in enumerate(swings_in_range)
        ]
        internal_detail = [
            self._swing_to_detail(
                s, SwingClassification.INTERNAL, current_price, current_timestamp, timeframe, len(internal_swings), i, chart_data
            ) for i, s in enumerate(internal_swings)
        ]
        external_detail = [
            self._swing_to_detail(
                s, SwingClassification.EXTERNAL, current_price, current_timestamp, timeframe, len(external_swings), i, chart_data
            ) for i, s in enumerate(external_swings)
        ]

        # Get events within phase time range
        events_in_range = self._get_events_in_range(events, timeframe, start_ts, end_ts)

        # Classify event significance with recency/priority tracking
        events_detail = []
        phase_defining = []
        continuation = []
        reversal_warning = []
        total_events = len(events_in_range)

        for i, event in enumerate(events_in_range):
            # Try to find the trigger swing for confidence calculation
            trigger_swing = None
            trigger_swing_id = getattr(event, "trigger_swing_id", None)
            if trigger_swing_id:
                for s in swings_in_range:
                    if s.get("id") == trigger_swing_id:
                        trigger_swing = s
                        break

            event_detail = self._event_to_detail(
                event, phase_type, current_price, current_timestamp, timeframe, total_events, i, chart_data, trigger_swing
            )
            events_detail.append(event_detail)
            
            if event_detail.significance == EventSignificance.PHASE_DEFINING:
                phase_defining.append(event_detail)
            elif event_detail.significance == EventSignificance.CONTINUATION:
                continuation.append(event_detail)
            elif event_detail.significance == EventSignificance.REVERSAL_WARNING:
                reversal_warning.append(event_detail)
        
        # Determine internal structure type
        structure_type, structure_desc = self._determine_structure_type(
            swings_in_range, events_in_range, phase_type
        )
        
        # Extract key levels within phase
        support_levels, resistance_levels = self._extract_phase_levels(
            swings_in_range,
            key_levels_by_tf.get(timeframe, []) if key_levels_by_tf else []
        )
        
        # Calculate metrics
        metrics = self._calculate_phase_metrics(
            swings_in_range,
            events_in_range,
            chart_data_by_tf.get(timeframe, {}),
            start_ts,
            end_ts
        )
        
        # LTF drill-down (if not at max depth)
        ltf_timeframe = None
        ltf_phases = []
        
        if depth < self.max_drill_depth:
            ltf_timeframe = get_ltf_for_drilldown(timeframe)
            if ltf_timeframe and ltf_timeframe in chart_data_by_tf:
                ltf_phases = self._drill_down_to_ltf(
                    phase_start=start_ts,
                    phase_end=end_ts,
                    ltf_timeframe=ltf_timeframe,
                    swings_by_tf=swings_by_tf,
                    events=events,
                    chart_data_by_tf=chart_data_by_tf,
                    key_levels_by_tf=key_levels_by_tf,
                    depth=depth + 1,
                    current_price=current_price,
                    current_timestamp=current_timestamp
                )
        
        # Generate phase summary
        summary = self._generate_phase_summary(
            phase_type, structure_type, metrics, len(ltf_phases)
        )
        
        return PhaseDetail(
            id=phase_id,
            timeframe=timeframe,
            phase_type=phase_type,
            start_timestamp=start_ts,
            end_timestamp=end_ts,
            is_active=is_active,
            confidence=confidence,
            detection_method=getattr(phase, "detection_method", "events"),
            structure_type=structure_type,
            structure_description=structure_desc,
            swings_in_phase=swings_detail,
            internal_swings=internal_detail,
            external_swings=external_detail,
            events_in_phase=events_detail,
            phase_defining_events=phase_defining,
            continuation_events=continuation,
            reversal_warning_events=reversal_warning,
            resistance_levels=resistance_levels,
            support_levels=support_levels,
            metrics=metrics,
            ltf_timeframe=ltf_timeframe,
            ltf_phases=ltf_phases,
            summary=summary
        )
    
    def _get_swings_in_range(
        self,
        swings: List[Dict[str, Any]],
        start_ts: int,
        end_ts: Optional[int]
    ) -> List[Dict[str, Any]]:
        """Filter swings to those within the time range"""
        from datetime import datetime
        
        result = []
        checked = 0
        for s in swings:
            ts = s.get("timestamp", 0)
            original_ts = ts
            
            # Handle different timestamp formats
            if isinstance(ts, str):
                # ISO format date string like "2025-11-11T02:00:00"
                try:
                    # Parse ISO format
                    if 'T' in ts:
                        dt = datetime.fromisoformat(ts.replace('Z', '+00:00'))
                    else:
                        dt = datetime.strptime(ts, "%Y-%m-%d %H:%M:%S")
                    ts = int(dt.timestamp() * 1000)  # Convert to ms
                except (ValueError, TypeError):
                    try:
                        ts = float(ts)
                        if ts < 1e12:
                            ts = ts * 1000
                    except (ValueError, TypeError):
                        ts = 0
            elif isinstance(ts, (int, float)):
                # Normalize timestamp to milliseconds
                if ts > 0 and ts < 1e12:
                    ts = int(ts * 1000)  # Convert seconds to ms
                else:
                    ts = int(ts)
            else:
                ts = 0
            
            checked += 1
            if checked <= 3:  # Debug first few
                in_range = ts >= start_ts and (end_ts is None or ts <= end_ts)
                print(f"  Swing {checked}: original={original_ts}, normalized={ts}, start={start_ts}, in_range={in_range}")
            
            if ts >= start_ts:
                if end_ts is None or ts <= end_ts:
                    result.append(s)
        
        print(f"  Filtered {len(result)} swings from {len(swings)} total")
        return result
    
    def _get_events_in_range(
        self,
        events: List[Any],
        timeframe: str,
        start_ts: int,
        end_ts: Optional[int]
    ) -> List[Any]:
        """Filter events to those within the time range and timeframe"""
        from datetime import datetime
        
        result = []
        for e in events:
            event_tf = getattr(e, "tf", None) or getattr(e, "timeframe", None)
            if event_tf != timeframe:
                continue
            
            ts = getattr(e, "timestamp", 0)
            
            # Handle different timestamp formats
            if isinstance(ts, str):
                # ISO format date string
                try:
                    if 'T' in ts:
                        dt = datetime.fromisoformat(ts.replace('Z', '+00:00'))
                    else:
                        dt = datetime.strptime(ts, "%Y-%m-%d %H:%M:%S")
                    ts = int(dt.timestamp() * 1000)
                except (ValueError, TypeError):
                    try:
                        ts = float(ts)
                        if ts < 1e12:
                            ts = ts * 1000
                    except (ValueError, TypeError):
                        ts = 0
            elif isinstance(ts, (int, float)):
                if ts > 0 and ts < 1e12:
                    ts = int(ts * 1000)
                else:
                    ts = int(ts)
            else:
                ts = 0
            
            if ts >= start_ts:
                if end_ts is None or ts <= end_ts:
                    result.append(e)
        return result
    
    def _classify_swings(
        self,
        swings: List[Dict[str, Any]]
    ) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        """Classify swings as internal or external"""
        internal = []
        external = []
        
        for s in swings:
            swing_class = s.get("swing_class", "internal")
            if swing_class == "external":
                external.append(s)
            else:
                internal.append(s)
        
        return internal, external
    
    def _swing_to_detail(
        self,
        swing: Dict[str, Any],
        classification: SwingClassification = None,
        current_price: float = 0.0,
        current_timestamp: int = 0,
        timeframe: str = "1h",
        total_swings: int = 0,
        swing_index: int = 0,
        chart_data: Optional[Dict[str, Any]] = None
    ) -> SwingDetail:
        """Convert swing dict to SwingDetail with recency, priority, and confidence tracking"""
        swing_class = swing.get("swing_class", "internal")
        if classification is None:
            classification = SwingClassification.EXTERNAL if swing_class == "external" else SwingClassification.INTERNAL

        timestamp = swing.get("timestamp", 0)
        price = swing.get("price", 0.0)

        # Calculate recency score
        recency_score, age_candles = calculate_recency_score(
            timestamp, current_timestamp, timeframe
        )

        # Calculate price distance
        price_distance_pct, price_direction = calculate_price_distance(price, current_price)

        # Calculate proximity score
        proximity_score = calculate_proximity_score(price_distance_pct)

        # Calculate priority score
        significance_weight = 0.8 if classification == SwingClassification.EXTERNAL else 0.5
        priority_score = calculate_priority_score(
            recency_score, significance_weight, proximity_score, 0.5
        )

        # Determine if this is a "current" swing (most recent or highly relevant)
        is_current = (total_swings - swing_index <= 2) or priority_score >= 0.7

        # Calculate confidence score based on technical strength
        confidence = 0.5  # Default neutral confidence
        if chart_data:
            try:
                confidence = calculate_swing_confidence(swing, chart_data, self.confidence_config)
            except Exception as e:
                if self.verbose:
                    self.logger.warning(f"Failed to calculate swing confidence: {e}")

        return SwingDetail(
            id=swing.get("id", f"swing_{timestamp}"),
            swing_type=swing.get("type", "unknown"),
            structure=swing.get("structure", ""),
            price=price,
            timestamp=timestamp,
            index=swing.get("index", 0),
            classification=classification,
            is_protected=swing.get("is_protected", False),
            htf_aligned=swing.get("htf_level") is not None,
            age_candles=age_candles,
            recency_score=recency_score,
            price_distance_pct=price_distance_pct,
            price_distance_direction=price_direction,
            priority_score=priority_score,
            is_current=is_current,
            confidence=confidence
        )
    
    def _event_to_detail(
        self,
        event: Any,
        phase_type: str,
        current_price: float = 0.0,
        current_timestamp: int = 0,
        timeframe: str = "1h",
        total_events: int = 0,
        event_index: int = 0,
        chart_data: Optional[Dict[str, Any]] = None,
        trigger_swing: Optional[Dict[str, Any]] = None
    ) -> EventDetail:
        """Convert event to EventDetail with significance classification, recency, and confidence tracking"""
        event_type = getattr(event, "type", "BOS")
        direction = getattr(event, "direction", "neutral")
        timestamp = getattr(event, "timestamp", 0)
        price = getattr(event, "new_price", 0.0)

        # Determine significance
        significance = self._classify_event_significance(
            event_type, direction, phase_type
        )

        # Calculate recency score
        recency_score, age_candles = calculate_recency_score(
            timestamp, current_timestamp, timeframe
        )

        # Calculate "events ago" (how many events since this one)
        events_ago = total_events - event_index - 1

        # Calculate price distance
        price_distance_pct, price_direction = calculate_price_distance(price, current_price)

        # Calculate proximity score
        proximity_score = calculate_proximity_score(price_distance_pct)

        # Calculate priority score with significance weight
        sig_weight = get_significance_weight(significance)
        priority_score = calculate_priority_score(
            recency_score, sig_weight, proximity_score, 0.5
        )

        # Determine if this is a "current" event (most recent or highly relevant)
        is_current = events_ago <= 2 or priority_score >= 0.7

        # Determine if this event is "stale" (old and low priority)
        is_stale = events_ago >= 5 and priority_score < 0.4

        # Calculate confidence score based on market influence
        confidence = 0.5  # Default neutral confidence
        if chart_data:
            try:
                # Convert event to dict for confidence scorer
                event_dict = {
                    "timestamp": timestamp,
                    "direction": direction,
                    "event_type": event_type,
                    "trigger_price": getattr(event, "trigger_price", price),
                    "price": price
                }
                confidence = calculate_event_confidence(
                    event_dict, trigger_swing, chart_data, self.confidence_config
                )
            except Exception as e:
                if self.verbose:
                    self.logger.warning(f"Failed to calculate event confidence: {e}")

        return EventDetail(
            id=getattr(event, "id", f"event_{timestamp}"),
            event_type=event_type,
            direction=direction,
            timestamp=timestamp,
            price=price,
            trigger_price=getattr(event, "trigger_price", None),
            broken_price=getattr(event, "broken_price", None),
            trigger_swing_id=getattr(event, "trigger_swing_id", None),
            broken_swing_id=getattr(event, "broken_swing_id", None),
            significance=significance,
            age_candles=age_candles,
            recency_score=recency_score,
            events_ago=events_ago,
            price_distance_pct=price_distance_pct,
            price_distance_direction=price_direction,
            priority_score=priority_score,
            is_current=is_current,
            is_stale=is_stale,
            confidence=confidence
        )
    
    def _classify_event_significance(
        self,
        event_type: str,
        direction: str,
        phase_type: str
    ) -> EventSignificance:
        """
        Classify how significant an event is within the current phase.
        
        CHoCH in a trend = reversal warning
        BOS continuing the trend = continuation
        BOS against the trend = reversal warning
        """
        if event_type == "CHoCH" or event_type == "CHOCH":
            # CHoCH always significant - potential reversal
            if (phase_type == "mark-up" or phase_type == "uptrend") and direction == "bearish":
                return EventSignificance.REVERSAL_WARNING
            elif (phase_type == "mark-down" or phase_type == "downtrend") and direction == "bullish":
                return EventSignificance.REVERSAL_WARNING
            elif phase_type == "range" or phase_type == "ranging":
                return EventSignificance.PHASE_DEFINING
            return EventSignificance.PHASE_DEFINING
        
        elif event_type == "BOS":
            # BOS - continuation or counter-trend
            if phase_type == "mark-up" or phase_type == "uptrend":
                if direction == "bullish":
                    return EventSignificance.CONTINUATION
                else:
                    return EventSignificance.REVERSAL_WARNING
            elif phase_type == "mark-down" or phase_type == "downtrend":
                if direction == "bearish":
                    return EventSignificance.CONTINUATION
                else:
                    return EventSignificance.REVERSAL_WARNING
            else:
                return EventSignificance.MINOR
        
        return EventSignificance.MINOR
    
    def _determine_structure_type(
        self,
        swings: List[Dict[str, Any]],
        events: List[Any],
        phase_type: str
    ) -> Tuple[StructureType, str]:
        """
        Determine the internal structure type within the phase.
        
        Analyzes swing patterns to determine:
        - Trending up: Consistent HH/HL
        - Trending down: Consistent LH/LL
        - Consolidating: Mixed patterns
        - Expanding: Widening swings
        - Contracting: Narrowing swings
        """
        if len(swings) < 3:
            return StructureType.UNKNOWN, "Insufficient swing data"
        
        # Count structure patterns
        structures = [s.get("structure", "") for s in swings]
        hh_count = structures.count("HH")
        hl_count = structures.count("HL")
        lh_count = structures.count("LH")
        ll_count = structures.count("LL")
        
        total = len(structures)
        
        # Calculate ratios
        bullish_ratio = (hh_count + hl_count) / total if total > 0 else 0
        bearish_ratio = (lh_count + ll_count) / total if total > 0 else 0
        
        # Check for expanding/contracting (volatility analysis)
        prices = [s.get("price", 0) for s in swings]
        if len(prices) >= 4:
            first_half_range = max(prices[:len(prices)//2]) - min(prices[:len(prices)//2])
            second_half_range = max(prices[len(prices)//2:]) - min(prices[len(prices)//2:])
            
            if second_half_range > first_half_range * 1.3:
                return StructureType.EXPANDING, f"Range expanding ({second_half_range/first_half_range:.1f}x)"
            elif second_half_range < first_half_range * 0.7:
                return StructureType.CONTRACTING, f"Range contracting ({second_half_range/first_half_range:.1f}x)"
        
        # Determine trending vs consolidating
        if bullish_ratio >= 0.6:
            return StructureType.TRENDING_UP, f"Strong upward structure ({bullish_ratio:.0%} bullish swings)"
        elif bearish_ratio >= 0.6:
            return StructureType.TRENDING_DOWN, f"Strong downward structure ({bearish_ratio:.0%} bearish swings)"
        else:
            return StructureType.CONSOLIDATING, f"Mixed structure ({bullish_ratio:.0%} bull, {bearish_ratio:.0%} bear)"
    
    def _extract_phase_levels(
        self,
        swings: List[Dict[str, Any]],
        key_levels: List[Dict[str, Any]]
    ) -> Tuple[List[float], List[float]]:
        """Extract support and resistance levels within the phase"""
        support_levels = []
        resistance_levels = []
        
        # From swings
        for s in swings:
            price = s.get("price", 0)
            structure = s.get("structure", "")
            
            if structure in ["HH", "LH", "EH"]:
                if price not in resistance_levels:
                    resistance_levels.append(price)
            elif structure in ["HL", "LL", "EL"]:
                if price not in support_levels:
                    support_levels.append(price)
        
        # From key levels
        for level in key_levels:
            price = level.get("price", 0)
            level_type = level.get("levelType", "")
            
            if "resistance" in level_type.lower() or "high" in level_type.lower():
                if price not in resistance_levels:
                    resistance_levels.append(price)
            elif "support" in level_type.lower() or "low" in level_type.lower():
                if price not in support_levels:
                    support_levels.append(price)
        
        # Sort levels
        support_levels.sort(reverse=True)  # Highest support first
        resistance_levels.sort()  # Lowest resistance first
        
        return support_levels[:5], resistance_levels[:5]  # Top 5 each
    
    def _calculate_phase_metrics(
        self,
        swings: List[Dict[str, Any]],
        events: List[Any],
        chart_data: Dict[str, List],
        start_ts: int,
        end_ts: Optional[int]
    ) -> PhaseMetrics:
        """Calculate comprehensive metrics for a phase"""
        metrics = PhaseMetrics()
        
        # Duration
        if end_ts:
            duration_ms = end_ts - start_ts
            metrics.duration_seconds = duration_ms // 1000
        
        # Swing counts
        metrics.total_swings = len(swings)
        for s in swings:
            structure = s.get("structure", "")
            swing_class = s.get("swing_class", "internal")
            
            if structure == "HH":
                metrics.hh_count += 1
            elif structure == "HL":
                metrics.hl_count += 1
            elif structure == "LH":
                metrics.lh_count += 1
            elif structure == "LL":
                metrics.ll_count += 1
            
            if swing_class == "internal":
                metrics.internal_swing_count += 1
            else:
                metrics.external_swing_count += 1
        
        # Event counts
        metrics.total_events = len(events)
        for e in events:
            event_type = getattr(e, "type", "")
            direction = getattr(e, "direction", "")
            
            if event_type == "BOS":
                metrics.bos_count += 1
            elif event_type == "CHoCH" or event_type == "CHOCH":
                metrics.choch_count += 1
            
            if direction == "bullish":
                metrics.bullish_event_count += 1
            elif direction == "bearish":
                metrics.bearish_event_count += 1
        
        # Price metrics from swings
        if swings:
            prices = [s.get("price", 0) for s in swings]
            metrics.highest_price = max(prices)
            metrics.lowest_price = min(prices)
            metrics.price_range = metrics.highest_price - metrics.lowest_price
            
            if prices:
                metrics.open_price = prices[0]
                metrics.close_price = prices[-1]
                if metrics.open_price > 0:
                    metrics.price_change_pct = (metrics.close_price - metrics.open_price) / metrics.open_price * 100
        
        # Trend strength (how clean is the structure)
        if metrics.total_swings > 0:
            bullish_swings = metrics.hh_count + metrics.hl_count
            bearish_swings = metrics.lh_count + metrics.ll_count
            
            if bullish_swings > bearish_swings:
                metrics.trend_strength = bullish_swings / metrics.total_swings
            else:
                metrics.trend_strength = bearish_swings / metrics.total_swings
        
        # Structure integrity (BOS continuation vs CHoCH reversals)
        if metrics.total_events > 0:
            metrics.structure_integrity = metrics.bos_count / metrics.total_events
        
        return metrics
    
    def _drill_down_to_ltf(
        self,
        phase_start: int,
        phase_end: Optional[int],
        ltf_timeframe: str,
        swings_by_tf: Dict[str, List[Dict[str, Any]]],
        events: List[Any],
        chart_data_by_tf: Dict[str, Dict[str, List]],
        key_levels_by_tf: Dict[str, List[Dict[str, Any]]],
        depth: int,
        current_price: float = 0.0,
        current_timestamp: int = 0
    ) -> List[PhaseDetail]:
        """
        Drill down into lower timeframe within the phase's time range.
        Re-analyze the LTF data only for the specific time window of this phase.
        """
        from .phase_analyzer import PhaseAnalyzer, PhaseAnalyzerConfig

        # Get LTF swings within phase time range
        ltf_swings = self._get_swings_in_range(
            swings_by_tf.get(ltf_timeframe, []),
            phase_start,
            phase_end
        )

        if len(ltf_swings) < 5:
            return []  # Not enough data for LTF analysis

        # Get LTF events within phase time range
        ltf_events = self._get_events_in_range(
            events, ltf_timeframe, phase_start, phase_end
        )

        # Run phase analyzer on the LTF data subset
        phase_analyzer = PhaseAnalyzer(PhaseAnalyzerConfig(
            lookback_window=len(ltf_events) if ltf_events else 10,
            swing_lookback_window=len(ltf_swings),
            min_candles_for_phase=5,
            min_events_for_phase=1,
            min_swings_for_phase=3,
            verbose=self.verbose
        ))

        # Analyze phases from the LTF swings and events
        ltf_phases_raw = phase_analyzer.analyze(
            ltf_events,
            swings_by_tf={ltf_timeframe: ltf_swings},
            chart_data_by_tf={ltf_timeframe: chart_data_by_tf.get(ltf_timeframe, {})}
        )

        # Convert to PhaseDetail objects (no further drill-down)
        ltf_phase_details = []
        for phase in ltf_phases_raw.get(ltf_timeframe, []):
            phase_detail = self._analyze_phase_detail(
                phase=phase,
                timeframe=ltf_timeframe,
                swings_by_tf=swings_by_tf,
                events=events,
                chart_data_by_tf=chart_data_by_tf,
                key_levels_by_tf=key_levels_by_tf,
                depth=depth,  # Continue drilling if not at max
                current_price=current_price,
                current_timestamp=current_timestamp
            )
            ltf_phase_details.append(phase_detail)

        return ltf_phase_details
    
    def _build_htf_context(
        self,
        base_timeframe: str,
        phases_by_tf: Dict[str, List[Any]],
        swings_by_tf: Dict[str, List[Dict[str, Any]]],
        events: List[Any],
        chart_data_by_tf: Dict[str, Dict[str, List]],
        current_price: float = 0.0,
        current_timestamp: int = 0
    ) -> Dict[str, PhaseDetail]:
        """Build higher timeframe context for the analysis"""
        from .swing_resolver import HTF_PHASE_DISPLAY_MAP

        htf_context = {}
        htf = HTF_PHASE_DISPLAY_MAP.get(base_timeframe)

        while htf and htf in phases_by_tf:
            htf_phases = phases_by_tf.get(htf, [])
            if htf_phases:
                # Get the current/most recent HTF phase
                current_htf_phase = htf_phases[-1]
                htf_detail = self._analyze_phase_detail(
                    phase=current_htf_phase,
                    timeframe=htf,
                    swings_by_tf=swings_by_tf,
                    events=events,
                    chart_data_by_tf=chart_data_by_tf,
                    key_levels_by_tf={},
                    depth=self.max_drill_depth,  # No drill-down for HTF context
                    current_price=current_price,
                    current_timestamp=current_timestamp
                )
                htf_context[htf] = htf_detail

            # Move to next higher timeframe
            htf = HTF_PHASE_DISPLAY_MAP.get(htf)

        return htf_context
    
    def _calculate_market_bias(
        self,
        current_phase: Optional[PhaseDetail],
        htf_context: Dict[str, PhaseDetail]
    ) -> Tuple[str, float]:
        """Calculate overall market bias from all timeframe phases"""
        if not current_phase:
            return "neutral", 0.0
        
        bullish_score = 0.0
        bearish_score = 0.0
        weights = {"current": 1.0}
        
        # Current phase contribution
        if current_phase.phase_type == "mark-up" or current_phase.phase_type == "uptrend":
            bullish_score += current_phase.confidence * weights["current"]
        elif current_phase.phase_type == "mark-down" or current_phase.phase_type == "downtrend":
            bearish_score += current_phase.confidence * weights["current"]
        
        # HTF contributions (decreasing weight)
        weight = 0.8
        for tf, htf_phase in htf_context.items():
            if htf_phase.phase_type == "mark-up" or htf_phase.phase_type == "uptrend":
                bullish_score += htf_phase.confidence * weight
            elif htf_phase.phase_type == "mark-down" or htf_phase.phase_type == "downtrend":
                bearish_score += htf_phase.confidence * weight
            weight *= 0.8
        
        total_score = bullish_score + bearish_score
        if total_score == 0:
            return "neutral", 0.0
        
        net_bias = (bullish_score - bearish_score) / max(bullish_score, bearish_score, 1)
        confidence = abs(net_bias)
        
        if net_bias > 0.6:
            return "strongly_bullish", confidence
        elif net_bias > 0.2:
            return "bullish", confidence
        elif net_bias < -0.6:
            return "strongly_bearish", confidence
        elif net_bias < -0.2:
            return "bearish", confidence
        else:
            return "neutral", confidence
    
    def _calculate_alignment_score(
        self,
        current_phase: Optional[PhaseDetail],
        htf_context: Dict[str, PhaseDetail]
    ) -> float:
        """Calculate how well the current phase aligns with HTF phases"""
        if not current_phase or not htf_context:
            return 0.0
        
        aligned_count = 0
        total_count = 0
        
        for tf, htf_phase in htf_context.items():
            total_count += 1
            
            # Check if phases are aligned (same direction)
            if current_phase.phase_type == htf_phase.phase_type:
                aligned_count += 1
            elif current_phase.phase_type == "ranging" or htf_phase.phase_type == "ranging":
                aligned_count += 0.5  # Partial alignment with ranging
        
        return aligned_count / total_count if total_count > 0 else 0.0
    
    def _generate_summary(
        self,
        current_phase: Optional[PhaseDetail],
        market_bias: str,
        alignment_score: float
    ) -> str:
        """Generate a concise summary"""
        if not current_phase:
            return "No phase data available"
        
        phase_desc = current_phase.phase_type.replace("_", " ").title()
        structure_desc = current_phase.structure_type.value.replace("_", " ").title()
        
        alignment_desc = "well-aligned" if alignment_score > 0.7 else \
                        "partially aligned" if alignment_score > 0.3 else \
                        "not aligned"
        
        return (
            f"{phase_desc} phase ({current_phase.confidence:.0%} confidence) "
            f"with {structure_desc} internal structure. "
            f"Market bias: {market_bias.replace('_', ' ')}. "
            f"HTF alignment: {alignment_desc} ({alignment_score:.0%})."
        )
    
    def _generate_phase_summary(
        self,
        phase_type: str,
        structure_type: StructureType,
        metrics: PhaseMetrics,
        ltf_phase_count: int
    ) -> str:
        """Generate summary for a single phase"""
        parts = [f"{phase_type.title()} phase"]
        
        if structure_type != StructureType.UNKNOWN:
            parts.append(f"with {structure_type.value.replace('_', ' ')} structure")
        
        if metrics.total_swings > 0:
            parts.append(f"({metrics.total_swings} swings, {metrics.total_events} events)")
        
        if metrics.price_change_pct != 0:
            direction = "↑" if metrics.price_change_pct > 0 else "↓"
            parts.append(f"{direction}{abs(metrics.price_change_pct):.1f}%")
        
        if ltf_phase_count > 0:
            parts.append(f"[{ltf_phase_count} LTF phases]")
        
        return " ".join(parts)
    
    def _generate_detailed_narrative(
        self,
        current_phase: Optional[PhaseDetail],
        phase_history: List[PhaseDetail],
        htf_context: Dict[str, PhaseDetail]
    ) -> str:
        """Generate a detailed narrative of the market structure"""
        if not current_phase:
            return "Insufficient data for detailed analysis."
        
        lines = []
        
        # Current phase description
        lines.append(f"## Current Phase: {current_phase.phase_type.upper()}")
        lines.append(f"Timeframe: {current_phase.timeframe}")
        lines.append(f"Confidence: {current_phase.confidence:.0%}")
        lines.append(f"Structure: {current_phase.structure_description}")
        lines.append("")
        
        # Swings
        lines.append(f"### Swings ({len(current_phase.swings_in_phase)} total)")
        lines.append(f"- Internal: {len(current_phase.internal_swings)}")
        lines.append(f"- External: {len(current_phase.external_swings)}")
        
        if current_phase.swings_in_phase:
            recent = current_phase.swings_in_phase[-3:]
            lines.append("Recent: " + " → ".join([
                f"{s.structure}@{s.price:.2f}" for s in recent
            ]))
        lines.append("")
        
        # Events
        lines.append(f"### Events ({len(current_phase.events_in_phase)} total)")
        lines.append(f"- Phase-defining: {len(current_phase.phase_defining_events)}")
        lines.append(f"- Continuation: {len(current_phase.continuation_events)}")
        lines.append(f"- Reversal warnings: {len(current_phase.reversal_warning_events)}")
        lines.append("")
        
        # LTF drill-down
        if current_phase.ltf_phases:
            lines.append(f"### LTF Analysis ({current_phase.ltf_timeframe})")
            for ltf in current_phase.ltf_phases[-3:]:
                lines.append(f"- {ltf.phase_type}: {ltf.summary}")
        lines.append("")
        
        # HTF context
        if htf_context:
            lines.append("### Higher Timeframe Context")
            for tf, htf_phase in htf_context.items():
                lines.append(f"- {tf}: {htf_phase.phase_type} ({htf_phase.confidence:.0%})")
        
        return "\n".join(lines)

    # ========================================================================
    # WARNINGS GENERATION - Key levels, events, and their implications
    # ========================================================================
    
    def _generate_warnings_analysis(
        self,
        current_phase: Optional[PhaseDetail],
        phase_history: List[PhaseDetail],
        htf_context: Dict[str, PhaseDetail],
        current_price: float,
        current_timestamp: int,
        market_bias: str,
        alignment_score: float,
        timeframe: str = "1h"
    ) -> WarningsAnalysis:
        """
        Generate comprehensive warnings analysis with recency and priority tracking.
        
        Analyzes:
        1. Key level proximity (support/resistance approaching)
        2. Event significance (CHoCH, failed BOS attempts)
        3. Structure warnings (exhaustion, weakening trends)
        4. Pattern warnings (volatility changes, breakout setups)
        5. Alignment warnings (HTF/LTF conflicts)
        
        Each warning includes recency_score, priority_score, and is_current flag.
        """
        all_warnings = []
        warning_id_counter = 0
        
        def next_warning_id():
            nonlocal warning_id_counter
            warning_id_counter += 1
            return f"warn_{warning_id_counter}"
        
        if current_phase:
            # 1. KEY LEVEL WARNINGS
            level_warnings = self._check_key_level_warnings(
                current_phase, current_price, next_warning_id
            )
            all_warnings.extend(level_warnings)
            
            # 2. EVENT WARNINGS
            event_warnings = self._check_event_warnings(
                current_phase, next_warning_id
            )
            all_warnings.extend(event_warnings)
            
            # 3. STRUCTURE WARNINGS
            structure_warnings = self._check_structure_warnings(
                current_phase, market_bias, next_warning_id
            )
            all_warnings.extend(structure_warnings)
            
            # 4. PATTERN WARNINGS
            pattern_warnings = self._check_pattern_warnings(
                current_phase, next_warning_id
            )
            all_warnings.extend(pattern_warnings)
        
        # 5. ALIGNMENT WARNINGS (need HTF context)
        alignment_warnings = self._check_alignment_warnings(
            current_phase, htf_context, alignment_score, next_warning_id
        )
        all_warnings.extend(alignment_warnings)
        
        # Calculate recency and priority for each warning
        for warning in all_warnings:
            # Calculate recency score based on warning timestamp
            if warning.timestamp:
                recency_result = calculate_recency_score(
                    warning.timestamp, 
                    current_timestamp, 
                    timeframe
                )
                warning.recency_score = recency_result[0]  # First element is score
                warning.is_current = warning.recency_score >= 0.7
            else:
                # Warnings without timestamp (like level proximity) are always current
                warning.recency_score = 1.0
                warning.is_current = True
            
            # Calculate price distance for level-based warnings
            if warning.price_level and current_price > 0:
                warning.price_distance = abs(warning.price_level - current_price)
                warning.price_distance_pct = (warning.price_distance / current_price) * 100
            
            # Calculate proximity score from price distance
            proximity_score = calculate_proximity_score(warning.price_distance_pct or 0.0)
            
            # Get severity weight
            severity_weight = get_severity_weight(warning.severity)
            
            # Calculate priority score combining severity, recency, and price proximity
            warning.priority_score = calculate_priority_score(
                recency_score=warning.recency_score,
                significance_weight=severity_weight,  # Use severity as significance
                price_proximity_score=proximity_score,
                severity_weight=severity_weight
            )
        
        # Sort warnings by priority (highest first), then severity
        severity_order = {
            WarningSeverity.CRITICAL: 0,
            WarningSeverity.HIGH: 1,
            WarningSeverity.MEDIUM: 2,
            WarningSeverity.LOW: 3,
            WarningSeverity.INFO: 4
        }
        all_warnings.sort(key=lambda w: (-w.priority_score, severity_order[w.severity]))
        
        # Count by severity
        critical_count = sum(1 for w in all_warnings if w.severity == WarningSeverity.CRITICAL)
        high_count = sum(1 for w in all_warnings if w.severity == WarningSeverity.HIGH)
        medium_count = sum(1 for w in all_warnings if w.severity == WarningSeverity.MEDIUM)
        low_count = sum(1 for w in all_warnings if w.severity == WarningSeverity.LOW)
        
        # Group by type
        level_warns = [w for w in all_warnings if w.warning_type in [
            WarningType.APPROACHING_MAJOR_RESISTANCE, WarningType.APPROACHING_MAJOR_SUPPORT,
            WarningType.AT_KEY_LEVEL, WarningType.BROKE_KEY_LEVEL, WarningType.TESTING_HTF_LEVEL
        ]]
        structure_warns = [w for w in all_warnings if w.warning_type in [
            WarningType.TREND_EXHAUSTION, WarningType.STRUCTURE_WEAKENING,
            WarningType.DIVERGENCE_DETECTED, WarningType.MOMENTUM_LOSS, WarningType.OVEREXTENDED
        ]]
        event_warns = [w for w in all_warnings if w.warning_type in [
            WarningType.CHOCH_DETECTED, WarningType.MULTIPLE_BOS_FAILURES,
            WarningType.COUNTER_TREND_PRESSURE, WarningType.LIQUIDITY_SWEEP
        ]]
        pattern_warns = [w for w in all_warnings if w.warning_type in [
            WarningType.RANGE_BREAKOUT_IMMINENT, WarningType.VOLATILITY_CONTRACTION,
            WarningType.VOLATILITY_EXPANSION, WarningType.CONSOLIDATION_BREAKDOWN
        ]]
        alignment_warns = [w for w in all_warnings if w.warning_type in [
            WarningType.HTF_LTF_MISALIGNMENT, WarningType.MULTI_TF_CONFLUENCE,
            WarningType.CONFLICTING_SIGNALS
        ]]
        
        # Determine overall risk level
        if critical_count > 0:
            overall_risk = "critical"
        elif high_count >= 2:
            overall_risk = "high"
        elif high_count >= 1 or medium_count >= 3:
            overall_risk = "elevated"
        elif medium_count >= 1:
            overall_risk = "normal"
        else:
            overall_risk = "low"
        
        # Generate risk summary
        risk_summary = self._generate_risk_summary(
            all_warnings, overall_risk, critical_count, high_count
        )
        
        # Add warnings to current phase
        if current_phase:
            current_phase.warnings = all_warnings
        
        return WarningsAnalysis(
            warnings=all_warnings,
            critical_count=critical_count,
            high_count=high_count,
            medium_count=medium_count,
            low_count=low_count,
            level_warnings=level_warns,
            structure_warnings=structure_warns,
            event_warnings=event_warns,
            pattern_warnings=pattern_warns,
            alignment_warnings=alignment_warns,
            overall_risk_level=overall_risk,
            risk_summary=risk_summary
        )
    
    def _check_key_level_warnings(
        self,
        phase: PhaseDetail,
        current_price: float,
        next_id
    ) -> List[MarketWarning]:
        """Check for warnings related to key price levels"""
        warnings = []
        
        # Check distance to resistance levels
        for i, resistance in enumerate(phase.resistance_levels[:3]):  # Top 3 resistance levels
            distance_pct = ((resistance - current_price) / current_price) * 100
            
            if -0.5 <= distance_pct <= 0.5:
                # At key level
                warnings.append(MarketWarning(
                    id=next_id(),
                    warning_type=WarningType.AT_KEY_LEVEL,
                    severity=WarningSeverity.HIGH,
                    title=f"At Major Resistance ${resistance:.2f}",
                    description=f"Price is currently testing a major resistance level at ${resistance:.2f}. This is a critical decision point.",
                    implication="The market is at a key inflection point. Either a rejection (bearish) or breakout (bullish) is imminent. Volume and momentum will determine direction.",
                    action_suggested="Wait for confirmation. A rejection with bearish candle = short opportunity. A break with volume = long continuation. Don't enter before confirmation.",
                    price_level=resistance,
                    timeframe=phase.timeframe,
                    confidence=0.8,
                    related_levels=[resistance]
                ))
            elif 0 < distance_pct <= 1.5:
                # Approaching resistance
                warnings.append(MarketWarning(
                    id=next_id(),
                    warning_type=WarningType.APPROACHING_MAJOR_RESISTANCE,
                    severity=WarningSeverity.MEDIUM,
                    title=f"Approaching Resistance ${resistance:.2f}",
                    description=f"Price is {distance_pct:.1f}% away from major resistance at ${resistance:.2f}.",
                    implication="Expect potential selling pressure as price approaches. Previous longs may take profit here. New shorts may enter.",
                    action_suggested="Tighten stops on longs. Prepare for potential rejection or breakout. Watch for volume increase near the level.",
                    price_level=resistance,
                    timeframe=phase.timeframe,
                    confidence=0.7,
                    related_levels=[resistance]
                ))
        
        # Check distance to support levels
        for i, support in enumerate(phase.support_levels[:3]):  # Top 3 support levels
            distance_pct = ((current_price - support) / current_price) * 100
            
            if -0.5 <= distance_pct <= 0.5:
                # At key level
                warnings.append(MarketWarning(
                    id=next_id(),
                    warning_type=WarningType.AT_KEY_LEVEL,
                    severity=WarningSeverity.HIGH,
                    title=f"At Major Support ${support:.2f}",
                    description=f"Price is currently testing a major support level at ${support:.2f}. This is a critical decision point.",
                    implication="The market is at a key inflection point. Either a bounce (bullish) or breakdown (bearish) is imminent.",
                    action_suggested="Wait for confirmation. A bounce with bullish candle = long opportunity. A break with volume = short continuation.",
                    price_level=support,
                    timeframe=phase.timeframe,
                    confidence=0.8,
                    related_levels=[support]
                ))
            elif 0 < distance_pct <= 1.5:
                # Approaching support
                warnings.append(MarketWarning(
                    id=next_id(),
                    warning_type=WarningType.APPROACHING_MAJOR_SUPPORT,
                    severity=WarningSeverity.MEDIUM,
                    title=f"Approaching Support ${support:.2f}",
                    description=f"Price is {distance_pct:.1f}% away from major support at ${support:.2f}.",
                    implication="Expect potential buying pressure as price approaches. Previous shorts may cover. New longs may enter.",
                    action_suggested="Tighten stops on shorts. Prepare for potential bounce or breakdown. Watch for volume increase near the level.",
                    price_level=support,
                    timeframe=phase.timeframe,
                    confidence=0.7,
                    related_levels=[support]
                ))
        
        return warnings
    
    def _check_event_warnings(
        self,
        phase: PhaseDetail,
        next_id
    ) -> List[MarketWarning]:
        """Check for warnings related to market structure events"""
        warnings = []
        
        # CHoCH Detection - High priority warning
        choch_events = [e for e in phase.events_in_phase if e.event_type in ["CHoCH", "CHOCH"]]
        
        for choch in choch_events:
            if phase.phase_type == "uptrend" and choch.direction == "bearish":
                warnings.append(MarketWarning(
                    id=next_id(),
                    warning_type=WarningType.CHOCH_DETECTED,
                    severity=WarningSeverity.CRITICAL,
                    title="Bearish CHoCH in Uptrend!",
                    description=f"A bearish Change of Character has occurred at ${choch.price:.2f}. This is the first lower low in the current uptrend.",
                    implication="This is a significant reversal signal. The uptrend structure has been violated. Smart money may be distributing. A trend reversal to bearish could be starting.",
                    action_suggested="Close or reduce long positions immediately. Do NOT enter new longs. Wait for bearish confirmation before shorting - look for a lower high retest of the CHoCH level.",
                    price_level=choch.price,
                    timestamp=choch.timestamp,
                    timeframe=phase.timeframe,
                    confidence=0.85,
                    related_event_ids=[choch.id]
                ))
            elif phase.phase_type == "downtrend" and choch.direction == "bullish":
                warnings.append(MarketWarning(
                    id=next_id(),
                    warning_type=WarningType.CHOCH_DETECTED,
                    severity=WarningSeverity.CRITICAL,
                    title="Bullish CHoCH in Downtrend!",
                    description=f"A bullish Change of Character has occurred at ${choch.price:.2f}. This is the first higher high in the current downtrend.",
                    implication="This is a significant reversal signal. The downtrend structure has been violated. Smart money may be accumulating. A trend reversal to bullish could be starting.",
                    action_suggested="Close or reduce short positions immediately. Do NOT enter new shorts. Wait for bullish confirmation before going long - look for a higher low retest.",
                    price_level=choch.price,
                    timestamp=choch.timestamp,
                    timeframe=phase.timeframe,
                    confidence=0.85,
                    related_event_ids=[choch.id]
                ))
        
        # Counter-trend BOS (reversal warnings)
        reversal_events = phase.reversal_warning_events
        if len(reversal_events) >= 2:
            warnings.append(MarketWarning(
                id=next_id(),
                warning_type=WarningType.COUNTER_TREND_PRESSURE,
                severity=WarningSeverity.HIGH,
                title="Multiple Counter-Trend Signals",
                description=f"{len(reversal_events)} counter-trend events detected within this phase.",
                implication="The current trend is facing significant opposing pressure. While not yet reversed, the trend is weakening. Expect increased volatility and potential trend change.",
                action_suggested="Reduce position size in the trend direction. Tighten stops significantly. Consider taking partial profits. Do not add to positions until trend health improves.",
                timeframe=phase.timeframe,
                confidence=0.75,
                related_event_ids=[e.id for e in reversal_events]
            ))
        
        # Liquidity sweep potential (large wicks in swings)
        external_swings = phase.external_swings
        if len(external_swings) >= 2:
            # Check for potential liquidity sweep pattern
            last_swing = external_swings[-1] if external_swings else None
            if last_swing and last_swing.structure in ["HH", "LL"]:
                warnings.append(MarketWarning(
                    id=next_id(),
                    warning_type=WarningType.LIQUIDITY_SWEEP,
                    severity=WarningSeverity.MEDIUM,
                    title="Potential Liquidity Sweep Zone",
                    description=f"External swing {last_swing.structure} at ${last_swing.price:.2f} may have swept liquidity above/below recent highs/lows.",
                    implication="Liquidity sweeps often precede reversals. Smart money may have filled orders at these levels. Watch for rejection from this area.",
                    action_suggested="If price returns to this level, watch for rejection signals. Could be a high-probability entry for a reversal trade.",
                    price_level=last_swing.price,
                    timeframe=phase.timeframe,
                    confidence=0.6,
                    related_swing_ids=[last_swing.id]
                ))
        
        return warnings
    
    def _check_structure_warnings(
        self,
        phase: PhaseDetail,
        market_bias: str,
        next_id
    ) -> List[MarketWarning]:
        """Check for warnings related to market structure health"""
        warnings = []
        
        metrics = phase.metrics
        
        # Trend Exhaustion Detection
        if phase.phase_type in ["uptrend", "downtrend"]:
            # Check for exhaustion signs
            exhaustion_signals = 0
            exhaustion_details = []
            
            # Low trend strength
            if metrics.trend_strength < 0.4:
                exhaustion_signals += 1
                exhaustion_details.append(f"weak trend strength ({metrics.trend_strength:.0%})")
            
            # Low structure integrity
            if metrics.structure_integrity < 0.4:
                exhaustion_signals += 1
                exhaustion_details.append(f"poor structure integrity ({metrics.structure_integrity:.0%})")
            
            # Too many counter-trend events
            reversal_ratio = len(phase.reversal_warning_events) / max(len(phase.continuation_events), 1)
            if reversal_ratio > 0.5:
                exhaustion_signals += 1
                exhaustion_details.append("high counter-trend event ratio")
            
            # Decreasing swing amplitude (momentum loss)
            if len(phase.swings_in_phase) >= 4:
                recent_swings = phase.swings_in_phase[-4:]
                prices = [s.price for s in recent_swings]
                if phase.phase_type == "uptrend":
                    # Check if HH are getting smaller
                    highs = [p for s, p in zip(recent_swings, prices) if s.swing_type == "high"]
                    if len(highs) >= 2:
                        amplitude_decline = (highs[-1] - highs[-2]) < (highs[-2] - highs[-3] if len(highs) > 2 else 0)
                        if amplitude_decline:
                            exhaustion_signals += 1
                            exhaustion_details.append("declining swing amplitude")
            
            if exhaustion_signals >= 2:
                severity = WarningSeverity.HIGH if exhaustion_signals >= 3 else WarningSeverity.MEDIUM
                warnings.append(MarketWarning(
                    id=next_id(),
                    warning_type=WarningType.TREND_EXHAUSTION,
                    severity=severity,
                    title=f"{phase.phase_type.title()} Showing Exhaustion",
                    description=f"The current {phase.phase_type} is showing signs of exhaustion: {', '.join(exhaustion_details)}.",
                    implication="The trend may be running out of steam. While not yet reversed, momentum is clearly fading. Late entries carry higher risk.",
                    action_suggested="Avoid entering new positions in the trend direction. Consider taking profits on existing positions. Wait for trend confirmation or reversal.",
                    timeframe=phase.timeframe,
                    confidence=0.7
                ))
        
        # Structure Weakening
        if metrics.structure_integrity < 0.3:
            warnings.append(MarketWarning(
                id=next_id(),
                warning_type=WarningType.STRUCTURE_WEAKENING,
                severity=WarningSeverity.MEDIUM,
                title="Weak Market Structure",
                description=f"Structure integrity is only {metrics.structure_integrity:.0%}. Price action is choppy and unpredictable.",
                implication="Low structure integrity means higher false signal probability. Trend following strategies will underperform. Range or reversal strategies may work better.",
                action_suggested="Trade with smaller size. Use wider stops or avoid trading until structure improves. Focus on clear support/resistance levels only.",
                timeframe=phase.timeframe,
                confidence=0.65
            ))
        
        # Momentum Loss
        if metrics.trend_strength < 0.3 and phase.phase_type in ["uptrend", "downtrend"]:
            warnings.append(MarketWarning(
                id=next_id(),
                warning_type=WarningType.MOMENTUM_LOSS,
                severity=WarningSeverity.MEDIUM,
                title="Significant Momentum Loss",
                description=f"Trend strength has dropped to {metrics.trend_strength:.0%}. The {phase.phase_type} lacks momentum.",
                implication="Low momentum often precedes either consolidation or reversal. The easy moves in this trend are likely over.",
                action_suggested="Do not chase entries. Wait for momentum to return (new BOS) or reverse (CHoCH). Protect existing profits.",
                timeframe=phase.timeframe,
                confidence=0.65
            ))
        
        # Overextended
        if abs(metrics.price_change_pct) > 15:  # More than 15% move in phase
            direction = "bullish" if metrics.price_change_pct > 0 else "bearish"
            warnings.append(MarketWarning(
                id=next_id(),
                warning_type=WarningType.OVEREXTENDED,
                severity=WarningSeverity.MEDIUM,
                title=f"Overextended {direction.title()} Move",
                description=f"Price has moved {abs(metrics.price_change_pct):.1f}% in this phase. This is a significant extension.",
                implication="Overextended moves are prone to mean reversion. While trend can continue, a pullback or consolidation is increasingly likely.",
                action_suggested="Avoid chasing. If entering, use very tight stops. Consider waiting for a pullback to moving averages or support/resistance before entering.",
                timeframe=phase.timeframe,
                confidence=0.6
            ))
        
        return warnings
    
    def _check_pattern_warnings(
        self,
        phase: PhaseDetail,
        next_id
    ) -> List[MarketWarning]:
        """Check for pattern-based warnings"""
        warnings = []
        
        # Volatility Contraction (potential breakout setup)
        if phase.structure_type == StructureType.CONTRACTING:
            warnings.append(MarketWarning(
                id=next_id(),
                warning_type=WarningType.VOLATILITY_CONTRACTION,
                severity=WarningSeverity.MEDIUM,
                title="Volatility Contraction - Breakout Setup",
                description="Price range is contracting. Swing highs and lows are getting closer together.",
                implication="Volatility contraction typically precedes a significant directional move. Energy is building for a breakout. Direction is uncertain until the break occurs.",
                action_suggested="Prepare for a breakout trade. Set alerts above recent highs and below recent lows. Once breakout occurs, enter with trend and use tight initial stop.",
                timeframe=phase.timeframe,
                confidence=0.7
            ))
        
        # Volatility Expansion
        if phase.structure_type == StructureType.EXPANDING:
            warnings.append(MarketWarning(
                id=next_id(),
                warning_type=WarningType.VOLATILITY_EXPANSION,
                severity=WarningSeverity.MEDIUM,
                title="Volatility Expansion",
                description="Price swings are getting larger. Volatility is increasing.",
                implication="Expanding volatility can indicate either a strong trend move or market uncertainty. Larger stops are needed. Risk per trade increases.",
                action_suggested="Adjust position size down to account for larger stops. Be prepared for sudden reversals. Consider wider take-profit targets.",
                timeframe=phase.timeframe,
                confidence=0.65
            ))
        
        # Range Breakout Imminent
        if phase.phase_type == "ranging":
            # Check if we're near the edge of the range
            if phase.support_levels and phase.resistance_levels:
                range_width = max(phase.resistance_levels) - min(phase.support_levels)
                if range_width > 0:
                    # Already in a ranging phase, watch for breakout
                    warnings.append(MarketWarning(
                        id=next_id(),
                        warning_type=WarningType.RANGE_BREAKOUT_IMMINENT,
                        severity=WarningSeverity.LOW,
                        title="Range Bound - Watch for Breakout",
                        description=f"Market is consolidating in a range. Watch support ${min(phase.support_levels):.2f} and resistance ${max(phase.resistance_levels):.2f}.",
                        implication="Range trading is valid until a breakout occurs. When the break happens, expect a move roughly equal to the range width.",
                        action_suggested="Trade the range: buy support, sell resistance with stops outside range. On confirmed breakout, trade the breakout direction.",
                        timeframe=phase.timeframe,
                        confidence=0.6,
                        related_levels=phase.support_levels + phase.resistance_levels
                    ))
        
        return warnings
    
    def _check_alignment_warnings(
        self,
        current_phase: Optional[PhaseDetail],
        htf_context: Dict[str, PhaseDetail],
        alignment_score: float,
        next_id
    ) -> List[MarketWarning]:
        """Check for multi-timeframe alignment warnings"""
        warnings = []
        
        if not current_phase:
            return warnings
        
        # HTF/LTF Misalignment
        if alignment_score < 0.3 and htf_context:
            conflicting_tfs = []
            for tf, htf_phase in htf_context.items():
                if current_phase.phase_type == "uptrend" and htf_phase.phase_type == "downtrend":
                    conflicting_tfs.append(f"{tf} is in downtrend")
                elif current_phase.phase_type == "downtrend" and htf_phase.phase_type == "uptrend":
                    conflicting_tfs.append(f"{tf} is in uptrend")
            
            if conflicting_tfs:
                warnings.append(MarketWarning(
                    id=next_id(),
                    warning_type=WarningType.HTF_LTF_MISALIGNMENT,
                    severity=WarningSeverity.HIGH,
                    title="HTF/LTF Conflict Detected",
                    description=f"The current {current_phase.phase_type} conflicts with higher timeframes: {', '.join(conflicting_tfs)}.",
                    implication="Trading against the higher timeframe trend is counter-trend trading. While can be profitable, the probability of success is lower. The HTF trend often wins.",
                    action_suggested="Reduce position size significantly. Use tight stops. Only take very clean setups. Consider waiting for HTF alignment before trading.",
                    timeframe=current_phase.timeframe,
                    confidence=0.75
                ))
        
        # Strong Multi-TF Confluence
        if alignment_score >= 0.8 and htf_context:
            aligned_tfs = [tf for tf, p in htf_context.items() if p.phase_type == current_phase.phase_type]
            warnings.append(MarketWarning(
                id=next_id(),
                warning_type=WarningType.MULTI_TF_CONFLUENCE,
                severity=WarningSeverity.INFO,
                title="Strong Multi-Timeframe Alignment",
                description=f"Current {current_phase.phase_type} is aligned with HTF: {', '.join(aligned_tfs)}. Alignment score: {alignment_score:.0%}.",
                implication="Strong alignment increases the probability of trend continuation. This is an ideal condition for trend-following entries.",
                action_suggested=f"High-conviction setup for {'long' if current_phase.phase_type == 'uptrend' else 'short' if current_phase.phase_type == 'downtrend' else 'range'} entries. Can use larger position size. Look for pullbacks to enter.",
                timeframe=current_phase.timeframe,
                confidence=0.8
            ))
        
        # LTF phases conflicting with current phase
        if current_phase.ltf_phases:
            recent_ltf = current_phase.ltf_phases[-1] if current_phase.ltf_phases else None
            if recent_ltf:
                if (current_phase.phase_type == "uptrend" and recent_ltf.phase_type == "downtrend") or \
                   (current_phase.phase_type == "downtrend" and recent_ltf.phase_type == "uptrend"):
                    warnings.append(MarketWarning(
                        id=next_id(),
                        warning_type=WarningType.CONFLICTING_SIGNALS,
                        severity=WarningSeverity.MEDIUM,
                        title="LTF Counter-Move in Progress",
                        description=f"The lower timeframe ({current_phase.ltf_timeframe}) shows {recent_ltf.phase_type} while the main timeframe is in {current_phase.phase_type}.",
                        implication="This could be either a pullback (healthy retracement) or the start of a reversal. Wait for LTF to realign with the main trend for safer entries.",
                        action_suggested="Do not enter new positions until LTF realigns. This could be a pullback entry opportunity if price holds key levels and LTF reverses back to trend direction.",
                        timeframe=current_phase.timeframe,
                        confidence=0.65
                    ))
        
        return warnings
    
    def _generate_risk_summary(
        self,
        warnings: List[MarketWarning],
        overall_risk: str,
        critical_count: int,
        high_count: int
    ) -> str:
        """Generate a human-readable risk summary"""
        if not warnings:
            return "No significant warnings detected. Market conditions appear normal for the current phase."
        
        parts = []
        
        if overall_risk == "critical":
            parts.append(f"⚠️ CRITICAL RISK: {critical_count} critical warning(s) require immediate attention.")
        elif overall_risk == "high":
            parts.append(f"🔴 HIGH RISK: {high_count} high-priority warning(s) detected.")
        elif overall_risk == "elevated":
            parts.append(f"🟠 ELEVATED RISK: Multiple warnings suggest caution.")
        elif overall_risk == "normal":
            parts.append(f"🟡 NORMAL RISK: Some warnings to consider.")
        else:
            parts.append(f"🟢 LOW RISK: Minor observations only.")
        
        # Add key warnings summary
        critical_warns = [w for w in warnings if w.severity == WarningSeverity.CRITICAL]
        high_warns = [w for w in warnings if w.severity == WarningSeverity.HIGH]
        
        if critical_warns:
            parts.append("Critical: " + "; ".join([w.title for w in critical_warns[:3]]))
        if high_warns:
            parts.append("High: " + "; ".join([w.title for w in high_warns[:3]]))
        
        return " | ".join(parts)
