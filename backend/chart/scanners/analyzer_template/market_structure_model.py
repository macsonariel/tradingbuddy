"""
Universal Market Structure Model

A unified model/template for aggregating and relating market structure data
from various analyzers: swing_resolver.

This acts as a central portal for analyzing overall market structure and 
generating human-readable market summaries.

Example output:
    "Market is currently in an *Uptrend* by making *higher highs* and *higher lows* 
     on a *higher timeframe*, market *broke the support* at *$100* which turned it 
     into a *resistance zone*. Market is currently at $80"
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any, Literal
from enum import Enum
from datetime import datetime


# =============================================================================
# ENUMS
# =============================================================================

class MarketPhase(Enum):
    """Market phase classification"""
    UPTREND = "mark-up"
    DOWNTREND = "mark-down"
    PRE_UPTREND = "pre_mark-up"      # Early uptrend signal
    PRE_DOWNTREND = "pre_mark-down"  # Early downtrend signal
    RANGING = "range"
    TRANSITION = "transition"
    NEUTRAL = "neutral"              # Insufficient data for phase decision
    UNKNOWN = "unknown"


class MarketDirection(Enum):
    """Current market direction bias"""
    BULLISH = "bullish"
    BEARISH = "bearish"
    NEUTRAL = "neutral"


class SwingType(Enum):
    """Swing point type"""
    HIGH = "high"
    LOW = "low"


class SwingStructure(Enum):
    """Swing structure classification"""
    HH = "HH"  # Higher High
    HL = "HL"  # Higher Low
    LH = "LH"  # Lower High
    LL = "LL"  # Lower Low
    EH = "EH"  # Equal High
    EL = "EL"  # Equal Low
    H = "H"    # Neutral High
    L = "L"    # Neutral Low


class SwingClass(Enum):
    """Swing class (internal vs external)"""
    INTERNAL = "internal"
    EXTERNAL = "external"


class EventType(Enum):
    """Structure event types"""
    BOS = "BOS"      # Break of Structure
    CHOCH = "CHoCH"  # Change of Character
    # Future event types
    MSS = "MSS"      # Market Structure Shift (reserved)
    IDM = "IDM"      # Inducement (reserved)


class LevelType(Enum):
    """Key level types"""
    SUPPORT = "support"
    RESISTANCE = "resistance"
    STRUCTURAL_HIGH = "structural_high"
    STRUCTURAL_LOW = "structural_low"


# =============================================================================
# DATA CLASSES
# =============================================================================

@dataclass
class SwingPoint:
    """Represents a single swing point in market structure"""
    id: str
    type: SwingType
    price: float
    timestamp: int  # Unix timestamp in milliseconds
    structure: SwingStructure = SwingStructure.H
    swing_class: SwingClass = SwingClass.INTERNAL
    timeframe: str = "1h"
    
    # Related data (populated by the model)
    related_events: List[str] = field(default_factory=list)  # Event IDs
    related_levels: List[str] = field(default_factory=list)  # Level IDs
    
    # HTF reference (if this swing aligns with HTF structure)
    htf_level: Optional[float] = None
    htf_timeframe: Optional[str] = None
    
    # Metadata
    index: Optional[int] = None  # Candle index
    confirmed: bool = True
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "type": self.type.value,
            "price": self.price,
            "timestamp": self.timestamp,
            "structure": self.structure.value,
            "swing_class": self.swing_class.value,
            "timeframe": self.timeframe,
            "related_events": self.related_events,
            "related_levels": self.related_levels,
            "htf_level": self.htf_level,
            "htf_timeframe": self.htf_timeframe,
            "index": self.index,
            "confirmed": self.confirmed
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SwingPoint":
        return cls(
            id=data.get("id", ""),
            type=SwingType(data.get("type", "high")),
            price=data.get("price", 0.0),
            timestamp=data.get("timestamp", 0),
            structure=SwingStructure(data.get("structure", "H")),
            swing_class=SwingClass(data.get("swing_class", "internal")),
            timeframe=data.get("timeframe", "1h"),
            related_events=data.get("related_events", []),
            related_levels=data.get("related_levels", []),
            htf_level=data.get("htf_level"),
            htf_timeframe=data.get("htf_timeframe"),
            index=data.get("index"),
            confirmed=data.get("confirmed", True)
        )


@dataclass
class StructureEvent:
    """Represents a market structure event (BOS, CHoCH)"""
    id: str
    type: EventType
    direction: MarketDirection
    timestamp: int
    timeframe: str = "1h"
    
    # Price levels
    trigger_price: Optional[float] = None  # Price where event triggered
    broken_level: Optional[float] = None   # The level that was broken
    
    # Related swings
    trigger_swing_id: Optional[str] = None  # Swing that triggered the event
    broken_swing_id: Optional[str] = None   # Swing level that was broken
    
    # Context
    previous_structure: Optional[str] = None  # Structure before this event
    new_structure: Optional[str] = None       # Structure after this event
    
    # Metadata
    confidence: float = 1.0
    label: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "type": self.type.value,
            "direction": self.direction.value,
            "timestamp": self.timestamp,
            "timeframe": self.timeframe,
            "trigger_price": self.trigger_price,
            "broken_level": self.broken_level,
            "trigger_swing_id": self.trigger_swing_id,
            "broken_swing_id": self.broken_swing_id,
            "previous_structure": self.previous_structure,
            "new_structure": self.new_structure,
            "confidence": self.confidence,
            "label": self.label
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "StructureEvent":
        return cls(
            id=data.get("id", ""),
            type=EventType(data.get("type", "BOS")),
            direction=MarketDirection(data.get("direction", "neutral")),
            timestamp=data.get("timestamp", 0),
            timeframe=data.get("timeframe", "1h"),
            trigger_price=data.get("trigger_price"),
            broken_level=data.get("broken_level"),
            trigger_swing_id=data.get("trigger_swing_id"),
            broken_swing_id=data.get("broken_swing_id"),
            previous_structure=data.get("previous_structure"),
            new_structure=data.get("new_structure"),
            confidence=data.get("confidence", 1.0),
            label=data.get("label")
        )


@dataclass
class PhaseSegment:
    """Represents a market phase segment"""
    id: str
    phase: MarketPhase
    start_timestamp: int
    end_timestamp: Optional[int] = None
    timeframe: str = "1h"
    
    # Confidence and metrics
    confidence: float = 0.5
    duration: Optional[int] = None  # Duration in seconds
    
    # Event counts during this phase
    bos_count: int = 0
    choch_count: int = 0
    bullish_events: int = 0
    bearish_events: int = 0
    
    # Status
    is_active: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "phase": self.phase.value,
            "start_timestamp": self.start_timestamp,
            "end_timestamp": self.end_timestamp,
            "timeframe": self.timeframe,
            "confidence": self.confidence,
            "duration": self.duration,
            "bos_count": self.bos_count,
            "choch_count": self.choch_count,
            "bullish_events": self.bullish_events,
            "bearish_events": self.bearish_events,
            "is_active": self.is_active
        }


@dataclass
class KeyLevel:
    """Represents a key price level"""
    id: str
    price: float
    level_type: LevelType
    timeframe: str = "1h"
    
    # Strength metrics
    strength: float = 1.0
    touches: int = 1
    
    # Source information
    source: str = "unknown"  # e.g., "ltf_1h", "htf_4h", "swing", "ob"
    is_htf: bool = False
    is_ltf: bool = True
    
    # Related data
    origin_swing_id: Optional[str] = None
    
    # Status
    broken: bool = False
    broken_timestamp: Optional[int] = None
    flipped: bool = False  # Support turned resistance or vice versa
    
    # Metadata
    label: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "price": self.price,
            "levelType": self.level_type.value,
            "timeframe": self.timeframe,
            "strength": self.strength,
            "touches": self.touches,
            "source": self.source,
            "is_htf": self.is_htf,
            "is_ltf": self.is_ltf,
            "origin_swing_id": self.origin_swing_id,
            "broken": self.broken,
            "broken_timestamp": self.broken_timestamp,
            "flipped": self.flipped,
            "label": self.label
        }


@dataclass
class MarketContext:
    """Current market context snapshot"""
    current_price: float
    current_timestamp: int
    timeframe: str = "1h"
    
    # Current state
    current_phase: MarketPhase = MarketPhase.UNKNOWN
    current_direction: MarketDirection = MarketDirection.NEUTRAL
    phase_confidence: float = 0.0
    
    # Recent structure
    last_swing: Optional[SwingPoint] = None
    last_event: Optional[StructureEvent] = None
    
    # Key levels relative to current price
    nearest_support: Optional[KeyLevel] = None
    nearest_resistance: Optional[KeyLevel] = None
    
    # HTF context
    htf_phase: Optional[MarketPhase] = None
    htf_direction: Optional[MarketDirection] = None
    htf_timeframe: Optional[str] = None
    
    # Structure summary
    recent_highs: List[SwingPoint] = field(default_factory=list)
    recent_lows: List[SwingPoint] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "current_price": self.current_price,
            "current_timestamp": self.current_timestamp,
            "timeframe": self.timeframe,
            "current_phase": self.current_phase.value,
            "current_direction": self.current_direction.value,
            "phase_confidence": self.phase_confidence,
            "last_swing": self.last_swing.to_dict() if self.last_swing else None,
            "last_event": self.last_event.to_dict() if self.last_event else None,
            "nearest_support": self.nearest_support.to_dict() if self.nearest_support else None,
            "nearest_resistance": self.nearest_resistance.to_dict() if self.nearest_resistance else None,
            "htf_phase": self.htf_phase.value if self.htf_phase else None,
            "htf_direction": self.htf_direction.value if self.htf_direction else None,
            "htf_timeframe": self.htf_timeframe
        }


# =============================================================================
# MAIN MODEL CLASS
# =============================================================================

class UniversalMarketStructure:
    """
    Universal Market Structure Model
    
    Aggregates and relates data from:
    - swing_resolver (swing points with structure labels)
    
    Provides a unified interface for market structure analysis and
    human-readable narrative generation.
    """
    
    # HTF reference mapping
    HTF_MAP = {
        '1m': '30m',
        '5m': '1h',
        '15m': '4h',
        '30m': '4h',
        '1h': '1d',
        '4h': '1w',
        '1d': '1w',
        '1w': '1M'
    }
    
    def __init__(self, timeframe: str = "1h", symbol: str = "UNKNOWN"):
        self.timeframe = timeframe
        self.symbol = symbol
        
        # Core data stores (by timeframe)
        self.swings: Dict[str, List[SwingPoint]] = {}
        self.events: Dict[str, List[StructureEvent]] = {}
        self.phases: Dict[str, List[PhaseSegment]] = {}
        self.key_levels: Dict[str, List[KeyLevel]] = {}
        
        # Index maps for quick lookup
        self._swing_index: Dict[str, SwingPoint] = {}
        self._event_index: Dict[str, StructureEvent] = {}
        self._level_index: Dict[str, KeyLevel] = {}
        
        # Current context
        self.context: Optional[MarketContext] = None
        
        # Metadata
        self.last_updated: Optional[int] = None
        
        # Future expansion slots
        self._extensions: Dict[str, Any] = {}
    
    # =========================================================================
    # DATA LOADING METHODS
    # =========================================================================
    
    def load_swings(self, swings_by_tf: Dict[str, List[Dict]], normalize: bool = True):
        """
        Load swing data from swing_resolver output
        
        Args:
            swings_by_tf: Dictionary mapping timeframes to lists of swing dicts
            normalize: Whether to normalize the swing data
        """
        for tf, swing_list in swings_by_tf.items():
            self.swings[tf] = []
            for swing_data in swing_list:
                if normalize:
                    swing_data = self._normalize_swing(swing_data, tf)
                swing = SwingPoint.from_dict(swing_data)
                self.swings[tf].append(swing)
                self._swing_index[swing.id] = swing
        
        self._update_timestamp()
    
    def load_events(self, events: List[Dict], normalize: bool = True):
        """
        Load event data from event_scanner/swing_resolver output
        
        Args:
            events: List of event dictionaries
            normalize: Whether to normalize the event data
        """
        for event_data in events:
            if normalize:
                event_data = self._normalize_event(event_data)
            
            event = StructureEvent.from_dict(event_data)
            tf = event.timeframe
            
            if tf not in self.events:
                self.events[tf] = []
            
            self.events[tf].append(event)
            self._event_index[event.id] = event
            
            # Link event to swing
            if event.trigger_swing_id and event.trigger_swing_id in self._swing_index:
                swing = self._swing_index[event.trigger_swing_id]
                if event.id not in swing.related_events:
                    swing.related_events.append(event.id)
        
        self._update_timestamp()
    
    def load_phases(self, phases_by_tf: Dict[str, List[Dict]]):
        """
        Load phase data from phase_analyzer output
        
        Args:
            phases_by_tf: Dictionary mapping timeframes to lists of phase dicts
        """
        for tf, phase_list in phases_by_tf.items():
            self.phases[tf] = []
            for i, phase_data in enumerate(phase_list):
                phase = PhaseSegment(
                    id=phase_data.get("id", f"phase_{tf}_{i}"),
                    phase=MarketPhase(phase_data.get("phase", phase_data.get("label", "unknown")).lower().replace("phase.", "")),
                    start_timestamp=phase_data.get("start_timestamp", 0),
                    end_timestamp=phase_data.get("end_timestamp"),
                    timeframe=tf,
                    confidence=phase_data.get("confidence", 0.5),
                    duration=phase_data.get("duration"),
                    bos_count=phase_data.get("bos_count", 0),
                    choch_count=phase_data.get("choch_count", 0),
                    bullish_events=phase_data.get("bullish_events", 0),
                    bearish_events=phase_data.get("bearish_events", 0),
                    is_active=phase_data.get("is_active", False)
                )
                self.phases[tf].append(phase)
        
        self._update_timestamp()
    
    def load_key_levels(self, levels_by_tf: Dict[str, List[Dict]]):
        """
        Load key level data from key_levels_scanner output
        
        Args:
            levels_by_tf: Dictionary mapping timeframes to lists of level dicts
        """
        for tf, level_list in levels_by_tf.items():
            self.key_levels[tf] = []
            for i, level_data in enumerate(level_list):
                level = KeyLevel(
                    id=level_data.get("id", f"level_{tf}_{i}"),
                    price=level_data.get("price", 0.0),
                    level_type=LevelType(level_data.get("levelType", level_data.get("level_type", "support"))),
                    timeframe=tf,
                    strength=level_data.get("strength", 1.0),
                    touches=level_data.get("touches", 1),
                    source=level_data.get("source", "unknown"),
                    is_htf=level_data.get("is_htf", False),
                    is_ltf=level_data.get("is_ltf", True),
                    origin_swing_id=level_data.get("origin_swing_id"),
                    broken=level_data.get("broken", False),
                    broken_timestamp=level_data.get("broken_timestamp"),
                    flipped=level_data.get("flipped", False),
                    label=level_data.get("label")
                )
                self.key_levels[tf].append(level)
                self._level_index[level.id] = level
                
                # Link level to swing
                if level.origin_swing_id and level.origin_swing_id in self._swing_index:
                    swing = self._swing_index[level.origin_swing_id]
                    if level.id not in swing.related_levels:
                        swing.related_levels.append(level.id)
        
        self._update_timestamp()
    
    def load_from_pipeline(self, pipeline_data: Dict[str, Any]):
        """
        Load all data from universal structure pipeline output
        
        Args:
            pipeline_data: Full pipeline output dict with swings, events, phases, key_levels
        """
        if "swings" in pipeline_data:
            self.load_swings(pipeline_data["swings"])
        
        if "events" in pipeline_data:
            self.load_events(pipeline_data["events"])
        
        if "phases_by_timeframe" in pipeline_data:
            self.load_phases(pipeline_data["phases_by_timeframe"])
        
        if "key_levels_by_timeframe" in pipeline_data:
            self.load_key_levels(pipeline_data["key_levels_by_timeframe"])
    
    # =========================================================================
    # CONTEXT BUILDING
    # =========================================================================
    
    def build_context(self, current_price: float, current_timestamp: Optional[int] = None) -> MarketContext:
        """
        Build current market context based on loaded data
        
        Args:
            current_price: Current market price
            current_timestamp: Current timestamp (defaults to now)
        
        Returns:
            MarketContext object with current market state
        """
        if current_timestamp is None:
            current_timestamp = int(datetime.now().timestamp() * 1000)
        
        tf = self.timeframe
        htf = self.HTF_MAP.get(tf)
        
        # Get current phase
        current_phase = MarketPhase.UNKNOWN
        phase_confidence = 0.0
        if tf in self.phases and self.phases[tf]:
            active_phase = next((p for p in self.phases[tf] if p.is_active), None)
            if active_phase:
                current_phase = active_phase.phase
                phase_confidence = active_phase.confidence
            else:
                # Use most recent phase
                current_phase = self.phases[tf][-1].phase
                phase_confidence = self.phases[tf][-1].confidence
        
        # Determine direction from structure
        current_direction = self._determine_direction(tf)
        
        # Get last swing and event
        last_swing = None
        if tf in self.swings and self.swings[tf]:
            last_swing = self.swings[tf][-1]
        
        last_event = None
        if tf in self.events and self.events[tf]:
            last_event = self.events[tf][-1]
        
        # Find nearest support/resistance
        nearest_support = self._find_nearest_level(current_price, LevelType.SUPPORT, tf)
        nearest_resistance = self._find_nearest_level(current_price, LevelType.RESISTANCE, tf)
        
        # Get HTF context
        htf_phase = None
        htf_direction = None
        if htf and htf in self.phases and self.phases[htf]:
            active_htf_phase = next((p for p in self.phases[htf] if p.is_active), None)
            if active_htf_phase:
                htf_phase = active_htf_phase.phase
            htf_direction = self._determine_direction(htf)
        
        # Get recent highs and lows
        recent_highs = [s for s in self.swings.get(tf, []) if s.type == SwingType.HIGH][-5:]
        recent_lows = [s for s in self.swings.get(tf, []) if s.type == SwingType.LOW][-5:]
        
        self.context = MarketContext(
            current_price=current_price,
            current_timestamp=current_timestamp,
            timeframe=tf,
            current_phase=current_phase,
            current_direction=current_direction,
            phase_confidence=phase_confidence,
            last_swing=last_swing,
            last_event=last_event,
            nearest_support=nearest_support,
            nearest_resistance=nearest_resistance,
            htf_phase=htf_phase,
            htf_direction=htf_direction,
            htf_timeframe=htf,
            recent_highs=recent_highs,
            recent_lows=recent_lows
        )
        
        return self.context
    
    # =========================================================================
    # NARRATIVE GENERATION
    # =========================================================================
    
    def generate_summary(self, current_price: Optional[float] = None) -> str:
        """
        Generate a human-readable market structure summary
        
        Args:
            current_price: Current price (uses context price if not provided)
        
        Returns:
            Formatted market summary string
        """
        if not self.context and current_price is None:
            return "No market context available. Call build_context() first."
        
        if current_price:
            self.build_context(current_price)
        
        ctx = self.context
        parts = []

        # Phase description
        phase_desc = self._describe_phase(ctx.current_phase, ctx.phase_confidence)
        parts.append(f"Market is currently in {phase_desc}")

        # Structure description
        structure_desc = self._describe_structure()
        if structure_desc:
            parts.append(structure_desc)

        # Recent event
        if ctx.last_event:
            event_desc = self._describe_event(ctx.last_event)
            if event_desc:
                parts.append(event_desc)

        # Key levels
        levels_desc = self._describe_key_levels(ctx.current_price)
        if levels_desc:
            parts.append(f"Nearest {levels_desc}")

        return ". ".join(parts) + "."
    
    def generate_detailed_analysis(self, current_price: Optional[float] = None) -> Dict[str, Any]:
        """
        Generate a detailed analysis dictionary for both current TF and HTF
        
        Args:
            current_price: Current price
        
        Returns:
            Dictionary with analysis for current_tf and htf
        """
        if current_price:
            self.build_context(current_price)
        
        ctx = self.context
        if not ctx:
            return {"error": "No context available"}
        
        # Build analysis for current timeframe
        current_tf_analysis = {
            "summary": self.generate_summary(),
            "phase": {
                "current": ctx.current_phase.value,
                "confidence": ctx.phase_confidence
            },
            "direction": {
                "current": ctx.current_direction.value
            },
            "structure": {
                "last_swing": ctx.last_swing.to_dict() if ctx.last_swing else None,
                "last_event": ctx.last_event.to_dict() if ctx.last_event else None,
                "recent_pattern": self._get_recent_pattern()
            },
            "levels": {
                "nearest_support": ctx.nearest_support.to_dict() if ctx.nearest_support else None,
                "nearest_resistance": ctx.nearest_resistance.to_dict() if ctx.nearest_resistance else None,
                "all_levels": [l.to_dict() for l in self.key_levels.get(self.timeframe, [])]
            },
            "price": {
                "current": ctx.current_price,
                "timestamp": ctx.current_timestamp
            },
            "timeframe": {
                "current": self.timeframe
            }
        }
        
        # Build analysis for HTF if available
        htf_analysis = None
        if ctx.htf_timeframe:
            htf_swings = self.swings.get(ctx.htf_timeframe, [])
            htf_events = self.events.get(ctx.htf_timeframe, [])
            htf_levels = self.key_levels.get(ctx.htf_timeframe, [])
            
            # Get HTF context
            htf_last_swing = htf_swings[-1] if htf_swings else None
            htf_last_event = htf_events[-1] if htf_events else None
            
            # Find HTF support/resistance
            htf_support = None
            htf_resistance = None
            for level in htf_levels:
                if level.level_type == LevelType.SUPPORT and level.price < ctx.current_price:
                    if not htf_support or level.price > htf_support.price:
                        htf_support = level
                elif level.level_type == LevelType.RESISTANCE and level.price > ctx.current_price:
                    if not htf_resistance or level.price < htf_resistance.price:
                        htf_resistance = level
            
            # Get HTF pattern
            htf_pattern = "→".join([s.structure.value for s in htf_swings[-6:]]) if htf_swings else ""
            
            htf_analysis = {
                "summary": f"HTF ({ctx.htf_timeframe}) is in {ctx.htf_phase.value if ctx.htf_phase else 'unknown'} phase with {ctx.htf_direction.value if ctx.htf_direction else 'neutral'} direction",
                "phase": {
                    "current": ctx.htf_phase.value if ctx.htf_phase else "unknown",
                    "confidence": 0.0  # HTF confidence not tracked separately
                },
                "direction": {
                    "current": ctx.htf_direction.value if ctx.htf_direction else "neutral"
                },
                "structure": {
                    "last_swing": htf_last_swing.to_dict() if htf_last_swing else None,
                    "last_event": htf_last_event.to_dict() if htf_last_event else None,
                    "recent_pattern": htf_pattern
                },
                "levels": {
                    "nearest_support": htf_support.to_dict() if htf_support else None,
                    "nearest_resistance": htf_resistance.to_dict() if htf_resistance else None,
                    "all_levels": [l.to_dict() for l in htf_levels]
                },
                "price": {
                    "current": ctx.current_price,
                    "timestamp": ctx.current_timestamp
                },
                "timeframe": {
                    "current": ctx.htf_timeframe
                }
            }
        
        return {
            "current_tf": current_tf_analysis,
            "htf": htf_analysis
        }
    
    # =========================================================================
    # QUERY METHODS
    # =========================================================================
    
    def get_swing(self, swing_id: str) -> Optional[SwingPoint]:
        """Get swing by ID"""
        return self._swing_index.get(swing_id)
    
    def get_event(self, event_id: str) -> Optional[StructureEvent]:
        """Get event by ID"""
        return self._event_index.get(event_id)
    
    def get_level(self, level_id: str) -> Optional[KeyLevel]:
        """Get level by ID"""
        return self._level_index.get(level_id)
    
    def get_swings_for_timeframe(self, timeframe: str) -> List[SwingPoint]:
        """Get all swings for a timeframe"""
        return self.swings.get(timeframe, [])
    
    def get_events_for_timeframe(self, timeframe: str) -> List[StructureEvent]:
        """Get all events for a timeframe"""
        return self.events.get(timeframe, [])
    
    def get_events_for_swing(self, swing_id: str) -> List[StructureEvent]:
        """Get all events related to a swing"""
        swing = self.get_swing(swing_id)
        if not swing:
            return []
        return [self._event_index[eid] for eid in swing.related_events if eid in self._event_index]
    
    def get_levels_for_swing(self, swing_id: str) -> List[KeyLevel]:
        """Get all key levels related to a swing"""
        swing = self.get_swing(swing_id)
        if not swing:
            return []
        return [self._level_index[lid] for lid in swing.related_levels if lid in self._level_index]
    
    # =========================================================================
    # EXTENSION METHODS (for future features)
    # =========================================================================
    
    def register_extension(self, name: str, data: Any):
        """Register extension data for future features"""
        self._extensions[name] = data
    
    def get_extension(self, name: str) -> Optional[Any]:
        """Get registered extension data"""
        return self._extensions.get(name)
    
    # =========================================================================
    # SERIALIZATION
    # =========================================================================
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize the entire model to a dictionary"""
        return {
            "timeframe": self.timeframe,
            "symbol": self.symbol,
            "swings": {tf: [s.to_dict() for s in swings] for tf, swings in self.swings.items()},
            "events": {tf: [e.to_dict() for e in events] for tf, events in self.events.items()},
            "phases": {tf: [p.to_dict() for p in phases] for tf, phases in self.phases.items()},
            "key_levels": {tf: [l.to_dict() for l in levels] for tf, levels in self.key_levels.items()},
            "context": self.context.to_dict() if self.context else None,
            "last_updated": self.last_updated
        }
    
    # =========================================================================
    # PRIVATE HELPER METHODS
    # =========================================================================
    
    def _normalize_swing(self, data: Dict, timeframe: str) -> Dict:
        """Normalize swing data from various sources"""
        return {
            "id": data.get("id", f"swing_{timeframe}_{data.get('timestamp', 0)}"),
            "type": data.get("type", "high"),
            "price": data.get("price", 0.0),
            "timestamp": data.get("timestamp", 0),
            "structure": data.get("structure", "H" if data.get("type") == "high" else "L"),
            "swing_class": data.get("swing_class", "internal"),
            "timeframe": timeframe,
            "htf_level": data.get("htf_level"),
            "htf_timeframe": data.get("htf_timeframe"),
            "index": data.get("index"),
            "confirmed": data.get("confirmed", True)
        }
    
    def _normalize_event(self, data: Dict) -> Dict:
        """Normalize event data from various sources"""
        return {
            "id": data.get("id", data.get("event_id", f"event_{data.get('timestamp', 0)}")),
            "type": data.get("type", data.get("event_type", "BOS")),
            "direction": data.get("direction", "neutral"),
            "timestamp": data.get("timestamp", 0),
            "timeframe": data.get("timeframe", "1h"),
            "trigger_price": data.get("trigger_price", data.get("triggerPrice")),
            "broken_level": data.get("broken_level", data.get("brokenLevel")),
            "trigger_swing_id": data.get("trigger_swing_id", data.get("triggerSwingId")),
            "broken_swing_id": data.get("broken_swing_id", data.get("brokenSwingId")),
            "previous_structure": data.get("previous_structure"),
            "new_structure": data.get("new_structure"),
            "confidence": data.get("confidence", 1.0),
            "label": data.get("label")
        }
    
    def _update_timestamp(self):
        """Update last_updated timestamp"""
        self.last_updated = int(datetime.now().timestamp() * 1000)
    
    def _determine_direction(self, timeframe: str) -> MarketDirection:
        """Determine market direction from recent structure"""
        swings = self.swings.get(timeframe, [])
        if len(swings) < 4:
            return MarketDirection.NEUTRAL
        
        recent = swings[-4:]
        highs = [s for s in recent if s.type == SwingType.HIGH]
        lows = [s for s in recent if s.type == SwingType.LOW]
        
        hh_count = sum(1 for s in highs if s.structure == SwingStructure.HH)
        hl_count = sum(1 for s in lows if s.structure == SwingStructure.HL)
        lh_count = sum(1 for s in highs if s.structure == SwingStructure.LH)
        ll_count = sum(1 for s in lows if s.structure == SwingStructure.LL)
        
        bullish_score = hh_count + hl_count
        bearish_score = lh_count + ll_count
        
        if bullish_score > bearish_score:
            return MarketDirection.BULLISH
        elif bearish_score > bullish_score:
            return MarketDirection.BEARISH
        return MarketDirection.NEUTRAL
    
    def _find_nearest_level(self, price: float, level_type: LevelType, timeframe: str) -> Optional[KeyLevel]:
        """Find the nearest key level of a given type"""
        levels = self.key_levels.get(timeframe, [])
        matching = [l for l in levels if l.level_type == level_type and not l.broken]
        
        if not matching:
            return None
        
        if level_type == LevelType.SUPPORT:
            # Support below current price
            below = [l for l in matching if l.price < price]
            if below:
                return max(below, key=lambda l: l.price)
        else:
            # Resistance above current price
            above = [l for l in matching if l.price > price]
            if above:
                return min(above, key=lambda l: l.price)
        
        return None
    
    def _describe_phase(self, phase: MarketPhase, confidence: float) -> str:
        """Generate phase description"""
        phase_names = {
            MarketPhase.UPTREND: "a **Mark-Up Phase**",
            MarketPhase.DOWNTREND: "a **Mark-Down Phase**",
            MarketPhase.PRE_UPTREND: "an **Early Mark-Up Phase**",
            MarketPhase.PRE_DOWNTREND: "an **Early Mark-Down Phase**",
            MarketPhase.RANGING: "a **Range Phase**",
            MarketPhase.TRANSITION: "a **Transition Phase**",
            MarketPhase.UNKNOWN: "an **Unclear Phase**"
        }
        return phase_names.get(phase, "an **Unknown Phase**")
    
    def _describe_structure(self) -> Optional[str]:
        """Generate structure description"""
        tf = self.timeframe
        swings = self.swings.get(tf, [])[-4:]

        if len(swings) < 2:
            return None

        highs = [s for s in swings if s.type == SwingType.HIGH]
        lows = [s for s in swings if s.type == SwingType.LOW]

        high_structures = [s.structure.value for s in highs]
        low_structures = [s.structure.value for s in lows]

        # Format structure names
        structure_names = {
            'HH': '**Higher Highs**',
            'HL': '**Higher Lows**',
            'LH': '**Lower Highs**',
            'LL': '**Lower Lows**',
            'EH': '**Equal Highs**',
            'EL': '**Equal Lows**'
        }

        parts = []
        if "HH" in high_structures and "HL" in low_structures:
            parts.append("with **Higher Highs** and **Higher Lows**")
        elif "LH" in high_structures and "LL" in low_structures:
            parts.append("with **Lower Highs** and **Lower Lows**")
        elif high_structures or low_structures:
            if high_structures:
                formatted_highs = [structure_names.get(s, s) for s in high_structures]
                parts.append(f"with {', '.join(formatted_highs)}")
            if low_structures:
                formatted_lows = [structure_names.get(s, s) for s in low_structures]
                parts.append(f"with {', '.join(formatted_lows)}")

        return " ".join(parts) if parts else None
    
    def _describe_event(self, event: StructureEvent) -> Optional[str]:
        """Generate event description"""
        direction_names = {
            'bullish': '**Bullish**',
            'bearish': '**Bearish**',
            'neutral': '**Neutral**'
        }
        direction_text = direction_names.get(event.direction.value, event.direction.value)

        if event.type == EventType.BOS:
            return f"Market showed a {direction_text} **Break of Structure**"
        elif event.type == EventType.CHOCH:
            return f"Market showed a {direction_text} **Shift in Direction**"

        return None
    
    def _describe_key_levels(self, current_price: float) -> Optional[str]:
        """Generate key levels description"""
        parts = []

        if self.context.nearest_support:
            support = self.context.nearest_support
            parts.append(f"**Support** at ~${support.price:,.0f}")

        if self.context.nearest_resistance:
            resistance = self.context.nearest_resistance
            parts.append(f"**Resistance** at ~${resistance.price:,.0f}")

        return ", ".join(parts) if parts else None
    
    def _get_recent_pattern(self) -> str:
        """Get recent swing pattern string"""
        swings = self.swings.get(self.timeframe, [])[-6:]
        return "→".join([s.structure.value for s in swings])
