"""
Phase Analyzer - Enhanced with Wyckoff Range Detection
Determines market phases from structural events with swing context and Wyckoff analysis

Processing Chain:
    swing_scanner.py -> event_scanner.py -> phase_analyzer.py
    
    Scanner: Raw swing points (H, HH, HL, L, LL, LH)
    Event Scanner: Structural events (BOS/CHoCH)
    Phase Analyzer: Market phases (uptrend/downtrend/ranging) with Wyckoff events

Phase Classification Strategy:
    PRIMARY: Use BOS/CHoCH events (most reliable)
    ENHANCED: Wyckoff event detection for range phases
    FALLBACK: Analyze swing patterns when events are sparse
    
    This multi-layered approach ensures:
    - High confidence when events are present
    - Accurate range detection using Wyckoff methodology
    - Still functional during quiet periods
    - Smooth transitions between modes

Wyckoff Integration:
    - Detects accumulation phases (SC, AR, ST, Spring, SOS, LPS)
    - Detects distribution phases (BC, AR, ST, UTAD, SOW, LPSY)
    - Enhanced range start/end conditions based on institutional behavior

Author: TradingBuddy
Version: 3.0 (Enhanced with Wyckoff Range Detection)
"""

from typing import Dict, List, Optional, Any, Tuple
import logging
from dataclasses import dataclass, asdict, field
from enum import Enum
import json
from collections import defaultdict
from datetime import datetime

logger = logging.getLogger(__name__)


# =============================================================================
# ENUMS
# =============================================================================

class Phase(Enum):
    """Market phase types - includes NEUTRAL for insufficient data"""
    UPTREND = "mark-up"
    DOWNTREND = "mark-down"
    RANGING = "range"
    NEUTRAL = "neutral"  # Insufficient data to determine phase
    UNKNOWN = "unknown"


class WyckoffEventType(Enum):
    """Wyckoff event types for accumulation and distribution"""
    # Accumulation Events
    PS = "PS"           # Preliminary Support
    SC = "SC"           # Selling Climax
    AR = "AR"           # Automatic Rally/Reaction
    ST = "ST"           # Secondary Test
    SPRING = "Spring"   # Spring (shakeout below support)
    TEST = "Test"       # Test of Spring
    SOS = "SOS"         # Sign of Strength
    LPS = "LPS"         # Last Point of Support
    BU = "BU"           # Back-Up to resistance
    
    # Distribution Events
    PSY = "PSY"         # Preliminary Supply
    BC = "BC"           # Buying Climax
    UT = "UT"           # Upthrust
    UTAD = "UTAD"       # Upthrust After Distribution
    SOW = "SOW"         # Sign of Weakness
    LPSY = "LPSY"       # Last Point of Supply


class WyckoffPhase(Enum):
    """Wyckoff phases A through E"""
    PHASE_A = "A"   # Stopping the trend
    PHASE_B = "B"   # Building the cause
    PHASE_C = "C"   # Test (Spring/UTAD)
    PHASE_D = "D"   # Trend within range (SOS/SOW + LPS/LPSY)
    PHASE_E = "E"   # Leaving the range


class RangeContext(Enum):
    """Whether we're in accumulation or distribution"""
    ACCUMULATION = "accumulation"
    DISTRIBUTION = "distribution"
    UNKNOWN = "unknown"


# =============================================================================
# DATA CLASSES
# =============================================================================

@dataclass
class WyckoffEvent:
    """Represents a detected Wyckoff event"""
    event_type: WyckoffEventType
    phase: WyckoffPhase
    timestamp: int
    price: float
    volume_ratio: float = 1.0
    spread_ratio: float = 1.0
    confidence: float = 0.0
    notes: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "event": self.event_type.value,
            "phase": self.phase.value,
            "timestamp": self.timestamp,
            "price": self.price,
            "volume_ratio": self.volume_ratio,
            "spread_ratio": self.spread_ratio,
            "confidence": self.confidence,
            "notes": self.notes
        }


@dataclass
class PhaseSegment:
    """Represents a continuous market phase"""
    phase: Phase
    tf: str
    start_timestamp: int
    end_timestamp: Optional[int] = None
    confidence: float = 0.0
    
    # Supporting metrics
    bos_count: int = 0
    choch_count: int = 0
    bullish_events: int = 0
    bearish_events: int = 0
    
    # Price metrics
    highest_price: Optional[float] = None
    lowest_price: Optional[float] = None

    # Origin tracking - the price level where this phase started
    origin_high: Optional[float] = None  # Highest price at phase origin
    origin_low: Optional[float] = None   # Lowest price at phase origin

    # Detection method
    detection_method: str = "events"  # "events", "swings", "wyckoff"
    
    # Wyckoff data (for ranging phases)
    range_context: Optional[str] = None  # "accumulation" or "distribution"
    wyckoff_phase: Optional[str] = None  # A, B, C, D, E
    wyckoff_events: List[Dict[str, Any]] = field(default_factory=list)
    
    # Metadata
    segment_id: str = ""
    notes: str = ""
    
    def __post_init__(self):
        if not self.segment_id:
            self.segment_id = f"{self.tf}_{self.phase.value}_{self.start_timestamp}"
    
    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        data['phase'] = self.phase.value
        return data
    
    @property
    def duration(self) -> Optional[int]:
        if self.end_timestamp is None:
            return None
        return self.end_timestamp - self.start_timestamp
    
    @property
    def is_active(self) -> bool:
        return self.end_timestamp is None
    
    def add_wyckoff_event(self, event: WyckoffEvent) -> None:
        """Add a Wyckoff event to this phase segment"""
        self.wyckoff_events.append(event.to_dict())
        self.wyckoff_phase = event.phase.value


@dataclass
class PhaseAnalyzerConfig:
    """Configuration for phase analyzer with Wyckoff enhancement"""

    # Analysis windows
    lookback_window: int = 10  # Events to analyze
    swing_lookback_window: int = 15  # Swings to analyze when falling back

    # Confidence thresholds
    confidence_threshold: float = 0.55  # Minimum confidence for phase detection

    # ============================================================================
    # MINIMUM DATA REQUIREMENTS FOR PHASE DECISION
    # ============================================================================
    min_candles_for_phase: int = 30
    min_events_for_phase: int = 3
    min_swings_for_phase: int = 7
    min_volume_samples: int = 5
    min_momentum_samples: int = 3
    require_volume_data: bool = False
    require_momentum_data: bool = False
    require_swing_data: bool = False
    neutral_confidence: float = 0.30

    # Phase detection rules (EVENT-BASED)
    uptrend_bos_ratio: float = 0.55
    downtrend_bos_ratio: float = 0.55
    ranging_choch_threshold: float = 0.30

    # Phase detection rules (SWING-BASED FALLBACK)
    swing_uptrend_ratio: float = 0.55
    swing_downtrend_ratio: float = 0.55

    # Event scarcity detection
    min_events_for_primary: int = 3
    event_recency_window: int = 7200

    # Phase management
    min_phase_duration: int = 900
    min_phase_events: int = 2
    merge_similar_phases: bool = True

    # Volume & Momentum Enhancement
    use_volume_confirmation: bool = True
    use_momentum_confirmation: bool = True
    volume_spike_threshold: float = 2.0
    high_volume_threshold: float = 1.5
    volume_momentum_alignment_bonus: float = 0.10
    enable_immediate_volume_trigger: bool = False
    immediate_momentum_confirmation: float = 0.70
    immediate_volume_spike_threshold: float = 3.0
    min_momentum_candles: int = 3
    momentum_candle_lookback: int = 10
    momentum_candle_body_ratio: float = 0.70

    # Trend Exhaustion Detection
    detect_exhaustion: bool = True
    exhaustion_no_new_event_periods: int = 3
    exhaustion_momentum_threshold: float = 0.25
    exhaustion_volume_drop_threshold: float = 0.6

    # RANGING DETECTION
    choch_triggers_range: bool = True
    range_balance_threshold: float = 0.15
    min_choch_for_range: int = 1

    # RECENCY WEIGHTING
    use_recency_weighting: bool = True
    recency_weight_factor: float = 2.0
    recency_half_window: int = 3
    
    fast_transition_from_ranging: bool = True
    ranging_exit_window: int = 4
    ranging_exit_bos_threshold: int = 2

    # NEUTRAL AS TRANSITION STATE
    use_neutral_transition: bool = True
    neutral_decision_events: int = 3
    neutral_confirmation_bos: int = 2
    neutral_to_range_choch: int = 2
    trend_exhaustion_to_neutral: bool = True
    range_breakout_to_neutral: bool = True
    
    neutral_max_events: int = 5
    neutral_force_trend_bias: bool = True

    # TIMEFRAME SCALING
    use_timeframe_scaling: bool = True
    tf_scale_base: str = "1d"

    # ============================================================================
    # WYCKOFF ENHANCED RANGE DETECTION
    # ============================================================================
    use_wyckoff_detection: bool = True  # Enable Wyckoff event detection
    wyckoff_min_confidence: float = 0.60  # Minimum confidence to use Wyckoff result
    wyckoff_override_threshold: float = 0.75  # Override standard detection at this confidence
    log_wyckoff_events: bool = True  # Log detected Wyckoff events
    
    # Wyckoff Volume Thresholds
    wyckoff_climax_volume: float = 2.0  # Volume multiplier for SC/BC
    wyckoff_high_volume: float = 1.5  # High volume threshold
    wyckoff_low_volume: float = 0.7  # Low volume threshold (for tests/LPS/LPSY)
    
    # Wyckoff Spread Thresholds  
    wyckoff_climax_spread: float = 1.8  # Spread multiplier for SC/BC
    wyckoff_wide_spread: float = 1.3
    wyckoff_narrow_spread: float = 0.7
    
    # Spring/UTAD Detection
    wyckoff_spring_penetration_min: float = 0.01
    wyckoff_spring_penetration_max: float = 0.05
    wyckoff_spring_recovery: float = 0.5
    
    # SOS/SOW Detection
    wyckoff_sos_breakout: float = 1.02  # Price must break 2% above resistance
    wyckoff_sow_breakdown: float = 0.98  # Price must break 2% below support
    
    # LPS/LPSY Detection
    wyckoff_lps_retracement_max: float = 0.5  # Max retracement
    wyckoff_lps_volume_contraction: float = 0.7
    
    # ============================================================================
    # ENHANCED RANGE START/END CONDITIONS
    # ============================================================================
    use_enhanced_range_detection: bool = True
    
    # Terminal Trend Detection (Pre-Range)
    terminal_marginal_extension: float = 0.3  # New high/low < 30% of avg = marginal
    terminal_overlap_threshold: float = 0.4  # Overlap > 40% = degrading structure
    terminal_bos_shrink: float = 0.4  # BOS distance < 40% avg = shrinking
    terminal_min_signals: int = 3  # Min signals for terminal trend
    
    # Range Start Detection
    range_rotational_threshold: float = 0.4  # Overlap > 40% = rotational
    range_absorption_volume: float = 1.3  # Volume 1.3x but no progress
    range_start_min_signals: int = 3
    
    # Range End Detection
    breakout_bos_expansion: float = 1.5  # BOS 1.5x avg = strong breakout
    breakout_pullback_depth: float = 0.4  # Pullback < 40% = shallow
    breakout_volume_threshold: float = 1.3
    range_end_min_signals: int = 3

    # Output
    verbose: bool = False


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def _normalize_timestamp(ts: Any) -> int:
    """Normalize timestamp to integer (milliseconds or seconds)"""
    if ts is None:
        return 0
    if isinstance(ts, (int, float)):
        return int(ts)
    if isinstance(ts, str):
        # Try parsing ISO format
        try:
            from datetime import datetime
            dt = datetime.fromisoformat(ts.replace('Z', '+00:00'))
            return int(dt.timestamp() * 1000)
        except:
            pass
        # Try numeric string
        try:
            return int(float(ts))
        except:
            return 0
    return 0


# =============================================================================
# WYCKOFF RANGE DETECTOR
# =============================================================================

class WyckoffRangeDetector:
    """
    Detects Wyckoff events within accumulation and distribution ranges
    Integrated into PhaseAnalyzer for enhanced range detection
    """
    
    def __init__(self, config: PhaseAnalyzerConfig):
        self.config = config
        self.logger = logger
        self._avg_volume: float = 0.0
        self._avg_spread: float = 0.0
        self._price_data: List[Dict[str, float]] = []
    
    def analyze(
        self,
        swings: List[Dict[str, Any]],
        candle_data: Dict[str, Any],
        prior_trend: str,
        events: Optional[List[Any]] = None
    ) -> Dict[str, Any]:
        """
        Analyze for Wyckoff events and range conditions
        
        Returns dict with:
        - context: "accumulation" or "distribution"
        - wyckoff_phase: Current Wyckoff phase (A-E)
        - events: List of detected Wyckoff events
        - is_range_starting: True if range start conditions met
        - is_range_ending: True if range end conditions met
        - confidence: Overall confidence
        """
        result = {
            "context": RangeContext.UNKNOWN.value,
            "wyckoff_phase": None,
            "events": [],
            "is_range_starting": False,
            "is_range_ending": False,
            "confidence": 0.0,
            "support_price": None,
            "resistance_price": None,
            "terminal_signals": [],
            "range_start_signals": [],
            "range_end_signals": []
        }
        
        if not swings or len(swings) < 4:
            return result
        
        # Determine context
        if prior_trend == "uptrend":
            result["context"] = RangeContext.DISTRIBUTION.value
        elif prior_trend == "downtrend":
            result["context"] = RangeContext.ACCUMULATION.value
        
        # Calculate averages
        self._calculate_averages(candle_data)
        self._process_candle_data(candle_data)
        
        sorted_swings = sorted(swings, key=lambda s: _normalize_timestamp(s.get("timestamp", 0)))
        
        # Detect Phase A events
        if result["context"] == RangeContext.ACCUMULATION.value:
            self._detect_accumulation_events(sorted_swings, events, result)
        else:
            self._detect_distribution_events(sorted_swings, events, result)
        
        # Detect terminal trend / range start signals
        self._detect_range_transition_signals(sorted_swings, events, prior_trend, result)
        
        # Calculate confidence
        self._calculate_confidence(result)
        
        return result
    
    def _calculate_averages(self, candle_data: Dict[str, Any]) -> None:
        """Calculate average volume and spread"""
        volumes = candle_data.get("volume", [])
        highs = candle_data.get("high", [])
        lows = candle_data.get("low", [])
        
        if volumes and len(volumes) >= 10:
            self._avg_volume = sum(volumes[-20:]) / min(20, len(volumes))
        else:
            self._avg_volume = 1.0
        
        if highs and lows and len(highs) >= 10:
            spreads = [h - l for h, l in zip(highs[-20:], lows[-20:])]
            self._avg_spread = sum(spreads) / len(spreads) if spreads else 1.0
        else:
            self._avg_spread = 1.0
    
    def _process_candle_data(self, candle_data: Dict[str, Any]) -> None:
        """Process candle data into list"""
        self._price_data = []
        
        opens = candle_data.get("open", [])
        highs = candle_data.get("high", [])
        lows = candle_data.get("low", [])
        closes = candle_data.get("close", [])
        volumes = candle_data.get("volume", [])
        timestamps = candle_data.get("x", candle_data.get("timestamp", []))
        
        min_len = min(len(opens), len(highs), len(lows), len(closes)) if opens else 0
        
        for i in range(min_len):
            candle = {
                "open": opens[i],
                "high": highs[i],
                "low": lows[i],
                "close": closes[i],
                "volume": volumes[i] if i < len(volumes) else 0,
                "timestamp": _normalize_timestamp(timestamps[i]) if i < len(timestamps) else i,
                "spread": highs[i] - lows[i]
            }
            self._price_data.append(candle)
    
    def _detect_accumulation_events(
        self,
        swings: List[Dict[str, Any]],
        events: Optional[List[Any]],
        result: Dict[str, Any]
    ) -> None:
        """Detect accumulation Wyckoff events"""
        wyckoff_events = []
        
        # Find SC (Selling Climax) - lowest swing with high volume
        lows = [(i, s) for i, s in enumerate(swings) if s.get("structure") in ["L", "LL"]]
        
        if not lows:
            return
        
        sc_candidate = min(lows, key=lambda x: x[1].get("price", float('inf')))
        sc_idx, sc_swing = sc_candidate
        sc_price = sc_swing.get("price", 0)
        sc_ts = _normalize_timestamp(sc_swing.get("timestamp", 0))
        
        # Check volume for climax
        nearby_candles = [c for c in self._price_data if abs(c["timestamp"] - sc_ts) < 10]
        vol_ratio = 1.0
        if nearby_candles and self._avg_volume > 0:
            max_vol = max(c["volume"] for c in nearby_candles)
            vol_ratio = max_vol / self._avg_volume
        
        is_climax = vol_ratio >= self.config.wyckoff_climax_volume
        
        # Add SC event
        wyckoff_events.append({
            "event": WyckoffEventType.SC.value,
            "phase": WyckoffPhase.PHASE_A.value,
            "timestamp": sc_ts,
            "price": sc_price,
            "volume_ratio": vol_ratio,
            "confidence": 0.85 if is_climax else 0.6
        })
        
        result["support_price"] = sc_price
        
        # Find AR (Automatic Rally) after SC
        ar_candidates = [(i, s) for i, s in enumerate(swings[sc_idx+1:], sc_idx+1) 
                        if s.get("structure") in ["H", "HH", "LH"]]
        
        if ar_candidates:
            ar_idx, ar_swing = ar_candidates[0]
            ar_price = ar_swing.get("price", 0)
            
            wyckoff_events.append({
                "event": WyckoffEventType.AR.value,
                "phase": WyckoffPhase.PHASE_A.value,
                "timestamp": ar_swing.get("timestamp", 0),
                "price": ar_price,
                "confidence": 0.7
            })
            
            result["resistance_price"] = ar_price
            
            # Find ST after AR
            st_candidates = [(i, s) for i, s in enumerate(swings[ar_idx+1:], ar_idx+1)
                           if s.get("structure") in ["L", "LL", "HL"]]
            
            if st_candidates:
                st_swing = st_candidates[0][1]
                st_price = st_swing.get("price", 0)
                
                # ST should be near SC
                is_valid_st = st_price >= sc_price * 0.98
                
                wyckoff_events.append({
                    "event": WyckoffEventType.ST.value,
                    "phase": WyckoffPhase.PHASE_A.value,
                    "timestamp": st_swing.get("timestamp", 0),
                    "price": st_price,
                    "confidence": 0.75 if is_valid_st else 0.5
                })
                
                result["wyckoff_phase"] = WyckoffPhase.PHASE_B.value
        
        # Detect Spring
        if result.get("support_price"):
            support = result["support_price"]
            for i, swing in enumerate(swings):
                price = swing.get("price", 0)
                structure = swing.get("structure", "")
                
                if structure in ["L", "LL"]:
                    penetration = (support - price) / support if support > 0 else 0
                    
                    if (self.config.wyckoff_spring_penetration_min <= penetration <= 
                        self.config.wyckoff_spring_penetration_max):
                        
                        # Check for recovery
                        if i + 1 < len(swings):
                            next_price = swings[i + 1].get("price", 0)
                            drop = support - price
                            recovery = next_price - price
                            recovery_ratio = recovery / drop if drop > 0 else 0
                            
                            if recovery_ratio >= self.config.wyckoff_spring_recovery:
                                wyckoff_events.append({
                                    "event": WyckoffEventType.SPRING.value,
                                    "phase": WyckoffPhase.PHASE_C.value,
                                    "timestamp": swing.get("timestamp", 0),
                                    "price": price,
                                    "confidence": 0.8
                                })
                                result["wyckoff_phase"] = WyckoffPhase.PHASE_C.value
                                break
        
        # Detect SOS (Sign of Strength)
        if result.get("resistance_price") and events:
            resistance = result["resistance_price"]
            for event in events:
                if (getattr(event, 'type', '') == "BOS" and 
                    getattr(event, 'direction', '') == "bullish"):
                    
                    event_price = getattr(event, 'new_price', 0)
                    
                    if event_price > resistance * self.config.wyckoff_sos_breakout:
                        wyckoff_events.append({
                            "event": WyckoffEventType.SOS.value,
                            "phase": WyckoffPhase.PHASE_D.value,
                            "timestamp": getattr(event, 'timestamp', 0),
                            "price": event_price,
                            "confidence": 0.85
                        })
                        result["wyckoff_phase"] = WyckoffPhase.PHASE_D.value
                        result["is_range_ending"] = True
                        break
        
        result["events"] = wyckoff_events
    
    def _detect_distribution_events(
        self,
        swings: List[Dict[str, Any]],
        events: Optional[List[Any]],
        result: Dict[str, Any]
    ) -> None:
        """Detect distribution Wyckoff events"""
        wyckoff_events = []
        
        # Find BC (Buying Climax) - highest swing with high volume
        highs = [(i, s) for i, s in enumerate(swings) if s.get("structure") in ["H", "HH"]]
        
        if not highs:
            return
        
        bc_candidate = max(highs, key=lambda x: x[1].get("price", 0))
        bc_idx, bc_swing = bc_candidate
        bc_price = bc_swing.get("price", 0)
        bc_ts = _normalize_timestamp(bc_swing.get("timestamp", 0))
        
        # Check volume for climax
        nearby_candles = [c for c in self._price_data if abs(c["timestamp"] - bc_ts) < 10]
        vol_ratio = 1.0
        if nearby_candles and self._avg_volume > 0:
            max_vol = max(c["volume"] for c in nearby_candles)
            vol_ratio = max_vol / self._avg_volume
        
        is_climax = vol_ratio >= self.config.wyckoff_climax_volume
        
        # Add BC event
        wyckoff_events.append({
            "event": WyckoffEventType.BC.value,
            "phase": WyckoffPhase.PHASE_A.value,
            "timestamp": bc_ts,
            "price": bc_price,
            "volume_ratio": vol_ratio,
            "confidence": 0.85 if is_climax else 0.6
        })
        
        result["resistance_price"] = bc_price
        
        # Find AR (Automatic Reaction) after BC
        ar_candidates = [(i, s) for i, s in enumerate(swings[bc_idx+1:], bc_idx+1) 
                        if s.get("structure") in ["L", "LL", "HL"]]
        
        if ar_candidates:
            ar_idx, ar_swing = ar_candidates[0]
            ar_price = ar_swing.get("price", 0)
            
            wyckoff_events.append({
                "event": WyckoffEventType.AR.value,
                "phase": WyckoffPhase.PHASE_A.value,
                "timestamp": ar_swing.get("timestamp", 0),
                "price": ar_price,
                "confidence": 0.7
            })
            
            result["support_price"] = ar_price
            
            # Find ST after AR
            st_candidates = [(i, s) for i, s in enumerate(swings[ar_idx+1:], ar_idx+1)
                           if s.get("structure") in ["H", "HH", "LH"]]
            
            if st_candidates:
                st_swing = st_candidates[0][1]
                st_price = st_swing.get("price", 0)
                
                is_valid_st = st_price <= bc_price * 1.02
                
                wyckoff_events.append({
                    "event": WyckoffEventType.ST.value,
                    "phase": WyckoffPhase.PHASE_A.value,
                    "timestamp": st_swing.get("timestamp", 0),
                    "price": st_price,
                    "confidence": 0.75 if is_valid_st else 0.5
                })
                
                result["wyckoff_phase"] = WyckoffPhase.PHASE_B.value
        
        # Detect UTAD
        if result.get("resistance_price"):
            resistance = result["resistance_price"]
            for i, swing in enumerate(swings):
                price = swing.get("price", 0)
                structure = swing.get("structure", "")
                
                if structure in ["H", "HH"]:
                    penetration = (price - resistance) / resistance if resistance > 0 else 0
                    
                    if (self.config.wyckoff_spring_penetration_min <= penetration <= 
                        self.config.wyckoff_spring_penetration_max):
                        
                        if i + 1 < len(swings):
                            next_price = swings[i + 1].get("price", 0)
                            push = price - resistance
                            recovery = price - next_price
                            recovery_ratio = recovery / push if push > 0 else 0
                            
                            if recovery_ratio >= self.config.wyckoff_spring_recovery:
                                wyckoff_events.append({
                                    "event": WyckoffEventType.UTAD.value,
                                    "phase": WyckoffPhase.PHASE_C.value,
                                    "timestamp": swing.get("timestamp", 0),
                                    "price": price,
                                    "confidence": 0.8
                                })
                                result["wyckoff_phase"] = WyckoffPhase.PHASE_C.value
                                break
        
        # Detect SOW (Sign of Weakness)
        if result.get("support_price") and events:
            support = result["support_price"]
            for event in events:
                if (getattr(event, 'type', '') == "BOS" and 
                    getattr(event, 'direction', '') == "bearish"):
                    
                    event_price = getattr(event, 'new_price', 0)
                    
                    if event_price < support * self.config.wyckoff_sow_breakdown:
                        wyckoff_events.append({
                            "event": WyckoffEventType.SOW.value,
                            "phase": WyckoffPhase.PHASE_D.value,
                            "timestamp": getattr(event, 'timestamp', 0),
                            "price": event_price,
                            "confidence": 0.85
                        })
                        result["wyckoff_phase"] = WyckoffPhase.PHASE_D.value
                        result["is_range_ending"] = True
                        break
        
        result["events"] = wyckoff_events
    
    def _detect_range_transition_signals(
        self,
        swings: List[Dict[str, Any]],
        events: Optional[List[Any]],
        prior_trend: str,
        result: Dict[str, Any]
    ) -> None:
        """Detect terminal trend and range start/end signals"""
        terminal_signals = []
        range_start_signals = []
        range_end_signals = []
        
        if len(swings) < 4:
            return
        
        # Calculate swing metrics
        upswings = []
        downswings = []
        overlaps = 0
        total_comparisons = 0
        
        for i in range(1, len(swings)):
            prev_price = swings[i-1].get("price", 0)
            curr_price = swings[i].get("price", 0)
            swing_range = abs(curr_price - prev_price)
            
            if curr_price > prev_price:
                upswings.append(swing_range)
            else:
                downswings.append(swing_range)
        
        # Calculate overlap
        for i in range(2, len(swings)):
            p1 = swings[i-2].get("price", 0)
            p2 = swings[i-1].get("price", 0)
            p3 = swings[i].get("price", 0)
            
            range1 = (min(p1, p2), max(p1, p2))
            range2 = (min(p2, p3), max(p2, p3))
            
            overlap_start = max(range1[0], range2[0])
            overlap_end = min(range1[1], range2[1])
            
            if overlap_end > overlap_start:
                overlaps += 1
            total_comparisons += 1
        
        overlap_ratio = overlaps / total_comparisons if total_comparisons > 0 else 0
        
        # Terminal Trend Signals
        if prior_trend == "uptrend":
            # Check for contracting upswings
            if len(upswings) >= 3:
                recent_avg = sum(upswings[-2:]) / 2
                older_avg = sum(upswings[:-2]) / max(1, len(upswings) - 2)
                if recent_avg < older_avg * 0.7:
                    terminal_signals.append("UPSWING_CONTRACTING")
            
            # Check for marginal new highs
            marginal_highs = 0
            avg_up = sum(upswings) / len(upswings) if upswings else 1
            for i, s in enumerate(swings):
                if s.get("structure") == "HH" and i > 0:
                    extension = abs(s.get("price", 0) - swings[i-1].get("price", 0))
                    if extension < avg_up * self.config.terminal_marginal_extension:
                        marginal_highs += 1
            if marginal_highs >= 2:
                terminal_signals.append(f"MARGINAL_HIGHS({marginal_highs})")
        
        elif prior_trend == "downtrend":
            # Check for contracting downswings
            if len(downswings) >= 3:
                recent_avg = sum(downswings[-2:]) / 2
                older_avg = sum(downswings[:-2]) / max(1, len(downswings) - 2)
                if recent_avg < older_avg * 0.7:
                    terminal_signals.append("DOWNSWING_CONTRACTING")
            
            # Check for marginal new lows
            marginal_lows = 0
            avg_down = sum(downswings) / len(downswings) if downswings else 1
            for i, s in enumerate(swings):
                if s.get("structure") == "LL" and i > 0:
                    extension = abs(s.get("price", 0) - swings[i-1].get("price", 0))
                    if extension < avg_down * self.config.terminal_marginal_extension:
                        marginal_lows += 1
            if marginal_lows >= 2:
                terminal_signals.append(f"MARGINAL_LOWS({marginal_lows})")
        
        # High overlap = Range starting
        if overlap_ratio > self.config.terminal_overlap_threshold:
            terminal_signals.append(f"HIGH_OVERLAP({overlap_ratio:.0%})")
        
        # Check BOS characteristics from events
        if events:
            bos_events = [e for e in events if getattr(e, 'type', '') == "BOS"]
            if len(bos_events) >= 3:
                # Check for shrinking BOS distance
                distances = []
                for e in bos_events:
                    broken = getattr(e, 'broken_price', 0)
                    new = getattr(e, 'new_price', 0)
                    if broken and new:
                        distances.append(abs(new - broken))
                
                if len(distances) >= 3:
                    recent_dist = sum(distances[-2:]) / 2
                    older_dist = sum(distances[:-2]) / max(1, len(distances) - 2)
                    if recent_dist < older_dist * self.config.terminal_bos_shrink:
                        terminal_signals.append("BOS_DISTANCE_SHRINKING")
            
            # Count failed BOS (followed by opposite CHoCH)
            failed_bos = 0
            for i, e in enumerate(bos_events):
                e_dir = getattr(e, 'direction', '')
                e_ts = getattr(e, 'timestamp', 0)
                
                next_events = [ev for ev in events if getattr(ev, 'timestamp', 0) > e_ts]
                for ne in next_events[:3]:
                    if getattr(ne, 'type', '') == "CHoCH":
                        ne_dir = getattr(ne, 'direction', '')
                        if (e_dir == "bullish" and ne_dir == "bearish") or \
                           (e_dir == "bearish" and ne_dir == "bullish"):
                            failed_bos += 1
                            break
            
            if failed_bos >= 2:
                terminal_signals.append(f"FAILED_BOS({failed_bos})")
        
        # Range Start Signals
        if overlap_ratio > self.config.range_rotational_threshold:
            range_start_signals.append(f"ROTATIONAL_SWINGS({overlap_ratio:.0%})")
        
        # Balanced swing ranges = ranging
        if upswings and downswings:
            avg_up = sum(upswings) / len(upswings)
            avg_down = sum(downswings) / len(downswings)
            ratio = avg_up / avg_down if avg_down > 0 else 1
            if 0.7 < ratio < 1.4:
                range_start_signals.append("BALANCED_SWINGS")
        
        # Range End Signals (from Wyckoff events)
        wyckoff_events = result.get("events", [])
        for we in wyckoff_events:
            event_type = we.get("event", "")
            if event_type in ["SOS", "SOW"]:
                range_end_signals.append(f"{event_type}_DETECTED")
            elif event_type in ["LPS", "LPSY"]:
                range_end_signals.append(f"{event_type}_DETECTED")
        
        result["terminal_signals"] = terminal_signals
        result["range_start_signals"] = range_start_signals
        result["range_end_signals"] = range_end_signals
        
        # Determine if range is starting
        if len(terminal_signals) >= self.config.terminal_min_signals:
            result["is_range_starting"] = True
        elif len(range_start_signals) >= self.config.range_start_min_signals:
            result["is_range_starting"] = True
    
    def _calculate_confidence(self, result: Dict[str, Any]) -> None:
        """Calculate overall confidence"""
        wyckoff_events = result.get("events", [])
        
        if not wyckoff_events:
            result["confidence"] = 0.0
            return
        
        # Base confidence from events
        avg_conf = sum(e.get("confidence", 0) for e in wyckoff_events) / len(wyckoff_events)
        
        # Bonus for complete sequence
        event_types = [e.get("event") for e in wyckoff_events]
        
        if result["context"] == RangeContext.ACCUMULATION.value:
            required = [WyckoffEventType.SC.value, WyckoffEventType.AR.value, WyckoffEventType.ST.value]
        else:
            required = [WyckoffEventType.BC.value, WyckoffEventType.AR.value, WyckoffEventType.ST.value]
        
        found = sum(1 for r in required if r in event_types)
        sequence_bonus = (found / len(required)) * 0.2
        
        # Bonus for Phase C/D events
        phase_bonus = 0.0
        if any(e in event_types for e in [WyckoffEventType.SPRING.value, WyckoffEventType.UTAD.value]):
            phase_bonus += 0.1
        if any(e in event_types for e in [WyckoffEventType.SOS.value, WyckoffEventType.SOW.value]):
            phase_bonus += 0.1
        
        result["confidence"] = min(1.0, avg_conf + sequence_bonus + phase_bonus)


# =============================================================================
# MAIN PHASE ANALYZER CLASS
# =============================================================================

class PhaseAnalyzer:
    """
    Analyzes structural events to determine market phases
    Enhanced with Wyckoff event detection for ranging phases
    Falls back to swing analysis when events are sparse
    """
    
    def __init__(self, config: Optional[PhaseAnalyzerConfig] = None):
        self.config = config or PhaseAnalyzerConfig()
        self.logger = logger

        # State management
        self.phases: Dict[str, List[PhaseSegment]] = defaultdict(list)
        self.current_phases: Dict[str, PhaseSegment] = {}
        
        # Neutral event counter
        self.neutral_event_count: Dict[str, int] = {}

        # Store swings for fallback analysis
        self.swing_cache: Dict[str, List[Dict[str, Any]]] = {}

        # Cache for volume and momentum data
        self.volume_cache: Dict[str, List[Dict[str, Any]]] = {}
        self.momentum_cache: Dict[str, List[Dict[str, Any]]] = {}
        
        # Cache for raw candle data
        self.candle_cache: Dict[str, Dict[str, Any]] = {}
        
        # Wyckoff detector
        if self.config.use_wyckoff_detection:
            self.wyckoff_detector = WyckoffRangeDetector(self.config)
        else:
            self.wyckoff_detector = None
        
        # Wyckoff analysis cache
        self.wyckoff_cache: Dict[str, Dict[str, Any]] = {}
    
    # =========================================================================
    # PRICE BOUNDS HELPERS
    # =========================================================================
    
    def _get_price_bounds_from_candles(
        self, 
        tf: str,
        start_ts: Optional[int] = None, 
        end_ts: Optional[int] = None
    ) -> Tuple[Optional[float], Optional[float]]:
        """Get highest and lowest prices from candle data"""
        chart_data = self.candle_cache.get(tf, {})
        if not chart_data:
            return None, None
        
        highs = chart_data.get("high", [])
        lows = chart_data.get("low", [])
        timestamps = chart_data.get("x", [])
        
        if not highs or not lows or len(highs) != len(lows):
            return None, None
        
        if not timestamps or len(timestamps) != len(highs):
            if highs and lows:
                return max(highs), min(lows)
            return None, None
        
        def normalize_ts(ts):
            if isinstance(ts, str):
                try:
                    dt = datetime.fromisoformat(ts.replace('Z', '+00:00'))
                    return int(dt.timestamp() * 1000)
                except:
                    return int(ts) if str(ts).isdigit() else 0
            elif isinstance(ts, (int, float)):
                return int(ts) if ts > 1e12 else int(ts * 1000)
            return 0
        
        filtered_highs = []
        filtered_lows = []
        
        for i, ts in enumerate(timestamps):
            candle_ts = normalize_ts(ts)
            
            if start_ts is not None and candle_ts < start_ts:
                continue
            if end_ts is not None and candle_ts > end_ts:
                continue
            
            if i < len(highs) and i < len(lows):
                h = highs[i]
                l = lows[i]
                if isinstance(h, (int, float)) and h > 0:
                    filtered_highs.append(h)
                if isinstance(l, (int, float)) and l > 0:
                    filtered_lows.append(l)
        
        if not filtered_highs or not filtered_lows:
            return None, None
        
        return max(filtered_highs), min(filtered_lows)

    def _get_price_bounds_from_swings(
        self, 
        swings: List[Dict[str, Any]], 
        start_ts: Optional[int] = None, 
        end_ts: Optional[int] = None
    ) -> Tuple[Optional[float], Optional[float]]:
        """Get highest and lowest prices from swings"""
        if not swings:
            return None, None
        
        prices = []
        for s in swings:
            price = s.get("price", 0)
            ts = s.get("timestamp", 0)
            if price <= 0:
                continue
            if start_ts is not None and ts < start_ts:
                continue
            if end_ts is not None and ts > end_ts:
                continue
            prices.append(price)
        
        if not prices:
            return None, None
        
        return max(prices), min(prices)
    
    # =========================================================================
    # TIMEFRAME HELPERS
    # =========================================================================
    
    def get_min_phase_duration_for_tf(self, tf: str) -> int:
        """Get minimum phase duration based on timeframe"""
        tf_seconds = {
            '1m': 60, '5m': 300, '15m': 900, '30m': 1800,
            '1h': 3600, '4h': 14400, '1d': 86400, '1w': 604800,
            '1M': 2592000, '3M': 7776000
        }
        candle_duration = tf_seconds.get(tf, 3600)
        min_candles = 25
        return max(self.config.min_phase_duration, candle_duration * min_candles)
    
    def get_tf_scale_factor(self, tf: str) -> float:
        """Get scaling factor for timeframe"""
        if not self.config.use_timeframe_scaling:
            return 1.0
        
        tf_scale = {
            '1m': 8.0, '5m': 6.0, '15m': 4.0, '30m': 3.0,
            '1h': 2.0, '4h': 1.5, '1d': 1.0, '1w': 0.8, '1M': 0.6,
        }
        return tf_scale.get(tf, 1.0)
    
    def get_scaled_lookback_window(self, tf: str) -> int:
        """Get lookback window scaled for timeframe"""
        scale = self.get_tf_scale_factor(tf)
        return max(3, int(self.config.lookback_window * scale))
    
    def get_scaled_neutral_decision_events(self, tf: str) -> int:
        """Get neutral decision events scaled for timeframe"""
        scale = self.get_tf_scale_factor(tf)
        return max(2, int(self.config.neutral_decision_events * scale))
    
    def get_scaled_neutral_max_events(self, tf: str) -> int:
        """Get max neutral events scaled for timeframe"""
        scale = self.get_tf_scale_factor(tf)
        return max(3, int(self.config.neutral_max_events * scale))
    
    def get_scaled_neutral_confirmation_bos(self, tf: str) -> int:
        """Get BOS confirmation count scaled for timeframe"""
        scale = self.get_tf_scale_factor(tf)
        return max(1, int(self.config.neutral_confirmation_bos * scale))
    
    def is_phase_duration_valid(self, tf: str, start_ts: int, end_ts: Optional[int]) -> bool:
        """Check if phase has valid minimum duration"""
        if end_ts is None:
            return True
        
        start_sec = start_ts // 1000 if start_ts > 1e12 else start_ts
        end_sec = end_ts // 1000 if end_ts > 1e12 else end_ts
        
        duration = end_sec - start_sec
        min_duration = self.get_min_phase_duration_for_tf(tf)
        
        return duration >= min_duration
    
    # =========================================================================
    # DATA SUFFICIENCY CHECK
    # =========================================================================
    
    def check_data_sufficiency(
        self,
        tf: str,
        events: List[Any],
        swings: List[Dict[str, Any]],
        volume_metrics: Dict[str, Any],
        momentum_metrics: Dict[str, Any]
    ) -> Tuple[bool, List[str]]:
        """Check if we have sufficient data for phase decision"""
        missing = []
        
        candle_data = self.candle_cache.get(tf, {})
        candle_count = len(candle_data.get("close", []))
        if candle_count < self.config.min_candles_for_phase:
            missing.append(f"CANDLES({candle_count}/{self.config.min_candles_for_phase})")
        
        has_enough_events = len(events) >= self.config.min_events_for_phase
        has_enough_swings = len(swings) >= self.config.min_swings_for_phase
        
        if not has_enough_events and not has_enough_swings:
            missing.append(f"EVENTS({len(events)}/{self.config.min_events_for_phase}) or SWINGS({len(swings)}/{self.config.min_swings_for_phase})")
        
        if self.config.require_volume_data:
            volume_samples = volume_metrics.get("sample_count", 0)
            has_valid_volume = volume_metrics.get("volume_ratio", 0) > 0
            if volume_samples < self.config.min_volume_samples or not has_valid_volume:
                missing.append(f"VOLUME({volume_samples}/{self.config.min_volume_samples})")
        
        if self.config.require_momentum_data:
            momentum_samples = momentum_metrics.get("sample_count", 0)
            has_valid_momentum = momentum_metrics.get("momentum_score", -1) >= 0
            if momentum_samples < self.config.min_momentum_samples or not has_valid_momentum:
                missing.append(f"MOMENTUM({momentum_samples}/{self.config.min_momentum_samples})")
        
        return len(missing) == 0, missing
    
    # =========================================================================
    # VOLUME AND MOMENTUM METRICS
    # =========================================================================
    
    def calculate_volume_metrics(
        self,
        swings: List[Dict[str, Any]],
        tf: str
    ) -> Dict[str, Any]:
        """Calculate volume metrics for phase detection"""
        if not self.config.use_volume_confirmation:
            return {"avg_volume": 0, "volume_ratio": 1.0, "has_spike": False, "volume_score": 0.5, "volume_direction": "neutral"}
        
        # Use candle data if available
        if tf in self.candle_cache:
            result = self._calculate_volume_from_candles(tf)
            if result.get("volume_ratio", 1.0) != 1.0:
                return result
        
        if not swings or len(swings) < 2:
            return {"avg_volume": 0, "volume_ratio": 1.0, "has_spike": False, "volume_score": 0.5, "volume_direction": "neutral"}

        try:
            recent_swings = swings[-min(5, len(swings)):]
            volumes = [s.get("volume", 0) for s in recent_swings if s.get("volume", 0) > 0]

            if len(volumes) < 2:
                return {"avg_volume": 0, "volume_ratio": 1.0, "has_spike": False, "volume_score": 0.5, "volume_direction": "neutral"}

            avg_volume = sum(volumes) / len(volumes)
            current_volume = volumes[-1]
            prev_volume = volumes[-2] if len(volumes) > 1 else current_volume

            volume_ratio = current_volume / avg_volume if avg_volume > 0 else 1.0
            volume_change = (current_volume - prev_volume) / prev_volume if prev_volume > 0 else 0

            if volume_change > 0.2:
                volume_direction = "increasing"
                volume_score = min(1.0, volume_change)
            elif volume_change < -0.2:
                volume_direction = "decreasing"
                volume_score = min(1.0, abs(volume_change))
            else:
                volume_direction = "neutral"
                volume_score = 0.5

            has_spike = volume_ratio >= self.config.volume_spike_threshold

            return {
                "avg_volume": avg_volume,
                "volume_ratio": volume_ratio,
                "has_spike": has_spike,
                "volume_direction": volume_direction,
                "volume_score": volume_score
            }
        except Exception as e:
            if self.config.verbose:
                self.logger.warning(f"[{tf}] Volume calculation error: {e}")
            return {"avg_volume": 0, "volume_ratio": 1.0, "has_spike": False, "volume_score": 0.5, "volume_direction": "neutral"}

    def _calculate_volume_from_candles(self, tf: str) -> Dict[str, Any]:
        """Calculate volume from candle data"""
        chart_data = self.candle_cache.get(tf, {})
        volumes = chart_data.get("volume", [])
        
        if not volumes or len(volumes) < 10:
            return {"avg_volume": 0, "volume_ratio": 1.0, "has_spike": False, "volume_score": 0.5, "volume_direction": "neutral"}
        
        try:
            lookback_avg = min(20, len(volumes))
            lookback_recent = min(5, len(volumes))
            
            avg_window = volumes[-lookback_avg:-lookback_recent] if len(volumes) > lookback_recent + 5 else volumes[-lookback_avg:]
            avg_volume = sum(avg_window) / len(avg_window) if avg_window else 0
            
            if avg_volume <= 0:
                return {"avg_volume": 0, "volume_ratio": 1.0, "has_spike": False, "volume_score": 0.5, "volume_direction": "neutral"}
            
            recent_volumes = volumes[-lookback_recent:]
            current_volume = recent_volumes[-1] if recent_volumes else 0
            max_recent_volume = max(recent_volumes) if recent_volumes else 0
            
            volume_for_ratio = max(current_volume, max_recent_volume)
            volume_ratio = volume_for_ratio / avg_volume if avg_volume > 0 else 1.0
            
            recent_avg = sum(recent_volumes) / len(recent_volumes) if recent_volumes else 0
            volume_change = (recent_avg - avg_volume) / avg_volume if avg_volume > 0 else 0
            
            if volume_change > 0.3:
                volume_direction = "increasing"
                volume_score = min(1.0, volume_change)
            elif volume_change < -0.2:
                volume_direction = "decreasing"
                volume_score = min(1.0, abs(volume_change))
            else:
                volume_direction = "neutral"
                volume_score = 0.5
            
            has_spike = volume_ratio >= self.config.volume_spike_threshold
            has_extreme_spike = any(v >= avg_volume * self.config.immediate_volume_spike_threshold for v in recent_volumes)
            
            if has_extreme_spike:
                has_spike = True
                volume_ratio = max(volume_ratio, max_recent_volume / avg_volume)
            
            return {
                "avg_volume": avg_volume,
                "volume_ratio": volume_ratio,
                "has_spike": has_spike,
                "volume_direction": volume_direction,
                "volume_score": volume_score,
                "max_recent_volume": max_recent_volume,
                "current_volume": current_volume
            }
        except Exception as e:
            if self.config.verbose:
                self.logger.warning(f"[{tf}] Candle volume error: {e}")
            return {"avg_volume": 0, "volume_ratio": 1.0, "has_spike": False, "volume_score": 0.5, "volume_direction": "neutral"}

    def calculate_momentum_metrics(
        self,
        swings: List[Dict[str, Any]],
        tf: str
    ) -> Dict[str, Any]:
        """Calculate momentum metrics"""
        if not swings or not self.config.use_momentum_confirmation:
            return {"momentum_score": 0.5, "momentum_direction": "neutral"}

        if len(swings) < 3:
            return {"momentum_score": 0.5, "momentum_direction": "neutral"}

        try:
            recent_swings = swings[-min(5, len(swings)):]
            prices = [s.get("price", 0) for s in recent_swings if s.get("price", 0) > 0]

            if len(prices) < 3:
                return {"momentum_score": 0.5, "momentum_direction": "neutral"}

            current_price = prices[-1]
            start_price = prices[0]
            mid_price = prices[len(prices) // 2]

            overall_momentum = (current_price - start_price) / start_price if start_price > 0 else 0
            recent_momentum = (current_price - mid_price) / mid_price if mid_price > 0 else 0

            avg_momentum = (overall_momentum + recent_momentum) / 2
            momentum_score = min(1.0, abs(avg_momentum * 10))

            if avg_momentum > 0.01:
                momentum_direction = "bullish"
            elif avg_momentum < -0.01:
                momentum_direction = "bearish"
            else:
                momentum_direction = "neutral"

            return {
                "momentum_score": momentum_score,
                "momentum_direction": momentum_direction,
                "raw_momentum": avg_momentum
            }
        except Exception as e:
            if self.config.verbose:
                self.logger.warning(f"[{tf}] Momentum calculation error: {e}")
            return {"momentum_score": 0.5, "momentum_direction": "neutral"}

    def set_candle_data(self, tf: str, chart_data: Dict[str, Any]) -> None:
        """Cache raw candle data"""
        self.candle_cache[tf] = chart_data

    def detect_momentum_candles(self, tf: str, lookback: Optional[int] = None) -> Dict[str, Any]:
        """Detect momentum candles in recent price action"""
        if tf not in self.candle_cache:
            return {
                "bullish_momentum_candles": 0,
                "bearish_momentum_candles": 0,
                "dominant_direction": "neutral",
                "momentum_candle_ratio": 0.0,
                "avg_body_ratio": 0.0,
                "has_momentum_confirmation": False
            }
        
        chart_data = self.candle_cache[tf]
        lookback = lookback or self.config.momentum_candle_lookback
        
        opens = chart_data.get("open", [])
        highs = chart_data.get("high", [])
        lows = chart_data.get("low", [])
        closes = chart_data.get("close", [])
        volumes = chart_data.get("volume", [])
        
        if len(closes) < lookback:
            return {
                "bullish_momentum_candles": 0,
                "bearish_momentum_candles": 0,
                "dominant_direction": "neutral",
                "momentum_candle_ratio": 0.0,
                "avg_body_ratio": 0.0,
                "has_momentum_confirmation": False
            }
        
        vol_window = min(20, len(volumes))
        avg_volume = sum(volumes[-vol_window:]) / vol_window if vol_window > 0 else 0
        
        bullish_momentum = 0
        bearish_momentum = 0
        body_ratios = []
        
        for i in range(-lookback, 0):
            try:
                o = opens[i]
                h = highs[i]
                l = lows[i]
                c = closes[i]
                v = volumes[i] if volumes else 0
                
                candle_range = h - l
                if candle_range <= 0:
                    continue
                
                body = abs(c - o)
                body_ratio = body / candle_range
                body_ratios.append(body_ratio)
                
                is_bullish = c > o
                is_bearish = c < o
                
                is_momentum_candle = (
                    body_ratio >= self.config.momentum_candle_body_ratio and
                    (v >= avg_volume * 1.2 if avg_volume > 0 else True)
                )
                
                if is_momentum_candle:
                    if is_bullish:
                        bullish_momentum += 1
                    elif is_bearish:
                        bearish_momentum += 1
            except (IndexError, TypeError):
                continue
        
        total_momentum_candles = bullish_momentum + bearish_momentum
        momentum_candle_ratio = total_momentum_candles / lookback if lookback > 0 else 0
        avg_body_ratio = sum(body_ratios) / len(body_ratios) if body_ratios else 0
        
        if bullish_momentum > bearish_momentum and bullish_momentum >= self.config.min_momentum_candles:
            dominant_direction = "bullish"
            has_confirmation = True
        elif bearish_momentum > bullish_momentum and bearish_momentum >= self.config.min_momentum_candles:
            dominant_direction = "bearish"
            has_confirmation = True
        else:
            dominant_direction = "neutral"
            has_confirmation = False
        
        return {
            "bullish_momentum_candles": bullish_momentum,
            "bearish_momentum_candles": bearish_momentum,
            "dominant_direction": dominant_direction,
            "momentum_candle_ratio": momentum_candle_ratio,
            "avg_body_ratio": avg_body_ratio,
            "has_momentum_confirmation": has_confirmation
        }

    def check_immediate_volume_trigger(
        self,
        tf: str,
        volume_metrics: Dict[str, Any],
        momentum_metrics: Dict[str, Any]
    ) -> Tuple[Optional[Phase], float]:
        """Check for immediate phase trigger based on extreme volume + momentum"""
        if not self.config.enable_immediate_volume_trigger:
            return None, 0.0
        
        volume_ratio = volume_metrics.get("volume_ratio", 1.0)
        has_extreme_spike = volume_ratio >= self.config.immediate_volume_spike_threshold
        
        if not has_extreme_spike:
            return None, 0.0
        
        candle_analysis = self.detect_momentum_candles(tf)
        momentum_direction = momentum_metrics.get("momentum_direction", "neutral")
        momentum_score = momentum_metrics.get("momentum_score", 0.5)
        
        has_momentum_confirmation = (
            momentum_score >= self.config.immediate_momentum_confirmation and
            candle_analysis.get("has_momentum_confirmation", False)
        )
        
        if not has_momentum_confirmation:
            return None, 0.0
        
        candle_direction = candle_analysis.get("dominant_direction", "neutral")
        
        if momentum_direction == "bullish" and candle_direction == "bullish":
            base_confidence = 0.85
            vol_bonus = min(0.1, (volume_ratio - self.config.immediate_volume_spike_threshold) * 0.05)
            mom_bonus = self.config.volume_momentum_alignment_bonus
            confidence = min(0.98, base_confidence + vol_bonus + mom_bonus)
            
            print(f"  IMMEDIATE TRIGGER: UPTREND (Vol: {volume_ratio:.2f}x, Mom: {momentum_score:.2f})")
            return Phase.UPTREND, confidence
        
        elif momentum_direction == "bearish" and candle_direction == "bearish":
            base_confidence = 0.85
            vol_bonus = min(0.1, (volume_ratio - self.config.immediate_volume_spike_threshold) * 0.05)
            mom_bonus = self.config.volume_momentum_alignment_bonus
            confidence = min(0.98, base_confidence + vol_bonus + mom_bonus)
            
            print(f"  IMMEDIATE TRIGGER: DOWNTREND (Vol: {volume_ratio:.2f}x, Mom: {momentum_score:.2f})")
            return Phase.DOWNTREND, confidence
        
        return None, 0.0

    # =========================================================================
    # MAIN ANALYZE METHOD
    # =========================================================================

    def analyze(
        self,
        events: List[Any],
        tf: Optional[str] = None,
        swings_by_tf: Optional[Dict[str, List[Dict[str, Any]]]] = None,
        chart_data_by_tf: Optional[Dict[str, Dict[str, Any]]] = None
    ) -> Dict[str, List[PhaseSegment]]:
        """
        Main analysis method - determines phases from events with Wyckoff enhancement
        """
        if not events:
            if self.config.verbose:
                self.logger.info("No events to analyze")
            
            if swings_by_tf:
                return self._analyze_swings_only(swings_by_tf, tf, chart_data_by_tf)
            
            return self.phases
        
        # Update caches
        if swings_by_tf:
            self.swing_cache.update(swings_by_tf)
        
        if chart_data_by_tf:
            for timeframe, chart_data in chart_data_by_tf.items():
                self.set_candle_data(timeframe, chart_data)
        
        print(f"\n[PHASE_ANALYZER] Analyzing {len(events)} event(s)...")
        
        # Group events by timeframe
        events_by_tf = self._group_events_by_timeframe(events)
        
        # Analyze each timeframe
        for timeframe, tf_events in events_by_tf.items():
            if tf and timeframe != tf:
                continue
            
            tf_swings = self.swing_cache.get(timeframe, [])
            self._analyze_timeframe(timeframe, tf_events, tf_swings)
        
        # Post-process
        self._filter_short_phases()
        
        return self.phases
    
    def _group_events_by_timeframe(self, events: List[Any]) -> Dict[str, List[Any]]:
        """Group events by timeframe"""
        grouped = defaultdict(list)
        for event in events:
            grouped[event.tf].append(event)
        
        for tf in grouped:
            grouped[tf].sort(key=lambda e: e.timestamp)
        
        return dict(grouped)
    
    def _analyze_timeframe(
        self,
        tf: str,
        events: List[Any],
        swings: List[Dict[str, Any]]
    ) -> None:
        """Analyze events for a single timeframe with Wyckoff enhancement"""
        if not events:
            return

        if self.config.verbose:
            self.logger.info(f"[{tf}] Analyzing {len(events)} events with {len(swings)} swings")

        # Calculate metrics
        volume_metrics = self.calculate_volume_metrics(swings, tf)
        momentum_metrics = self.calculate_momentum_metrics(swings, tf)

        # Data sufficiency check
        is_sufficient, missing_requirements = self.check_data_sufficiency(
            tf, events, swings, volume_metrics, momentum_metrics
        )
        
        if not is_sufficient:
            print(f"  [{tf}] INSUFFICIENT DATA: {', '.join(missing_requirements)}")
            print(f"  [{tf}] -> NEUTRAL phase")
            
            current_event = events[-1] if events else None
            if current_event:
                self._update_phase(
                    tf,
                    Phase.NEUTRAL,
                    self.config.neutral_confidence,
                    current_event.timestamp,
                    current_event.new_price,
                    "insufficient_data"
                )
            return

        # ================================================================
        # WYCKOFF ENHANCED RANGE DETECTION
        # ================================================================
        if self.config.use_wyckoff_detection and self.wyckoff_detector:
            current_phase = self.current_phases.get(tf)
            prior_trend = "neutral"
            
            if current_phase:
                if current_phase.phase == Phase.UPTREND:
                    prior_trend = "uptrend"
                elif current_phase.phase == Phase.DOWNTREND:
                    prior_trend = "downtrend"
            
            # Run Wyckoff detection
            candle_data = self.candle_cache.get(tf, {})
            wyckoff_result = self.wyckoff_detector.analyze(
                swings, candle_data, prior_trend, events
            )
            
            self.wyckoff_cache[tf] = wyckoff_result
            
            # Log Wyckoff events if enabled
            if self.config.log_wyckoff_events and wyckoff_result.get("events"):
                print(f"  [{tf}] Wyckoff Events: {[e.get('event') for e in wyckoff_result.get('events', [])]}")
                if wyckoff_result.get("terminal_signals"):
                    print(f"  [{tf}] Terminal Signals: {wyckoff_result['terminal_signals']}")
            
            # Use Wyckoff result if high confidence
            if wyckoff_result.get("confidence", 0) >= self.config.wyckoff_override_threshold:
                if wyckoff_result.get("is_range_starting") and not wyckoff_result.get("is_range_ending"):
                    print(f"  [{tf}] WYCKOFF: Range starting (conf: {wyckoff_result['confidence']:.2%})")
                    print(f"       Context: {wyckoff_result.get('context')}, Phase: {wyckoff_result.get('wyckoff_phase')}")
                    
                    # Force ranging phase with Wyckoff context
                    current_event = events[-1]
                    self._update_phase_with_wyckoff(
                        tf,
                        Phase.RANGING,
                        wyckoff_result["confidence"],
                        current_event.timestamp,
                        current_event.new_price,
                        wyckoff_result
                    )
                    return
                
                elif wyckoff_result.get("is_range_ending"):
                    context = wyckoff_result.get("context", "")
                    if context == RangeContext.ACCUMULATION.value:
                        new_phase = Phase.UPTREND
                        print(f"  [{tf}] WYCKOFF: Accumulation ending -> UPTREND")
                    else:
                        new_phase = Phase.DOWNTREND
                        print(f"  [{tf}] WYCKOFF: Distribution ending -> DOWNTREND")
                    
                    current_event = events[-1]
                    self._update_phase(
                        tf,
                        new_phase,
                        wyckoff_result["confidence"],
                        current_event.timestamp,
                        current_event.new_price,
                        "wyckoff"
                    )
                    return

        # ================================================================
        # STANDARD PHASE DETECTION (with Wyckoff fallback)
        # ================================================================
        
        # Check for immediate volume trigger
        immediate_phase, immediate_confidence = self.check_immediate_volume_trigger(
            tf, volume_metrics, momentum_metrics
        )
        
        if immediate_phase is not None and immediate_confidence >= self.config.confidence_threshold:
            current_event = events[-1]
            self._update_phase(
                tf,
                immediate_phase,
                immediate_confidence,
                current_event.timestamp,
                current_event.new_price,
                "volume_momentum"
            )
            return

        # Process events using sliding window
        scaled_lookback = self.get_scaled_lookback_window(tf)
        
        for i in range(len(events)):
            window_start = max(0, i - scaled_lookback + 1)
            window = events[window_start:i+1]
            current_event = events[i]

            use_swing_fallback = self._should_use_swing_fallback(
                window, current_event.timestamp
            )

            if use_swing_fallback and swings:
                phase_type, confidence = self._classify_phase_from_swings(
                    swings, current_event.timestamp, tf, volume_metrics, momentum_metrics
                )
                detection_method = "swings"
            else:
                phase_type, confidence = self._classify_phase_from_events(
                    window, tf, volume_metrics, momentum_metrics
                )
                detection_method = "events"

            origin_price = getattr(current_event, 'broken_price', None)
            
            self._update_phase(
                tf,
                phase_type,
                confidence,
                current_event.timestamp,
                current_event.new_price,
                detection_method,
                event_type=getattr(current_event, 'type', None),
                event_direction=getattr(current_event, 'direction', None),
                origin_price=origin_price
            )

    def _should_use_swing_fallback(
        self,
        event_window: List[Any],
        current_timestamp: int
    ) -> bool:
        """Determine if we should use swing fallback"""
        if len(event_window) < self.config.min_events_for_primary:
            return True
        
        if event_window:
            most_recent_event_ts = max(e.timestamp for e in event_window)
            time_since_last_event = current_timestamp - most_recent_event_ts
            
            if time_since_last_event > self.config.event_recency_window:
                return True
        
        return False

    def _calculate_weighted_counts(
        self,
        window: List[Any]
    ) -> Tuple[float, float, float, float, float]:
        """
        Calculate weighted counts for events, giving more weight to recent events.
        
        This helps phases transition faster when new events contradict old ones.
        
        Args:
            window: List of events (oldest first)
            
        Returns:
            Tuple of (bullish_weighted, bearish_weighted, bos_weighted, choch_weighted, total_weight)
        """
        n = len(window)
        half_window = self.config.recency_half_window
        weight_factor = self.config.recency_weight_factor
        
        bullish_weighted = 0.0
        bearish_weighted = 0.0
        bos_weighted = 0.0
        choch_weighted = 0.0
        total_weight = 0.0
        
        for i, event in enumerate(window):
            # Calculate weight: recent events (last half_window) get full weight
            # Older events get decayed weight
            position_from_end = n - 1 - i
            
            if position_from_end < half_window:
                weight = weight_factor
            else:
                # Exponential decay for older events
                decay = (position_from_end - half_window) / half_window
                weight = weight_factor * (0.5 ** decay)
            
            total_weight += weight
            
            if event.direction == "bullish":
                bullish_weighted += weight
            elif event.direction == "bearish":
                bearish_weighted += weight
            
            if event.type == "BOS":
                bos_weighted += weight
            elif event.type == "CHoCH":
                choch_weighted += weight
        
        return bullish_weighted, bearish_weighted, bos_weighted, choch_weighted, total_weight

    def _check_fast_ranging_exit(
        self,
        window: List[Any],
        tf: str
    ) -> Tuple[Optional[Phase], float]:
        """
        Check if we should exit ranging phase quickly based on recent BOS events.
        
        When in a range, consecutive BOS in one direction indicates a breakout.
        This allows faster transition from RANGING to UPTREND/DOWNTREND.
        
        Args:
            window: Recent events (oldest first)
            tf: Timeframe
            
        Returns:
            Tuple of (exit_phase, confidence) or (None, 0.0) if no exit
        """
        if len(window) < self.config.ranging_exit_window:
            return None, 0.0
        
        # Look at the most recent events
        recent = window[-self.config.ranging_exit_window:]
        
        # Count consecutive BOS in the same direction
        bullish_bos = sum(1 for e in recent if e.type == "BOS" and e.direction == "bullish")
        bearish_bos = sum(1 for e in recent if e.type == "BOS" and e.direction == "bearish")
        
        threshold = self.config.ranging_exit_bos_threshold
        
        # Check for strong breakout signal
        if bullish_bos >= threshold and bullish_bos > bearish_bos:
            confidence = min(0.85, 0.6 + (bullish_bos - threshold) * 0.1)
            if self.config.verbose:
                print(f"  [{tf}] FAST EXIT: {bullish_bos} bullish BOS -> UPTREND")
            return Phase.UPTREND, confidence
        
        if bearish_bos >= threshold and bearish_bos > bullish_bos:
            confidence = min(0.85, 0.6 + (bearish_bos - threshold) * 0.1)
            if self.config.verbose:
                print(f"  [{tf}] FAST EXIT: {bearish_bos} bearish BOS -> DOWNTREND")
            return Phase.DOWNTREND, confidence
        
        return None, 0.0

    def _classify_phase_from_events(
        self,
        window: List[Any],
        tf: str,
        volume_metrics: Dict[str, Any],
        momentum_metrics: Dict[str, Any]
    ) -> Tuple[Phase, float]:
        """PRIMARY: Classify phase based on BOS/CHoCH events"""
        if not window:
            return Phase.NEUTRAL, 0.0

        current_phase = self.current_phases.get(tf)
        is_currently_ranging = current_phase and current_phase.phase == Phase.RANGING
        
        if is_currently_ranging and self.config.fast_transition_from_ranging:
            fast_exit_phase, fast_exit_conf = self._check_fast_ranging_exit(window, tf)
            if fast_exit_phase is not None:
                return fast_exit_phase, fast_exit_conf

        # Calculate ratios
        if self.config.use_recency_weighting and len(window) > self.config.recency_half_window:
            bullish_weighted, bearish_weighted, bos_weighted, choch_weighted, total_weight = \
                self._calculate_weighted_counts(window)
            
            bos_ratio = bos_weighted / total_weight if total_weight > 0 else 0
            choch_ratio = choch_weighted / total_weight if total_weight > 0 else 0
            bullish_ratio = bullish_weighted / total_weight if total_weight > 0 else 0
            bearish_ratio = bearish_weighted / total_weight if total_weight > 0 else 0
            
            total = len(window)
            bos_count = sum(1 for e in window if e.type == "BOS")
            choch_count = sum(1 for e in window if e.type == "CHoCH")
            bullish_count = sum(1 for e in window if e.direction == "bullish")
            bearish_count = sum(1 for e in window if e.direction == "bearish")
        else:
            total = len(window)
            bos_count = sum(1 for e in window if e.type == "BOS")
            choch_count = sum(1 for e in window if e.type == "CHoCH")
            bullish_count = sum(1 for e in window if e.direction == "bullish")
            bearish_count = sum(1 for e in window if e.direction == "bearish")

            bos_ratio = bos_count / total
            choch_ratio = choch_count / total
            bullish_ratio = bullish_count / total
            bearish_ratio = bearish_count / total

        # Extract metrics
        volume_ratio = volume_metrics.get("volume_ratio", 1.0)
        has_volume_spike = volume_metrics.get("has_spike", False)
        momentum_score = momentum_metrics.get("momentum_score", 0.5)
        momentum_direction = momentum_metrics.get("momentum_direction", "neutral")

        candle_analysis = self.detect_momentum_candles(tf)
        candle_direction = candle_analysis.get("dominant_direction", "neutral")
        has_momentum_candles = candle_analysis.get("has_momentum_confirmation", False)

        print(f"  Window: {total} | BOS: {bos_count} | CHoCH: {choch_count} | "
              f"Bull: {bullish_count} | Bear: {bearish_count}")

        # Current phase checks
        was_uptrend = current_phase and current_phase.phase == Phase.UPTREND
        was_downtrend = current_phase and current_phase.phase == Phase.DOWNTREND
        was_neutral = current_phase and current_phase.phase == Phase.NEUTRAL
        was_ranging = current_phase and current_phase.phase == Phase.RANGING
        
        bearish_choch = sum(1 for e in window if e.type == "CHoCH" and e.direction == "bearish")
        bullish_choch = sum(1 for e in window if e.type == "CHoCH" and e.direction == "bullish")
        bullish_bos = sum(1 for e in window if e.type == "BOS" and e.direction == "bullish")
        bearish_bos = sum(1 for e in window if e.type == "BOS" and e.direction == "bearish")
        
        scaled_decision_events = self.get_scaled_neutral_decision_events(tf)
        recent_n = min(scaled_decision_events, len(window))
        recent_events = window[-recent_n:] if recent_n > 0 else []
        recent_bullish_bos = sum(1 for e in recent_events if e.type == "BOS" and e.direction == "bullish")
        recent_bearish_bos = sum(1 for e in recent_events if e.type == "BOS" and e.direction == "bearish")
        recent_choch = sum(1 for e in recent_events if e.type == "CHoCH")
        
        range_balance = self.config.range_balance_threshold
        is_balanced = abs(bullish_ratio - bearish_ratio) < range_balance

        # ================================================================
        # NEUTRAL TRANSITION LOGIC
        # ================================================================
        if self.config.use_neutral_transition:
            # CASE 1: UPTREND -> CHoCH -> NEUTRAL
            if was_uptrend:
                if bearish_choch > 0:
                    self.neutral_event_count[tf] = 0
                    print(f"  -> NEUTRAL [UPTREND_CHOCH]")
                    return Phase.NEUTRAL, 0.60
                
                if bullish_ratio >= self.config.uptrend_bos_ratio:
                    confidence = min(1.0, bullish_ratio + (bos_ratio * 0.2))
                    print(f"  -> UPTREND [CONTINUING]")
                    return Phase.UPTREND, confidence
            
            # CASE 2: DOWNTREND -> CHoCH -> NEUTRAL
            if was_downtrend:
                if bullish_choch > 0:
                    self.neutral_event_count[tf] = 0
                    print(f"  -> NEUTRAL [DOWNTREND_CHOCH]")
                    return Phase.NEUTRAL, 0.60
                
                if bearish_ratio >= self.config.downtrend_bos_ratio:
                    confidence = min(1.0, bearish_ratio + (bos_ratio * 0.2))
                    print(f"  -> DOWNTREND [CONTINUING]")
                    return Phase.DOWNTREND, confidence
            
            # CASE 3: NEUTRAL -> decide TREND or RANGING
            if was_neutral:
                scaled_confirm_bos = self.get_scaled_neutral_confirmation_bos(tf)
                scaled_max_events = self.get_scaled_neutral_max_events(tf)
                
                neutral_events = self.neutral_event_count.get(tf, 0) + 1
                self.neutral_event_count[tf] = neutral_events
                
                if recent_bullish_bos >= scaled_confirm_bos and recent_bearish_bos == 0:
                    self.neutral_event_count[tf] = 0
                    print(f"  -> UPTREND [NEUTRAL_CONFIRMED]")
                    return Phase.UPTREND, min(1.0, 0.70 + recent_bullish_bos * 0.1)
                
                if recent_bearish_bos >= scaled_confirm_bos and recent_bullish_bos == 0:
                    self.neutral_event_count[tf] = 0
                    print(f"  -> DOWNTREND [NEUTRAL_CONFIRMED]")
                    return Phase.DOWNTREND, min(1.0, 0.70 + recent_bearish_bos * 0.1)
                
                if recent_choch >= self.config.neutral_to_range_choch or is_balanced:
                    self.neutral_event_count[tf] = 0
                    print(f"  -> RANGING [NEUTRAL_TO_RANGE]")
                    return Phase.RANGING, min(1.0, 0.65 + choch_ratio * 0.2)
                
                if neutral_events >= scaled_max_events:
                    self.neutral_event_count[tf] = 0
                    if bullish_ratio > bearish_ratio:
                        print(f"  -> UPTREND [NEUTRAL_EXPIRED]")
                        return Phase.UPTREND, 0.55 + bullish_ratio * 0.2
                    elif bearish_ratio > bullish_ratio:
                        print(f"  -> DOWNTREND [NEUTRAL_EXPIRED]")
                        return Phase.DOWNTREND, 0.55 + bearish_ratio * 0.2
                    else:
                        print(f"  -> RANGING [NEUTRAL_EXPIRED]")
                        return Phase.RANGING, 0.60
                
                print(f"  -> NEUTRAL [DECIDING]")
                return Phase.NEUTRAL, 0.55
            
            # CASE 4: RANGING -> check for breakout
            if was_ranging:
                if self.config.range_breakout_to_neutral:
                    if recent_bullish_bos >= 2 and recent_bearish_bos == 0:
                        self.neutral_event_count[tf] = 0
                        confidence = 0.60
                        print(f"  -> NEUTRAL [RANGE_BREAKOUT_PENDING - bullish]")
                        return Phase.NEUTRAL, confidence
                    
                    if recent_bearish_bos >= 2 and recent_bullish_bos == 0:
                        self.neutral_event_count[tf] = 0
                        confidence = 0.60
                        print(f"  -> NEUTRAL [RANGE_BREAKOUT_PENDING - bearish]")
                        return Phase.NEUTRAL, confidence
                
                if is_balanced or choch_ratio >= self.config.ranging_choch_threshold:
                    confidence = 0.65 + (0.1 if is_balanced else 0)
                    print(f"  -> RANGING [CONTINUING]")
                    return Phase.RANGING, confidence

        # ================================================================
        # FALLBACK: Standard detection
        # ================================================================

        # UPTREND
        if bullish_ratio >= self.config.uptrend_bos_ratio and bullish_ratio > bearish_ratio:
            confidence = min(1.0, bullish_ratio + (bos_ratio * 0.2))
            if has_volume_spike and has_momentum_candles and candle_direction == "bullish":
                confidence = min(1.0, confidence + self.config.volume_momentum_alignment_bonus)
            print(f"  -> UPTREND (conf: {confidence:.2%})")
            return Phase.UPTREND, confidence

        # DOWNTREND
        if bearish_ratio >= self.config.downtrend_bos_ratio and bearish_ratio > bullish_ratio:
            confidence = min(1.0, bearish_ratio + (bos_ratio * 0.2))
            if has_volume_spike and has_momentum_candles and candle_direction == "bearish":
                confidence = min(1.0, confidence + self.config.volume_momentum_alignment_bonus)
            print(f"  -> DOWNTREND (conf: {confidence:.2%})")
            return Phase.DOWNTREND, confidence

        # RANGING
        has_high_reversals = choch_ratio >= self.config.ranging_choch_threshold
        
        if has_high_reversals or is_balanced:
            confidence = min(1.0, 0.55 + choch_ratio + (0.1 if is_balanced else 0))
            print(f"  -> RANGING (conf: {confidence:.2%})")
            return Phase.RANGING, confidence

        # Exhaustion detection
        if self.config.detect_exhaustion:
            exhaustion_detected, exhaustion_type = self._detect_trend_exhaustion(
                window, bullish_ratio, bearish_ratio, volume_metrics, momentum_metrics
            )
            if exhaustion_detected:
                confidence = 0.7
                print(f"  -> RANGING [EXHAUSTION: {exhaustion_type}]")
                return Phase.RANGING, confidence

        # Weak directional bias
        if bullish_ratio > bearish_ratio:
            confidence = 0.55 + (bullish_ratio * 0.2)
            print(f"  -> UPTREND [WEAK_BIAS]")
            return Phase.UPTREND, confidence
        elif bearish_ratio > bullish_ratio:
            confidence = 0.55 + (bearish_ratio * 0.2)
            print(f"  -> DOWNTREND [WEAK_BIAS]")
            return Phase.DOWNTREND, confidence

        return Phase.NEUTRAL, 0.5

    def _detect_trend_exhaustion(
        self,
        window: List[Any],
        bullish_ratio: float,
        bearish_ratio: float,
        volume_metrics: Dict[str, Any],
        momentum_metrics: Dict[str, Any]
    ) -> Tuple[bool, str]:
        """Detect if current trend is exhausted"""
        if len(window) < self.config.exhaustion_no_new_event_periods:
            return False, ""

        if bullish_ratio > bearish_ratio and bullish_ratio >= 0.5:
            trend_direction = "bullish"
        elif bearish_ratio > bullish_ratio and bearish_ratio >= 0.5:
            trend_direction = "bearish"
        else:
            return False, ""

        recent_events = window[-self.config.exhaustion_no_new_event_periods:]
        if trend_direction == "bullish":
            recent_bullish_bos = sum(1 for e in recent_events if e.type == "BOS" and e.direction == "bullish")
            no_new_events = recent_bullish_bos == 0
        else:
            recent_bearish_bos = sum(1 for e in recent_events if e.type == "BOS" and e.direction == "bearish")
            no_new_events = recent_bearish_bos == 0

        momentum_score = momentum_metrics.get("momentum_score", 0.5)
        momentum_direction = momentum_metrics.get("momentum_direction", "neutral")
        volume_ratio = volume_metrics.get("volume_ratio", 1.0)

        exhaustion_reasons = []

        if no_new_events:
            exhaustion_reasons.append("NO_NEW_BOS")

        if momentum_score < self.config.exhaustion_momentum_threshold:
            exhaustion_reasons.append("LOW_MOMENTUM")
        elif trend_direction == "bullish" and momentum_direction == "bearish":
            exhaustion_reasons.append("MOMENTUM_DIVERGENCE")
        elif trend_direction == "bearish" and momentum_direction == "bullish":
            exhaustion_reasons.append("MOMENTUM_DIVERGENCE")

        if volume_ratio < self.config.exhaustion_volume_drop_threshold:
            exhaustion_reasons.append("VOLUME_DROP")

        is_exhausted = len(exhaustion_reasons) >= 2

        return is_exhausted, "+".join(exhaustion_reasons) if is_exhausted else ""

    def _classify_phase_from_swings(
        self,
        swings: List[Dict[str, Any]],
        current_timestamp: int,
        tf: str,
        volume_metrics: Dict[str, Any],
        momentum_metrics: Dict[str, Any]
    ) -> Tuple[Phase, float]:
        """FALLBACK: Classify phase based on swing structure"""
        if not swings:
            return Phase.NEUTRAL, 0.0

        recent_swings = sorted(swings, key=lambda s: s.get("timestamp", 0))
        recent_swings = recent_swings[-self.config.swing_lookback_window:]

        if len(recent_swings) < 3:
            return Phase.NEUTRAL, 0.3

        hh_count = sum(1 for s in recent_swings if s.get("structure") == "HH")
        hl_count = sum(1 for s in recent_swings if s.get("structure") == "HL")
        ll_count = sum(1 for s in recent_swings if s.get("structure") == "LL")
        lh_count = sum(1 for s in recent_swings if s.get("structure") == "LH")

        total = len(recent_swings)
        bullish_ratio = (hh_count + hl_count) / total if total > 0 else 0
        bearish_ratio = (ll_count + lh_count) / total if total > 0 else 0

        volume_ratio = volume_metrics.get("volume_ratio", 1.0)
        has_volume_spike = volume_metrics.get("has_spike", False)
        momentum_direction = momentum_metrics.get("momentum_direction", "neutral")

        candle_analysis = self.detect_momentum_candles(tf)
        candle_direction = candle_analysis.get("dominant_direction", "neutral")
        has_momentum_candles = candle_analysis.get("has_momentum_confirmation", False)

        # UPTREND
        if bullish_ratio >= self.config.swing_uptrend_ratio:
            confidence = min(0.8, bullish_ratio)
            if has_volume_spike and momentum_direction == "bullish":
                confidence = min(0.9, confidence + self.config.volume_momentum_alignment_bonus)
            print(f"  -> UPTREND (swings)")
            return Phase.UPTREND, confidence

        # DOWNTREND
        if bearish_ratio >= self.config.swing_downtrend_ratio:
            confidence = min(0.8, bearish_ratio)
            if has_volume_spike and momentum_direction == "bearish":
                confidence = min(0.9, confidence + self.config.volume_momentum_alignment_bonus)
            print(f"  -> DOWNTREND (swings)")
            return Phase.DOWNTREND, confidence

        # High volume + momentum
        if volume_ratio >= self.config.high_volume_threshold and has_momentum_candles:
            if candle_direction == "bullish" and bullish_ratio > bearish_ratio:
                confidence = 0.65
                print(f"  -> UPTREND (swings) [HIGH_VOL + MOM]")
                return Phase.UPTREND, confidence
            
            elif candle_direction == "bearish" and bearish_ratio > bullish_ratio:
                confidence = 0.65
                print(f"  -> DOWNTREND (swings) [HIGH_VOL + MOM]")
                return Phase.DOWNTREND, confidence

        # RANGING
        range_balance = self.config.range_balance_threshold
        is_balanced = abs(bullish_ratio - bearish_ratio) < range_balance
        has_mixed_signals = (hh_count > 0 and ll_count > 0) or (hl_count > 0 and lh_count > 0)
        
        if is_balanced or has_mixed_signals:
            confidence = 0.60 + (0.1 if has_mixed_signals else 0)
            print(f"  -> RANGING (swings)")
            return Phase.RANGING, confidence
        
        # Directional bias
        if bullish_ratio > bearish_ratio:
            confidence = 0.55 + (bullish_ratio * 0.2)
            return Phase.UPTREND, confidence
        elif bearish_ratio > bullish_ratio:
            confidence = 0.55 + (bearish_ratio * 0.2)
            return Phase.DOWNTREND, confidence

        return Phase.RANGING, 0.5

    # =========================================================================
    # PHASE UPDATE METHODS
    # =========================================================================

    def _update_phase_with_wyckoff(
        self,
        tf: str,
        new_phase: Phase,
        confidence: float,
        timestamp: int,
        price: float,
        wyckoff_result: Dict[str, Any]
    ) -> None:
        """Update phase with Wyckoff context data"""
        current = self.current_phases.get(tf)
        
        if current is not None:
            current.end_timestamp = timestamp
        
        segment = PhaseSegment(
            phase=new_phase,
            tf=tf,
            start_timestamp=timestamp,
            confidence=confidence,
            highest_price=price,
            lowest_price=price,
            origin_high=wyckoff_result.get("resistance_price", price),
            origin_low=wyckoff_result.get("support_price", price),
            detection_method="wyckoff",
            range_context=wyckoff_result.get("context"),
            wyckoff_phase=wyckoff_result.get("wyckoff_phase"),
            wyckoff_events=wyckoff_result.get("events", [])
        )
        
        self.current_phases[tf] = segment
        self.phases[tf].append(segment)
        
        print(f"  [{tf}] Started {new_phase.value} phase with Wyckoff context: {wyckoff_result.get('context')}")

    def _update_phase(
        self,
        tf: str,
        new_phase: Phase,
        confidence: float,
        timestamp: int,
        price: float,
        detection_method: str = "events",
        event_type: Optional[str] = None,
        event_direction: Optional[str] = None,
        origin_price: Optional[float] = None
    ) -> None:
        """Update phase state when phase changes"""
        current = self.current_phases.get(tf)
        
        # Start new phase if none exists
        if current is None:
            if confidence >= self.config.confidence_threshold:
                if new_phase == Phase.UPTREND:
                    origin_low_val = origin_price if origin_price is not None else price
                    origin_high_val = price
                elif new_phase == Phase.DOWNTREND:
                    origin_high_val = price
                    origin_low_val = origin_price if origin_price is not None else price
                else:
                    origin_high_val = price
                    origin_low_val = price
                
                segment = PhaseSegment(
                    phase=new_phase,
                    tf=tf,
                    start_timestamp=timestamp,
                    confidence=confidence,
                    highest_price=price,
                    lowest_price=price,
                    origin_high=origin_high_val,
                    origin_low=origin_low_val,
                    detection_method=detection_method,
                    bos_count=1 if event_type == "BOS" else 0,
                    choch_count=1 if event_type == "CHoCH" else 0,
                    bullish_events=1 if event_direction == "bullish" else 0,
                    bearish_events=1 if event_direction == "bearish" else 0
                )
                self.current_phases[tf] = segment
                self.phases[tf].append(segment)
                
                print(f"  [{tf}] Started {new_phase.value} phase @ {timestamp}")
            return
        
        # Update event counts
        if event_type == "BOS":
            current.bos_count += 1
        elif event_type == "CHoCH":
            current.choch_count += 1
        if event_direction == "bullish":
            current.bullish_events += 1
        elif event_direction == "bearish":
            current.bearish_events += 1
        
        # Capture range bounds before update
        range_high_before = current.highest_price
        range_low_before = current.lowest_price
        
        # Update price range
        if price is not None:
            if current.highest_price is None or price > current.highest_price:
                current.highest_price = price
            if current.lowest_price is None or price < current.lowest_price:
                current.lowest_price = price

        # Origin invalidation check
        origin_invalidated = False
        if price is not None:
            if current.phase == Phase.UPTREND and current.origin_low is not None:
                if price < current.origin_low:
                    origin_invalidated = True
                    print(f"  [{tf}] [INVALIDATION] UPTREND invalid: price {price:.2f} < origin {current.origin_low:.2f}")

            elif current.phase == Phase.DOWNTREND and current.origin_high is not None:
                if price > current.origin_high:
                    origin_invalidated = True
                    print(f"  [{tf}] [INVALIDATION] DOWNTREND invalid: price {price:.2f} > origin {current.origin_high:.2f}")

        # Handle NEUTRAL absorption
        if current.phase == Phase.NEUTRAL and new_phase in (Phase.UPTREND, Phase.DOWNTREND, Phase.RANGING):
            if confidence >= self.config.confidence_threshold:
                neutral_start = current.start_timestamp
                neutral_high = current.highest_price
                neutral_low = current.lowest_price
                
                if self.phases[tf] and self.phases[tf][-1] == current:
                    self.phases[tf].pop()
                
                if new_phase == Phase.UPTREND:
                    origin_low_val = origin_price if origin_price is not None else neutral_low
                    origin_high_val = neutral_high
                elif new_phase == Phase.DOWNTREND:
                    origin_high_val = neutral_high if neutral_high is not None else price
                    origin_low_val = neutral_low
                else:
                    origin_high_val = neutral_high
                    origin_low_val = neutral_low
                
                segment = PhaseSegment(
                    phase=new_phase,
                    tf=tf,
                    start_timestamp=neutral_start,
                    confidence=confidence,
                    highest_price=max(neutral_high, price) if neutral_high and price else (neutral_high or price),
                    lowest_price=min(neutral_low, price) if neutral_low and price else (neutral_low or price),
                    origin_high=origin_high_val,
                    origin_low=origin_low_val,
                    detection_method=detection_method,
                    bos_count=current.bos_count + (1 if event_type == "BOS" else 0),
                    choch_count=current.choch_count + (1 if event_type == "CHoCH" else 0),
                    bullish_events=current.bullish_events + (1 if event_direction == "bullish" else 0),
                    bearish_events=current.bearish_events + (1 if event_direction == "bearish" else 0)
                )
                self.current_phases[tf] = segment
                self.phases[tf].append(segment)
                
                self.neutral_event_count[tf] = 0
                print(f"  [{tf}] [NEUTRAL_ABSORBED] -> {new_phase.value}")
                return

        # Check if phase changed
        if new_phase != current.phase and confidence >= self.config.confidence_threshold:
            start_ts_sec = current.start_timestamp // 1000 if current.start_timestamp > 1e12 else current.start_timestamp
            ts_sec = timestamp // 1000 if timestamp > 1e12 else timestamp
            duration = ts_sec - start_ts_sec
            total_events = current.bos_count + current.choch_count
            
            min_duration = self.get_min_phase_duration_for_tf(tf)
            
            min_events_met = total_events >= self.config.min_phase_events
            min_duration_met = duration >= min_duration
            
            # Range breakout validation
            range_breakout_valid = True
            
            if current.phase == Phase.RANGING and new_phase in (Phase.UPTREND, Phase.DOWNTREND):
                range_high = range_high_before
                range_low = range_low_before
                
                if price is not None and range_high is not None and range_low is not None:
                    if new_phase == Phase.UPTREND:
                        range_breakout_valid = price > range_high
                        if range_breakout_valid:
                            print(f"  [{tf}] Range BREAKOUT: {price:.2f} > {range_high:.2f}")
                    elif new_phase == Phase.DOWNTREND:
                        range_breakout_valid = price < range_low
                        if range_breakout_valid:
                            print(f"  [{tf}] Range BREAKDOWN: {price:.2f} < {range_low:.2f}")
            
            if min_duration_met and min_events_met and range_breakout_valid:
                current.end_timestamp = timestamp

                print(f"  [{tf}] Phase: {current.phase.value} -> {new_phase.value}")

                if new_phase == Phase.UPTREND:
                    origin_low_val = origin_price if origin_price is not None else price
                    origin_high_val = price
                elif new_phase == Phase.DOWNTREND:
                    origin_high_val = price
                    origin_low_val = origin_price if origin_price is not None else price
                else:
                    origin_high_val = price
                    origin_low_val = price

                segment = PhaseSegment(
                    phase=new_phase,
                    tf=tf,
                    start_timestamp=timestamp,
                    confidence=confidence,
                    highest_price=price,
                    lowest_price=price,
                    origin_high=origin_high_val,
                    origin_low=origin_low_val,
                    detection_method=detection_method,
                    bos_count=1 if event_type == "BOS" else 0,
                    choch_count=1 if event_type == "CHoCH" else 0,
                    bullish_events=1 if event_direction == "bullish" else 0,
                    bearish_events=1 if event_direction == "bearish" else 0
                )
                self.current_phases[tf] = segment
                self.phases[tf].append(segment)
            else:
                current.confidence = max(current.confidence, confidence)

    # =========================================================================
    # POST-PROCESSING AND UTILITIES
    # =========================================================================

    def _filter_short_phases(self) -> None:
        """Post-process phases: merge and filter short phases"""
        for tf in list(self.phases.keys()):
            phases = self.phases[tf]
            if len(phases) <= 1:
                continue

            # Merge consecutive same-type phases
            merged_phases = self._merge_consecutive_same_phases(phases, tf)

            # Filter short phases
            min_duration = self.get_min_phase_duration_for_tf(tf)
            filtered_phases = []

            for phase in merged_phases:
                if phase.end_timestamp is None:
                    filtered_phases.append(phase)
                    continue

                start_sec = phase.start_timestamp // 1000 if phase.start_timestamp > 1e12 else phase.start_timestamp
                end_sec = phase.end_timestamp // 1000 if phase.end_timestamp > 1e12 else phase.end_timestamp
                duration = end_sec - start_sec

                if duration >= min_duration:
                    filtered_phases.append(phase)
                else:
                    if filtered_phases:
                        prev_phase = filtered_phases[-1]
                        prev_phase.end_timestamp = phase.end_timestamp
                        prev_phase.bos_count += phase.bos_count
                        prev_phase.choch_count += phase.choch_count
                        prev_phase.bullish_events += phase.bullish_events
                        prev_phase.bearish_events += phase.bearish_events

                        if phase.highest_price is not None:
                            if prev_phase.highest_price is None:
                                prev_phase.highest_price = phase.highest_price
                            else:
                                prev_phase.highest_price = max(prev_phase.highest_price, phase.highest_price)

                        if phase.lowest_price is not None:
                            if prev_phase.lowest_price is None:
                                prev_phase.lowest_price = phase.lowest_price
                            else:
                                prev_phase.lowest_price = min(prev_phase.lowest_price, phase.lowest_price)

            # Final merge pass
            final_phases = self._merge_consecutive_same_phases(filtered_phases, tf)
            
            self.phases[tf] = final_phases

            if tf in self.current_phases:
                if final_phases and final_phases[-1].end_timestamp is None:
                    self.current_phases[tf] = final_phases[-1]
            
            self._recalculate_phase_price_bounds(tf, final_phases)

    def _merge_consecutive_same_phases(
        self,
        phases: List[PhaseSegment],
        tf: str
    ) -> List[PhaseSegment]:
        """Merge consecutive phases of the same type"""
        if not phases:
            return []

        merged = []
        current_merge = phases[0]

        for next_phase in phases[1:]:
            if next_phase.phase == current_merge.phase:
                # Merge
                current_merge.end_timestamp = next_phase.end_timestamp
                current_merge.bos_count += next_phase.bos_count
                current_merge.choch_count += next_phase.choch_count
                current_merge.bullish_events += next_phase.bullish_events
                current_merge.bearish_events += next_phase.bearish_events

                if next_phase.highest_price is not None:
                    if current_merge.highest_price is None:
                        current_merge.highest_price = next_phase.highest_price
                    else:
                        current_merge.highest_price = max(current_merge.highest_price, next_phase.highest_price)

                if next_phase.lowest_price is not None:
                    if current_merge.lowest_price is None:
                        current_merge.lowest_price = next_phase.lowest_price
                    else:
                        current_merge.lowest_price = min(current_merge.lowest_price, next_phase.lowest_price)

                current_merge.confidence = max(current_merge.confidence, next_phase.confidence)
            else:
                merged.append(current_merge)
                current_merge = next_phase

        merged.append(current_merge)
        return merged

    def _recalculate_phase_price_bounds(self, tf: str, phases: List[PhaseSegment]) -> None:
        """Recalculate price bounds from candle data"""
        if not phases:
            return
        
        chart_data = self.candle_cache.get(tf, {})
        if not chart_data:
            return
        
        highs = chart_data.get("high", [])
        lows = chart_data.get("low", [])
        timestamps = chart_data.get("x", [])
        
        if not highs or not lows or not timestamps:
            return
        
        def normalize_ts(ts):
            if isinstance(ts, str):
                try:
                    dt = datetime.fromisoformat(ts.replace('Z', '+00:00'))
                    return int(dt.timestamp() * 1000)
                except:
                    return int(ts) if str(ts).isdigit() else 0
            elif isinstance(ts, (int, float)):
                return int(ts) if ts > 1e12 else int(ts * 1000)
            return 0
        
        for phase in phases:
            start_ts = phase.start_timestamp
            end_ts = phase.end_timestamp
            
            phase_highs = []
            phase_lows = []
            
            for i, ts in enumerate(timestamps):
                candle_ts = normalize_ts(ts)
                
                if candle_ts < start_ts:
                    continue
                if end_ts is not None and candle_ts > end_ts:
                    continue
                
                if i < len(highs) and i < len(lows):
                    h = highs[i]
                    l = lows[i]
                    if isinstance(h, (int, float)) and h > 0:
                        phase_highs.append(h)
                    if isinstance(l, (int, float)) and l > 0:
                        phase_lows.append(l)
            
            if phase_highs:
                phase.highest_price = max(phase_highs)
            if phase_lows:
                phase.lowest_price = min(phase_lows)

    def _analyze_swings_only(
        self,
        swings_by_tf: Dict[str, List[Dict[str, Any]]],
        tf_filter: Optional[str] = None,
        chart_data_by_tf: Optional[Dict[str, Dict[str, Any]]] = None
    ) -> Dict[str, List[PhaseSegment]]:
        """Emergency fallback: Analyze using only swings"""
        print(f"\n[PHASE_ANALYZER] No events - using SWING-ONLY analysis")

        if chart_data_by_tf:
            for tf, chart_data in chart_data_by_tf.items():
                self.set_candle_data(tf, chart_data)

        for tf, swings in swings_by_tf.items():
            if tf_filter and tf != tf_filter:
                continue

            if not swings:
                continue

            sorted_swings = sorted(swings, key=lambda s: _normalize_timestamp(s.get("timestamp", 0)))
            if not sorted_swings:
                continue

            chart_data = self.candle_cache.get(tf) or (chart_data_by_tf.get(tf) if chart_data_by_tf else None)
            raw_chart_start = chart_data.get("x", [None])[0] if chart_data else None
            
            if raw_chart_start is None:
                chart_start_ts = _normalize_timestamp(sorted_swings[0].get("timestamp", 0))
            elif isinstance(raw_chart_start, str):
                try:
                    dt = datetime.fromisoformat(raw_chart_start.replace('Z', '+00:00'))
                    chart_start_ts = int(dt.timestamp() * 1000)
                except:
                    chart_start_ts = _normalize_timestamp(sorted_swings[0].get("timestamp", 0))
            elif isinstance(raw_chart_start, (int, float)):
                chart_start_ts = int(raw_chart_start) if raw_chart_start > 1e12 else int(raw_chart_start * 1000)
            else:
                chart_start_ts = _normalize_timestamp(sorted_swings[0].get("timestamp", 0))
                
            current_timestamp = _normalize_timestamp(sorted_swings[-1].get("timestamp", 0))

            volume_metrics = self.calculate_volume_metrics(swings, tf)
            momentum_metrics = self.calculate_momentum_metrics(swings, tf)

            is_sufficient, missing = self.check_data_sufficiency(tf, [], swings, volume_metrics, momentum_metrics)
            
            if not is_sufficient:
                print(f"  [{tf}] INSUFFICIENT DATA (swings-only): {', '.join(missing)}")
                
                phase_high, phase_low = self._get_price_bounds_from_candles(tf)
                if phase_high is None or phase_low is None:
                    phase_high, phase_low = self._get_price_bounds_from_swings(sorted_swings)
                
                segment = PhaseSegment(
                    phase=Phase.NEUTRAL,
                    tf=tf,
                    start_timestamp=chart_start_ts,
                    end_timestamp=None,
                    confidence=self.config.neutral_confidence,
                    highest_price=phase_high,
                    lowest_price=phase_low,
                    detection_method="insufficient_data"
                )
                self.phases[tf].append(segment)
                self.current_phases[tf] = segment
                continue

            # Classify phase from swings
            phase_type, confidence = self._classify_phase_from_swings(
                sorted_swings, current_timestamp, tf, volume_metrics, momentum_metrics
            )
            
            phase_high, phase_low = self._get_price_bounds_from_candles(tf)
            if phase_high is None or phase_low is None:
                phase_high, phase_low = self._get_price_bounds_from_swings(sorted_swings)
            
            segment = PhaseSegment(
                phase=phase_type,
                tf=tf,
                start_timestamp=chart_start_ts,
                end_timestamp=None,
                confidence=confidence,
                highest_price=phase_high,
                lowest_price=phase_low,
                detection_method="swings"
            )
            
            self.phases[tf].append(segment)
            self.current_phases[tf] = segment

        return self.phases

    # =========================================================================
    # PUBLIC API
    # =========================================================================

    def get_current_phase(self, tf: str) -> Optional[PhaseSegment]:
        """Get the current active phase for a timeframe"""
        return self.current_phases.get(tf)
    
    def get_wyckoff_analysis(self, tf: str) -> Optional[Dict[str, Any]]:
        """Get the Wyckoff analysis for a timeframe"""
        return self.wyckoff_cache.get(tf)
    
    def get_phases(
        self,
        tf: Optional[str] = None,
        phase_type: Optional[Phase] = None,
        active_only: bool = False
    ) -> List[PhaseSegment]:
        """Get phase segments with optional filtering"""
        if tf:
            phases = self.phases.get(tf, [])
        else:
            phases = []
            for tf_phases in self.phases.values():
                phases.extend(tf_phases)
        
        if phase_type:
            phases = [p for p in phases if p.phase == phase_type]
        
        if active_only:
            phases = [p for p in phases if p.is_active]
        
        return phases
    
    def export_phases(
        self,
        filepath: str = "market_phases.json",
        tf: Optional[str] = None
    ) -> None:
        """Export phases to JSON file"""
        phases = self.get_phases(tf=tf)
        phases_dict = [p.to_dict() for p in phases]
        
        import os
        os.makedirs(os.path.dirname(filepath) or '.', exist_ok=True)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(phases_dict, f, indent=2, ensure_ascii=False)
        
        self.logger.info(f"Exported {len(phases_dict)} phases to {filepath}")
    
    def print_statistics(self, title: str = "Phase Analysis Statistics") -> None:
        """Print comprehensive statistics"""
        all_phases = self.get_phases()
        
        if not all_phases:
            print(f"\n{'=' * 70}")
            print(f"{title:^70}")
            print(f"{'=' * 70}")
            print("No phases detected yet")
            print(f"{'=' * 70}\n")
            return
        
        total = len(all_phases)
        active_count = len([p for p in all_phases if p.is_active])
        
        event_based = len([p for p in all_phases if p.detection_method == "events"])
        swing_based = len([p for p in all_phases if p.detection_method == "swings"])
        wyckoff_based = len([p for p in all_phases if p.detection_method == "wyckoff"])
        
        phase_counts = defaultdict(int)
        for p in all_phases:
            phase_counts[p.phase.value] += 1
        
        tf_counts = defaultdict(int)
        for p in all_phases:
            tf_counts[p.tf] += 1
        
        completed = [p for p in all_phases if not p.is_active]
        if completed:
            durations = [p.duration for p in completed if p.duration]
            avg_duration = sum(durations) / len(durations) if durations else 0
        else:
            avg_duration = 0
        
        confidences = [p.confidence for p in all_phases]
        avg_confidence = sum(confidences) / len(confidences) if confidences else 0
        
        print(f"\n{'=' * 70}")
        print(f"{title:^70}")
        print(f"{'=' * 70}")
        
        print(f"\n{'OVERVIEW':^70}")
        print(f"{'-' * 70}")
        print(f"  Total Phases:       {total:>6}")
        print(f"  Active Phases:      {active_count:>6}")
        print(f"  Completed Phases:   {len(completed):>6}")
        
        print(f"\n{'DETECTION METHOD':^70}")
        print(f"{'-' * 70}")
        print(f"  Event-Based:        {event_based:>6} ({event_based/total*100:.1f}%)")
        print(f"  Swing-Based:        {swing_based:>6} ({swing_based/total*100:.1f}%)")
        print(f"  Wyckoff-Based:      {wyckoff_based:>6} ({wyckoff_based/total*100:.1f}%)")
        
        print(f"\n{'PHASE DISTRIBUTION':^70}")
        print(f"{'-' * 70}")
        for phase_name, count in sorted(phase_counts.items(), key=lambda x: x[1], reverse=True):
            print(f"  {phase_name.upper():15} {count:>6} ({count/total*100:.1f}%)")
        
        print(f"\n{'TIMEFRAME BREAKDOWN':^70}")
        print(f"{'-' * 70}")
        for tf, count in sorted(tf_counts.items()):
            print(f"  {tf:>6}: {count:>6} phases ({count/total*100:.1f}%)")
        
        if completed:
            print(f"\n{'METRICS':^70}")
            print(f"{'-' * 70}")
            print(f"  Avg Duration:       {avg_duration:>8.0f} seconds ({avg_duration/60:.1f} min)")
            print(f"  Avg Confidence:     {avg_confidence:>7.2%}")
        
        if self.current_phases:
            print(f"\n{'CURRENT ACTIVE PHASES':^70}")
            print(f"{'-' * 70}")
            for tf, phase in sorted(self.current_phases.items()):
                duration = int(datetime.now().timestamp()) - phase.start_timestamp
                wyckoff_info = f", wyckoff: {phase.range_context}" if phase.range_context else ""
                print(f"  [{tf:>4}] {phase.phase.value.upper():12} "
                      f"(conf: {phase.confidence:.2%}, "
                      f"method: {phase.detection_method}{wyckoff_info})")
        
        print(f"\n{'=' * 70}\n")


# =============================================================================
# CONVENIENCE FUNCTIONS
# =============================================================================

def analyze_events(
    events: List[Any],
    config: Optional[PhaseAnalyzerConfig] = None,
    swings_by_tf: Optional[Dict[str, List[Dict[str, Any]]]] = None
) -> PhaseAnalyzer:
    """Convenience function to analyze events"""
    analyzer = PhaseAnalyzer(config)
    analyzer.analyze(events, swings_by_tf=swings_by_tf)
    return analyzer


__all__ = [
    'PhaseAnalyzer',
    'PhaseAnalyzerConfig',
    'Phase',
    'PhaseSegment',
    'WyckoffEventType',
    'WyckoffPhase',
    'WyckoffEvent',
    'WyckoffRangeDetector',
    'RangeContext',
    'analyze_events',
]
