"""
Phase Analyzer - Enhanced with Swing Fallback
Determines market phases from structural events with swing context

Processing Chain:
    swing_scanner.py → event_scanner.py → phase_analyzer.py
    
    Scanner: Raw swing points (H, HH, HL, L, LL, LH)
    Event Scanner: Structural events (BOS/CHoCH)
    Phase Analyzer: Market phases (uptrend/downtrend/ranging)

Phase Classification Strategy:
    PRIMARY: Use BOS/CHoCH events (most reliable)
    FALLBACK: Analyze swing patterns when events are sparse
    
    This dual approach ensures:
    - High confidence when events are present
    - Still functional during quiet periods
    - Smooth transitions between modes

Author: TradingBuddy
Version: 2.0 (Enhanced with Swing Fallback)
"""

from typing import Dict, List, Optional, Any, Tuple
import logging
from dataclasses import dataclass, asdict
from enum import Enum
import json
from collections import defaultdict
from datetime import datetime

logger = logging.getLogger(__name__)


class Phase(Enum):
    """Market phase types"""
    UPTREND = "uptrend"
    DOWNTREND = "downtrend"
    RANGING = "ranging"
    TRANSITION = "transition"
    UNKNOWN = "unknown"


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
    
    # Detection method
    detection_method: str = "events"  # "events" or "swings"
    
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


@dataclass
class PhaseAnalyzerConfig:
    """Configuration for phase analyzer"""
    
    # Analysis windows
    lookback_window: int = 5  # Events to analyze
    swing_lookback_window: int = 8  # Swings to analyze when falling back
    
    # Confidence thresholds
    confidence_threshold: float = 0.6
    
    # Phase detection rules (EVENT-BASED)
    uptrend_bos_ratio: float = 0.65  # 65% bullish BOS for uptrend
    downtrend_bos_ratio: float = 0.65  # 65% bearish BOS for downtrend
    ranging_choch_threshold: float = 0.35  # 35% CHoCH suggests ranging
    
    # Phase detection rules (SWING-BASED FALLBACK)
    swing_uptrend_ratio: float = 0.7  # 70% HH+HL for uptrend
    swing_downtrend_ratio: float = 0.7  # 70% LL+LH for downtrend
    
    # Event scarcity detection
    min_events_for_primary: int = 3  # Minimum events needed for event-based classification
    event_recency_window: int = 3600  # Time window (seconds) to check for recent events
    
    # Phase management
    min_phase_duration: int = 300  # 5 minutes
    merge_similar_phases: bool = True
    
    # Output
    verbose: bool = False


class PhaseAnalyzer:
    """
    Analyzes structural events to determine market phases
    Falls back to swing analysis when events are sparse
    """
    
    def __init__(self, config: Optional[PhaseAnalyzerConfig] = None):
        self.config = config or PhaseAnalyzerConfig()
        self.logger = logger
        
        # State management
        self.phases: Dict[str, List[PhaseSegment]] = defaultdict(list)
        self.current_phases: Dict[str, PhaseSegment] = {}
        
        # Store swings for fallback analysis
        self.swing_cache: Dict[str, List[Dict[str, Any]]] = {}
    
    def analyze(
        self,
        events: List[Any],
        tf: Optional[str] = None,
        swings_by_tf: Optional[Dict[str, List[Dict[str, Any]]]] = None
    ) -> Dict[str, List[PhaseSegment]]:
        """
        Analyze structural events and determine phases
        
        Args:
            events: List of StructureEvent objects from event_scanner
            tf: Specific timeframe to analyze (analyzes all if None)
            swings_by_tf: Optional swing data for fallback analysis
        
        Returns:
            Dictionary mapping timeframe -> list of phase segments
        """
        if not events:
            if self.config.verbose:
                self.logger.info("No events to analyze")
            
            # If we have swings but no events, use swing-only analysis
            if swings_by_tf:
                return self._analyze_swings_only(swings_by_tf, tf)
            
            return self.phases
        
        # Update swing cache
        if swings_by_tf:
            self.swing_cache.update(swings_by_tf)
        
        print(f"\n[PHASE_ANALYZER] Analyzing {len(events)} event(s)...")
        
        # Group events by timeframe
        events_by_tf = self._group_events_by_timeframe(events)
        
        # Analyze each timeframe
        for timeframe, tf_events in events_by_tf.items():
            if tf and timeframe != tf:
                continue
            
            # Get swings for this timeframe
            tf_swings = self.swing_cache.get(timeframe, [])
            
            # Analyze this timeframe
            self._analyze_timeframe(timeframe, tf_events, tf_swings)
        
        return self.phases
    
    def _group_events_by_timeframe(self, events: List[Any]) -> Dict[str, List[Any]]:
        """Group events by timeframe"""
        grouped = defaultdict(list)
        for event in events:
            grouped[event.tf].append(event)
        
        # Sort by timestamp
        for tf in grouped:
            grouped[tf].sort(key=lambda e: e.timestamp)
        
        return dict(grouped)
    
    def _analyze_timeframe(
        self,
        tf: str,
        events: List[Any],
        swings: List[Dict[str, Any]]
    ) -> None:
        """
        Analyze events for a single timeframe
        Falls back to swing analysis if events are sparse
        
        Args:
            tf: Timeframe identifier
            events: Sorted list of events
            swings: Swings for fallback analysis
        """
        if not events:
            return
        
        if self.config.verbose:
            self.logger.info(f"[{tf}] Analyzing {len(events)} events with {len(swings)} swings")
        
        # Process events using sliding window
        for i in range(len(events)):
            window_start = max(0, i - self.config.lookback_window + 1)
            window = events[window_start:i+1]
            current_event = events[i]
            
            # Determine if we should use event-based or swing-based analysis
            use_swing_fallback = self._should_use_swing_fallback(
                window, current_event.timestamp
            )
            
            if use_swing_fallback and swings:
                # FALLBACK: Use swing-based analysis
                phase_type, confidence = self._classify_phase_from_swings(
                    swings, current_event.timestamp
                )
                detection_method = "swings"
                
                if self.config.verbose:
                    print(f"  [{tf}] Using SWING fallback (events sparse)")
            else:
                # PRIMARY: Use event-based analysis
                phase_type, confidence = self._classify_phase_from_events(window)
                detection_method = "events"
            
            # Update phase
            self._update_phase(
                tf,
                phase_type,
                confidence,
                current_event.timestamp,
                current_event.new_price,
                detection_method
            )
        
        # Close active phase
        if tf in self.current_phases:
            last_event = events[-1]
            current_phase = self.current_phases[tf]
            
            if last_event.timestamp != current_phase.start_timestamp:
                current_phase.end_timestamp = last_event.timestamp
            else:
                current_phase.end_timestamp = last_event.timestamp + 3600
            
            if self.config.verbose:
                self.logger.info(
                    f"[{tf}] Closed {current_phase.phase.value} phase "
                    f"(method: {current_phase.detection_method})"
                )
    
    def _should_use_swing_fallback(
        self,
        event_window: List[Any],
        current_timestamp: int
    ) -> bool:
        """
        Determine if we should fall back to swing analysis
        
        Fallback triggers:
        1. Too few events in window
        2. No recent events
        
        Args:
            event_window: Recent events
            current_timestamp: Current timestamp
        
        Returns:
            True if should use swing fallback
        """
        # Check 1: Too few events
        if len(event_window) < self.config.min_events_for_primary:
            return True
        
        # Check 2: No recent events
        if event_window:
            most_recent_event_ts = max(e.timestamp for e in event_window)
            time_since_last_event = current_timestamp - most_recent_event_ts
            
            if time_since_last_event > self.config.event_recency_window:
                return True
        
        return False
    
    def _classify_phase_from_events(
        self,
        window: List[Any]
    ) -> Tuple[Phase, float]:
        """
        PRIMARY: Classify phase based on BOS/CHoCH events
        
        Args:
            window: Recent events to analyze
        
        Returns:
            Tuple of (Phase, confidence_score)
        """
        if not window:
            return Phase.UNKNOWN, 0.0
        
        total = len(window)
        bos_count = sum(1 for e in window if e.type == "BOS")
        choch_count = sum(1 for e in window if e.type == "CHoCH")
        
        bullish_count = sum(1 for e in window if e.direction == "bullish")
        bearish_count = sum(1 for e in window if e.direction == "bearish")
        
        # Calculate ratios
        bos_ratio = bos_count / total
        choch_ratio = choch_count / total
        bullish_ratio = bullish_count / total
        bearish_ratio = bearish_count / total
        
        print(f"  Window: {total} events | BOS: {bos_count} | CHoCH: {choch_count} | "
              f"Bull: {bullish_count} | Bear: {bearish_count}")
        
        # UPTREND: Bullish dominance + BOS > CHoCH
        if bullish_ratio >= self.config.uptrend_bos_ratio and bos_ratio > choch_ratio:
            confidence = min(1.0, bullish_ratio + (bos_ratio * 0.2))
            print(f"  → UPTREND (conf: {confidence:.2%}, method: events)")
            return Phase.UPTREND, confidence
        
        # DOWNTREND: Bearish dominance + BOS > CHoCH
        if bearish_ratio >= self.config.downtrend_bos_ratio and bos_ratio > choch_ratio:
            confidence = min(1.0, bearish_ratio + (bos_ratio * 0.2))
            print(f"  → DOWNTREND (conf: {confidence:.2%}, method: events)")
            return Phase.DOWNTREND, confidence
        
        # RANGING: High CHoCH or balanced
        if choch_ratio >= self.config.ranging_choch_threshold or abs(bullish_ratio - bearish_ratio) < 0.2:
            confidence = min(1.0, choch_ratio + 0.4)
            print(f"  → RANGING (conf: {confidence:.2%}, method: events)")
            return Phase.RANGING, confidence
        
        # TRANSITION: Mixed signals
        if abs(bullish_ratio - bearish_ratio) < 0.4:
            confidence = 0.5
            print(f"  → TRANSITION (conf: {confidence:.2%}, method: events)")
            return Phase.TRANSITION, confidence
        
        return Phase.UNKNOWN, 0.3
    
    def _classify_phase_from_swings(
        self,
        swings: List[Dict[str, Any]],
        current_timestamp: int
    ) -> Tuple[Phase, float]:
        """
        FALLBACK: Classify phase based on swing structure
        
        Uses swing structure labels (HH, HL, LH, LL) to infer trend
        
        Args:
            swings: All swings for this timeframe
            current_timestamp: Current timestamp for recency filtering
        
        Returns:
            Tuple of (Phase, confidence_score)
        """
        if not swings:
            return Phase.UNKNOWN, 0.0
        
        # Get recent swings (within lookback window)
        recent_swings = sorted(swings, key=lambda s: s.get("timestamp", 0))
        recent_swings = recent_swings[-self.config.swing_lookback_window:]
        
        if len(recent_swings) < 3:
            return Phase.UNKNOWN, 0.3
        
        # Count structure types
        hh_count = sum(1 for s in recent_swings if s.get("structure") == "HH")
        hl_count = sum(1 for s in recent_swings if s.get("structure") == "HL")
        ll_count = sum(1 for s in recent_swings if s.get("structure") == "LL")
        lh_count = sum(1 for s in recent_swings if s.get("structure") == "LH")
        
        total = len(recent_swings)
        
        # Calculate trend indicators
        bullish_structures = hh_count + hl_count
        bearish_structures = ll_count + lh_count
        
        bullish_ratio = bullish_structures / total if total > 0 else 0
        bearish_ratio = bearish_structures / total if total > 0 else 0
        
        print(f"  Swing analysis: HH:{hh_count} HL:{hl_count} LL:{ll_count} LH:{lh_count}")
        
        # UPTREND: Dominance of HH and HL
        if bullish_ratio >= self.config.swing_uptrend_ratio:
            confidence = min(0.8, bullish_ratio)  # Lower confidence than events
            print(f"  → UPTREND (conf: {confidence:.2%}, method: swings)")
            return Phase.UPTREND, confidence
        
        # DOWNTREND: Dominance of LL and LH
        if bearish_ratio >= self.config.swing_downtrend_ratio:
            confidence = min(0.8, bearish_ratio)
            print(f"  → DOWNTREND (conf: {confidence:.2%}, method: swings)")
            return Phase.DOWNTREND, confidence
        
        # RANGING: Mixed structures
        if abs(bullish_ratio - bearish_ratio) < 0.2:
            confidence = 0.6
            print(f"  → RANGING (conf: {confidence:.2%}, method: swings)")
            return Phase.RANGING, confidence
        
        return Phase.UNKNOWN, 0.4
    
    def _analyze_swings_only(
        self,
        swings_by_tf: Dict[str, List[Dict[str, Any]]],
        tf_filter: Optional[str] = None
    ) -> Dict[str, List[PhaseSegment]]:
        """
        Emergency fallback: Analyze using only swings (no events)
        
        This happens when event_scanner produces no events
        """
        print(f"\n[PHASE_ANALYZER] No events - using SWING-ONLY analysis")
        
        for tf, swings in swings_by_tf.items():
            if tf_filter and tf != tf_filter:
                continue
            
            if not swings:
                continue
            
            # Use most recent timestamp as current
            sorted_swings = sorted(swings, key=lambda s: s.get("timestamp", 0))
            if not sorted_swings:
                continue
            
            current_timestamp = sorted_swings[-1].get("timestamp", 0)
            
            phase_type, confidence = self._classify_phase_from_swings(
                swings, current_timestamp
            )
            
            # Create or update phase
            self._update_phase(
                tf,
                phase_type,
                confidence,
                current_timestamp,
                sorted_swings[-1].get("price"),
                "swings"
            )
            
            # Close the phase
            if tf in self.current_phases:
                self.current_phases[tf].end_timestamp = current_timestamp
        
        return self.phases
    
    def _update_phase(
        self,
        tf: str,
        new_phase: Phase,
        confidence: float,
        timestamp: int,
        price: Optional[float],
        detection_method: str = "events"
    ) -> None:
        """Update phase state when phase changes"""
        current = self.current_phases.get(tf)
        
        # Start new phase if none exists
        if current is None:
            if confidence >= self.config.confidence_threshold:
                segment = PhaseSegment(
                    phase=new_phase,
                    tf=tf,
                    start_timestamp=timestamp,
                    confidence=confidence,
                    highest_price=price,
                    lowest_price=price,
                    detection_method=detection_method
                )
                self.current_phases[tf] = segment
                self.phases[tf].append(segment)
                
                if self.config.verbose:
                    self.logger.info(
                        f"[{tf}] Started {new_phase.value} phase @ {timestamp} "
                        f"(method: {detection_method})"
                    )
            return
        
        # Update price range
        if price is not None:
            if current.highest_price is None or price > current.highest_price:
                current.highest_price = price
            if current.lowest_price is None or price < current.lowest_price:
                current.lowest_price = price
        
        # Check if phase changed
        if new_phase != current.phase and confidence >= self.config.confidence_threshold:
            duration = timestamp - current.start_timestamp
            
            if duration >= self.config.min_phase_duration:
                # End current phase
                current.end_timestamp = timestamp
                
                if self.config.verbose:
                    self.logger.info(
                        f"[{tf}] Ended {current.phase.value} phase "
                        f"(duration: {duration}s, method: {current.detection_method})"
                    )
                
                # Start new phase
                segment = PhaseSegment(
                    phase=new_phase,
                    tf=tf,
                    start_timestamp=timestamp,
                    confidence=confidence,
                    highest_price=price,
                    lowest_price=price,
                    detection_method=detection_method
                )
                self.current_phases[tf] = segment
                self.phases[tf].append(segment)
                
                if self.config.verbose:
                    self.logger.info(
                        f"[{tf}] Started {new_phase.value} phase @ {timestamp} "
                        f"(method: {detection_method})"
                    )
            else:
                # Update existing phase
                current.phase = new_phase
                current.confidence = confidence
                current.detection_method = detection_method
    
    def get_current_phase(self, tf: str) -> Optional[PhaseSegment]:
        """Get the current active phase for a timeframe"""
        return self.current_phases.get(tf)
    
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
        
        # Detection method breakdown
        event_based = len([p for p in all_phases if p.detection_method == "events"])
        swing_based = len([p for p in all_phases if p.detection_method == "swings"])
        
        # Phase type breakdown
        phase_counts = defaultdict(int)
        for p in all_phases:
            phase_counts[p.phase.value] += 1
        
        # Timeframe breakdown
        tf_counts = defaultdict(int)
        for p in all_phases:
            tf_counts[p.tf] += 1
        
        # Duration and confidence
        completed = [p for p in all_phases if not p.is_active]
        if completed:
            durations = [p.duration for p in completed if p.duration]
            avg_duration = sum(durations) / len(durations) if durations else 0
        else:
            avg_duration = 0
        
        confidences = [p.confidence for p in all_phases]
        avg_confidence = sum(confidences) / len(confidences) if confidences else 0
        
        # Print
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
                print(f"  [{tf:>4}] {phase.phase.value.upper():12} "
                      f"(conf: {phase.confidence:.2%}, "
                      f"dur: {duration/60:.1f}min, "
                      f"method: {phase.detection_method})")
        
        print(f"\n{'=' * 70}\n")


def analyze_events(
    events: List[Any],
    config: Optional[PhaseAnalyzerConfig] = None,
    swings_by_tf: Optional[Dict[str, List[Dict[str, Any]]]] = None
) -> PhaseAnalyzer:
    """
    Convenience function to analyze events
    
    Args:
        events: List of StructureEvent objects
        config: Optional config
        swings_by_tf: Optional swings for fallback
    
    Returns:
        PhaseAnalyzer instance
    """
    analyzer = PhaseAnalyzer(config)
    analyzer.analyze(events, swings_by_tf=swings_by_tf)
    return analyzer


__all__ = [
    'PhaseAnalyzer',
    'PhaseAnalyzerConfig',
    'Phase',
    'PhaseSegment',
    'analyze_events',
]