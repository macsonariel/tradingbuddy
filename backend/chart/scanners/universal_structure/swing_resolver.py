"""backend.chart.scanners.universal_structure.swing_resolver

Swing Resolver: Labels swing structures and derives market-structure events.

This module handles:
1. Structure labeling: Assigns HH, HL, LH, LL labels to swing points
2. Event detection: Derives BOS, CHoCH events from labeled swings

Architecture:
- Receives raw swings from swing_scanner (id, type, price, timestamp)
- Labels swing structures (HH, HL, LH, LL)
- Detects structural events (BOS, CHoCH)

Event Detection Rules:
- BOS (Break of Structure): Continuation break in the same structural direction
  - Bullish BOS: HH breaks above previous high (bullish continuation)
  - Bearish BOS: LL breaks below previous low (bearish continuation)
- CHoCH (Change of Character): First confirmed break against previous structure
  - Bullish CHoCH: Break of protected high after bearish structure
  - Bearish CHoCH: Break of protected low after bullish structure

Version: 3.0 (Rich Event Objects)
"""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from datetime import datetime
from enum import Enum
import logging
from typing import Any, Dict, List, Optional, Set, Tuple

logger = logging.getLogger(__name__)


# ============================================================================
# TIMEFRAME HIERARCHY FOR INTERNAL/EXTERNAL CLASSIFICATION
# ============================================================================

# Maps a lower timeframe to its reference higher timeframe for external swings
# External swings on LTF are based on swing points from HTF
HTF_REFERENCE_MAP: Dict[str, str] = {
    "1m": "30m",      # 1 min looks to 30 min
    "5m": "1h",       # 5 min looks to 1 hour
    "15m": "4h",      # 15 min looks to 4 hour
    "30m": "4h",      # 30 min looks to 4 hour
    "1h": "1d",       # 1 hour looks to daily
    "4h": "1w",       # 4 hour looks to weekly
    "1d": "1M",       # Daily looks to monthly
    "1w": "3M",       # Weekly looks to quarterly (3 months)
}

# Maps current timeframe to higher timeframe for phase display overlay
# Used to show HTF phases on LTF charts for context
HTF_PHASE_DISPLAY_MAP: Dict[str, str] = {
    "5m": "15m",      # Show 15m phases on 5m chart
    "15m": "1h",      # Show 1h phases on 15m chart
    "1h": "4h",       # Show 4h phases on 1h chart
    "4h": "1d",       # Show 1d phases on 4h chart
    "1d": "1w",       # Show 1w phases on 1d chart
    "1w": "1M",       # Show 1M phases on 1w chart
}

# Timeframe to minutes mapping for calculations
TIMEFRAME_MINUTES: Dict[str, int] = {
    "1m": 1,
    "5m": 5,
    "15m": 15,
    "30m": 30,
    "1h": 60,
    "2h": 120,
    "4h": 240,
    "6h": 360,
    "12h": 720,
    "1d": 1440,
    "1w": 10080,
    "1M": 43200,
    "3M": 129600,  # ~90 days
}


# ============================================================================
# ENUMS
# ============================================================================

class EventType(str, Enum):
    BOS = "BOS"
    CHOCH = "CHoCH"


class Direction(str, Enum):
    BULLISH = "bullish"
    BEARISH = "bearish"


class StructureContext(str, Enum):
    BULLISH = "bullish"
    BEARISH = "bearish"
    RANGE = "range"


class Importance(str, Enum):
    MINOR = "minor"
    MAJOR = "major"


class SwingClass(str, Enum):
    """Classification of swing points relative to higher timeframe structure."""
    EXTERNAL = "external"  # Swing aligns with HTF swing level (defines range boundaries)
    INTERNAL = "internal"  # Swing is between HTF swing levels (inside the range)


# ============================================================================
# HELPERS
# ============================================================================

def _to_unix_seconds(ts: Any, fallback: Optional[int] = None) -> int:
    """Convert various timestamp formats to unix seconds."""
    if ts is None:
        return int(fallback or 0)
    if isinstance(ts, datetime):
        return int(ts.timestamp())
    if isinstance(ts, (int, float)):
        val = int(ts)
        return val // 1000 if val > 1_000_000_000_000 else val
    if isinstance(ts, str):
        try:
            dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
            return int(dt.timestamp())
        except Exception:
            try:
                val = int(ts)
                return val // 1000 if val > 1_000_000_000_000 else val
            except Exception:
                return int(fallback or 0)
    return int(fallback or 0)


def _swing_id(swing: Dict[str, Any]) -> Optional[str]:
    sid = swing.get("id")
    return str(sid) if sid else None


def _swing_type(swing: Dict[str, Any]) -> Optional[str]:
    st = swing.get("type")
    return st if st in ("high", "low") else None


def _swing_price(swing: Dict[str, Any]) -> Optional[float]:
    p = swing.get("price")
    try:
        return float(p) if p is not None else None
    except Exception:
        return None


def _swing_ts(swing: Dict[str, Any], fallback: int) -> int:
    return _to_unix_seconds(swing.get("timestamp"), fallback=fallback)


def _swing_structure(swing: Dict[str, Any]) -> Optional[str]:
    s = swing.get("structure")
    return str(s) if s is not None else None


def _swing_is_protected(swing: Dict[str, Any]) -> bool:
    """Check if a swing is marked as protected."""
    return swing.get("is_protected", False) is True


# ============================================================================
# INTERNAL/EXTERNAL SWING CLASSIFICATION
# ============================================================================

def classify_swings_internal_external(
    swings: List[Dict[str, Any]],
    htf_swings: Optional[List[Dict[str, Any]]],
    timeframe: str,
    price_tolerance_pct: float = 0.5,
    chart_data: Optional[Dict[str, Any]] = None,
    use_horizontal_scan: bool = True
) -> List[Dict[str, Any]]:
    """
    Classify swings as internal or external based on higher timeframe swing levels.
    
    External swings align with HTF swing prices (define range boundaries).
    Internal swings are between HTF levels (inside the trading range).
    
    TWO MATCHING MODES:
    1. Horizontal Scan (default, use_horizontal_scan=True):
       - For each HTF swing, scan forward in time to find the NEXT LTF swing
         of the same type (high/low) that matches by price
       - This accounts for the fact that HTF swings typically lag behind LTF swings
       - The matched LTF swing is the one that forms shortly AFTER the HTF swing
    
    2. Price Proximity (use_horizontal_scan=False):
       - Match by price proximity regardless of time
       - Legacy mode for backward compatibility
    
    Args:
        swings: List of LTF swings with id, type, price, timestamp, structure
        htf_swings: List of HTF swings to use as reference levels
        timeframe: The current (LTF) timeframe string
        price_tolerance_pct: Price tolerance as percentage (default 0.5%)
        chart_data: Optional chart data to calculate ATR for dynamic tolerance
        use_horizontal_scan: If True, use forward-time scan; if False, use price-only matching
    
    Returns:
        Swings with swing_class field added ("external" or "internal")
        and htf_level field for external swings (the matched HTF price)
    """
    # Initialize all swings as internal by default
    for swing in swings:
        swing["swing_class"] = SwingClass.INTERNAL.value
        swing["htf_level"] = None
        swing["htf_swing_id"] = None
    
    # If no HTF swings provided, all remain internal
    if not htf_swings or len(htf_swings) == 0:
        logger.debug(f"No HTF swings provided for {timeframe}, all swings marked internal")
        return swings
    
    # Calculate dynamic tolerance based on price range if possible
    tolerance_multiplier = price_tolerance_pct / 100.0
    
    # Use ATR-based tolerance if chart data available, otherwise use percentage
    atr_tolerance = None
    if chart_data:
        atr_tolerance = _calculate_atr_tolerance(chart_data)
    
    if use_horizontal_scan:
        # HORIZONTAL SCAN MODE: For each HTF swing, find the next LTF swing in time
        return _classify_with_horizontal_scan(
            swings, htf_swings, timeframe, tolerance_multiplier, atr_tolerance
        )
    else:
        # PRICE PROXIMITY MODE: Match by price regardless of time
        return _classify_with_price_proximity(
            swings, htf_swings, timeframe, tolerance_multiplier, atr_tolerance
        )


def _classify_with_horizontal_scan(
    swings: List[Dict[str, Any]],
    htf_swings: List[Dict[str, Any]],
    timeframe: str,
    tolerance_multiplier: float,
    atr_tolerance: Optional[float]
) -> List[Dict[str, Any]]:
    """
    Classify swings using HTF-centric best-match approach.
    
    For each HTF swing:
    1. Find ALL LTF swings that match by type and are within price tolerance
    2. Pick the BEST match based on price extremity:
       - For HTF lows (HL, LL): pick LTF swing with LOWEST price
       - For HTF highs (HH, LH): pick LTF swing with HIGHEST price
    3. Mark only that ONE LTF swing as external
    
    This ensures each HTF swing produces exactly 1 external LTF swing,
    and that the chosen LTF swing is the one that actually forms the HTF structure point.
    """
    # Sort LTF swings by timestamp
    sorted_swings = sorted(swings, key=lambda s: _swing_ts(s, fallback=0))
    
    # Sort HTF swings by timestamp
    sorted_htf = sorted(htf_swings, key=lambda s: _swing_ts(s, fallback=0))
    
    if len(sorted_htf) == 0:
        return swings
    
    # Track which LTF swings have been matched (1 LTF can only match 1 HTF)
    matched_ltf_ids: Set[str] = set()
    
    # For each HTF swing, find the best matching LTF swing
    for htf_idx, htf_swing in enumerate(sorted_htf):
        htf_type = htf_swing.get("type")
        htf_price = _swing_price(htf_swing)
        htf_ts = _swing_ts(htf_swing, fallback=0)
        htf_id = _swing_id(htf_swing)
        
        if htf_price is None or htf_type is None:
            continue
        
        # Calculate tolerance
        tolerance = atr_tolerance if atr_tolerance else htf_price * tolerance_multiplier
        
        # Determine the time window for this HTF swing
        # From previous HTF swing (or start) to next HTF swing (or end)
        prev_htf_ts = _swing_ts(sorted_htf[htf_idx - 1], fallback=0) if htf_idx > 0 else 0
        next_htf_ts = _swing_ts(sorted_htf[htf_idx + 1], fallback=float('inf')) if htf_idx < len(sorted_htf) - 1 else float('inf')
        
        # Find all LTF swings in the window that could match this HTF swing
        # Window: after previous HTF swing, up to (and including for trailing) next HTF swing
        candidate_swings = []
        for ltf_swing in sorted_swings:
            ltf_id = _swing_id(ltf_swing)
            
            # Skip if already matched to another HTF
            if ltf_id and ltf_id in matched_ltf_ids:
                continue
            
            # Must be same type (high matches high, low matches low)
            if ltf_swing.get("type") != htf_type:
                continue
            
            ltf_ts = _swing_ts(ltf_swing, fallback=0)
            ltf_price = _swing_price(ltf_swing)
            
            if ltf_price is None:
                continue
            
            # LTF swing must be in the appropriate time window
            # For segment boundaries, include swings from prev_htf_ts to next_htf_ts
            if ltf_ts <= prev_htf_ts or ltf_ts > next_htf_ts:
                continue
            
            # Check price proximity
            if abs(ltf_price - htf_price) <= tolerance:
                candidate_swings.append(ltf_swing)
        
        if not candidate_swings:
            continue
        
        # Pick the BEST match based on price extremity
        # For lows (HL, LL): pick the LOWEST price
        # For highs (HH, LH): pick the HIGHEST price
        if htf_type == "low":
            best_match = min(candidate_swings, key=lambda s: _swing_price(s) or float('inf'))
        else:  # htf_type == "high"
            best_match = max(candidate_swings, key=lambda s: _swing_price(s) or float('-inf'))
        
        # Mark the best match as external
        best_match["swing_class"] = SwingClass.EXTERNAL.value
        best_match["htf_level"] = htf_price
        best_match["htf_swing_id"] = htf_id
        
        ltf_id = _swing_id(best_match)
        if ltf_id:
            matched_ltf_ids.add(ltf_id)
        
        logger.debug(
            f"External {htf_type}: HTF price={htf_price:.2f} "
            f"-> Best LTF price={_swing_price(best_match):.2f} "
            f"(from {len(candidate_swings)} candidates)"
        )
    
    # Log summary
    external_count = sum(1 for s in swings if s.get("swing_class") == SwingClass.EXTERNAL.value)
    internal_count = len(swings) - external_count
    logger.info(
        f"Swing classification (HTF-centric) for {timeframe}: "
        f"{external_count} external, {internal_count} internal "
        f"(from {len(sorted_htf)} HTF swings)"
    )
    
    return swings


def _classify_with_price_proximity(
    swings: List[Dict[str, Any]],
    htf_swings: List[Dict[str, Any]],
    timeframe: str,
    tolerance_multiplier: float,
    atr_tolerance: Optional[float]
) -> List[Dict[str, Any]]:
    """
    Classify swings using price proximity only (legacy mode).
    Matches LTF swings to HTF swings by closest price within tolerance.
    """
    # Separate HTF swings by type
    htf_highs = [s for s in htf_swings if s.get("type") == "high"]
    htf_lows = [s for s in htf_swings if s.get("type") == "low"]
    
    # Sort HTF swings by price for efficient matching
    htf_highs_sorted = sorted(htf_highs, key=lambda s: _swing_price(s) or 0, reverse=True)
    htf_lows_sorted = sorted(htf_lows, key=lambda s: _swing_price(s) or 0)
    
    # Track which HTF swings have been matched to avoid duplicates
    matched_htf_ids: Set[str] = set()
    
    for swing in swings:
        swing_type = swing.get("type")
        swing_price = _swing_price(swing)
        
        if swing_price is None:
            continue
        
        # Determine tolerance for this price level
        if atr_tolerance:
            tolerance = atr_tolerance
        else:
            tolerance = swing_price * tolerance_multiplier
        
        # Match highs with HTF highs, lows with HTF lows
        htf_candidates = htf_highs_sorted if swing_type == "high" else htf_lows_sorted
        
        best_match: Optional[Dict[str, Any]] = None
        best_distance = float('inf')
        
        for htf_swing in htf_candidates:
            htf_id = _swing_id(htf_swing)
            if htf_id and htf_id in matched_htf_ids:
                continue  # Already matched
            
            htf_price = _swing_price(htf_swing)
            if htf_price is None:
                continue
            
            distance = abs(swing_price - htf_price)
            
            # Check if within tolerance
            if distance <= tolerance and distance < best_distance:
                best_match = htf_swing
                best_distance = distance
        
        # If we found a match, mark as external
        if best_match:
            swing["swing_class"] = SwingClass.EXTERNAL.value
            swing["htf_level"] = _swing_price(best_match)
            swing["htf_swing_id"] = _swing_id(best_match)
            htf_id = _swing_id(best_match)
            if htf_id:
                matched_htf_ids.add(htf_id)
            logger.debug(
                f"External {swing_type}: LTF price={swing_price:.2f} "
                f"matched HTF level={swing['htf_level']:.2f} "
                f"(distance={best_distance:.4f}, tolerance={tolerance:.4f})"
            )
    
    # Log summary
    external_count = sum(1 for s in swings if s.get("swing_class") == SwingClass.EXTERNAL.value)
    internal_count = len(swings) - external_count
    logger.info(
        f"Swing classification (price proximity) for {timeframe}: "
        f"{external_count} external, {internal_count} internal "
        f"(from {len(htf_swings)} HTF swings)"
    )
    
    return swings
    
    return swings


def _calculate_atr_tolerance(chart_data: Dict[str, Any], period: int = 14) -> Optional[float]:
    """
    Calculate ATR (Average True Range) for dynamic price tolerance.
    Returns ATR value or None if insufficient data.
    """
    highs = chart_data.get("high", [])
    lows = chart_data.get("low", [])
    closes = chart_data.get("close", [])
    
    if not highs or not lows or not closes:
        return None
    
    n = min(len(highs), len(lows), len(closes))
    if n < period + 1:
        return None
    
    true_ranges = []
    for i in range(1, n):
        try:
            h = float(highs[i])
            l = float(lows[i])
            prev_c = float(closes[i - 1])
            tr = max(h - l, abs(h - prev_c), abs(l - prev_c))
            true_ranges.append(tr)
        except (ValueError, TypeError):
            continue
    
    if len(true_ranges) < period:
        return None
    
    # Simple moving average of TR
    atr = sum(true_ranges[-period:]) / period
    return atr


def get_htf_for_timeframe(timeframe: str) -> Optional[str]:
    """
    Get the higher timeframe reference for a given timeframe.
    
    Args:
        timeframe: The lower timeframe (e.g., "5m", "1h")
    
    Returns:
        The HTF to use for external swing reference, or None if no mapping
    """
    return HTF_REFERENCE_MAP.get(timeframe)


# ============================================================================
# STRUCTURE LABELING
# ============================================================================

def label_swing_structures(swings: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Label swing points with market structure patterns (HH, HL, LH, LL)
    and mark protected swings.
    
    Protected swing rules:
    - A LOW becomes protected when a subsequent HH breaks the previous high
    - A HIGH becomes protected when a subsequent LL breaks the previous low
    - Only one low and one high can be protected at a time (most recent)
    - When a new swing becomes protected, the previous protected swing of
      the same type loses its protection
    
    Args:
        swings: List of swings with id, type, price, timestamp
    
    Returns:
        Swings with structure labels and is_protected field added
    """
    # Initialize all swings with is_protected = False
    for s in swings:
        s["is_protected"] = False
    
    if len(swings) < 2:
        for s in swings:
            if s.get("type") == "high":
                s["structure"] = "H"
            elif s.get("type") == "low":
                s["structure"] = "L"
        return swings
    
    # Separate highs and lows while maintaining order info
    highs = [s for s in swings if s.get("type") == "high"]
    lows = [s for s in swings if s.get("type") == "low"]
    
    # Label highs structure
    for i, high in enumerate(highs):
        if i == 0:
            high["structure"] = "H"
        else:
            prev_high = highs[i - 1]
            current_price = high.get("price")
            prev_price = prev_high.get("price")
            if current_price is not None and prev_price is not None:
                if current_price > prev_price:
                    high["structure"] = "HH"
                elif current_price < prev_price:
                    high["structure"] = "LH"
                else:
                    high["structure"] = "EH"
    
    # Label lows structure
    for i, low in enumerate(lows):
        if i == 0:
            low["structure"] = "L"
        else:
            prev_low = lows[i - 1]
            current_price = low.get("price")
            prev_price = prev_low.get("price")
            if current_price is not None and prev_price is not None:
                if current_price < prev_price:
                    low["structure"] = "LL"
                elif current_price > prev_price:
                    low["structure"] = "HL"
                else:
                    low["structure"] = "EL"
    
    # Now mark protected swings
    # We need to process swings in chronological order to track protection
    sorted_swings = sorted(swings, key=lambda s: _swing_ts(s, fallback=0))
    
    current_protected_low_id: Optional[str] = None
    current_protected_high_id: Optional[str] = None
    last_low: Optional[Dict[str, Any]] = None
    last_high: Optional[Dict[str, Any]] = None
    
    for swing in sorted_swings:
        stype = swing.get("type")
        struct = swing.get("structure")
        sid = _swing_id(swing)
        
        if stype == "high":
            # When HH forms, the last low becomes protected
            if struct == "HH" and last_low is not None:
                # Clear previous protected low
                if current_protected_low_id:
                    for s in swings:
                        if _swing_id(s) == current_protected_low_id:
                            s["is_protected"] = False
                            break
                # Mark new protected low
                last_low["is_protected"] = True
                current_protected_low_id = _swing_id(last_low)
            
            last_high = swing
            
        elif stype == "low":
            # When LL forms, the last high becomes protected
            if struct == "LL" and last_high is not None:
                # Clear previous protected high
                if current_protected_high_id:
                    for s in swings:
                        if _swing_id(s) == current_protected_high_id:
                            s["is_protected"] = False
                            break
                # Mark new protected high
                last_high["is_protected"] = True
                current_protected_high_id = _swing_id(last_high)
            
            last_low = swing
    
    return swings


# ============================================================================
# CLOSE LOOKUP
# ============================================================================

def _build_close_lookup(chart_data: Dict[str, Any]) -> Dict[int, float]:
    """Build a timestamp(second)->close lookup from chart data."""
    lookup: Dict[int, float] = {}
    if not isinstance(chart_data, dict):
        return lookup

    xs = chart_data.get("x")
    closes = chart_data.get("close")
    if not isinstance(xs, list) or not isinstance(closes, list):
        return lookup

    n = min(len(xs), len(closes))
    for i in range(n):
        ts = _to_unix_seconds(xs[i])
        try:
            lookup[ts] = float(closes[i])
        except Exception:
            continue
    return lookup


def _get_trigger_close(
    swing: Dict[str, Any],
    *,
    close_lookup: Optional[Dict[int, float]] = None,
    fallback_ts: Optional[int] = None,
) -> Optional[float]:
    ts = _to_unix_seconds(swing.get("timestamp"), fallback=fallback_ts)
    if close_lookup is None:
        return None
    val = close_lookup.get(ts)
    try:
        return float(val) if val is not None else None
    except Exception:
        return None


# ============================================================================
# RICH EVENT DATACLASS
# ============================================================================

@dataclass
class StructureContextInfo:
    """Context describing the structure transition."""
    from_structure: str  # "bullish" | "bearish" | "range"
    to_structure: str    # "bullish" | "bearish"

    def to_dict(self) -> Dict[str, str]:
        return {
            "from": self.from_structure,
            "to": self.to_structure
        }


@dataclass
class StructureEvent:
    """A rich structural event derived from swings."""

    # Core identification
    id: str
    type: str  # "BOS" | "CHoCH"
    direction: str  # "bullish" | "bearish"
    tf: str
    timestamp: int

    # Swing references
    trigger_swing_id: str
    broken_swing_id: Optional[str]
    level: float  # The price level that was broken

    # Structure context
    structure_context: StructureContextInfo

    # Importance and confidence
    importance: str  # "minor" | "major"
    confidence: float  # 0.0 to 1.0

    # Additional metadata
    trigger_price: float
    broken_price: Optional[float]
    label: str
    impulse_strength: float = 0.0  # Percentage break distance (e.g., 2.5 = 2.5% break)

    # Legacy aliases for backward compatibility
    @property
    def event_type(self) -> str:
        return self.type

    @property
    def event_id(self) -> str:
        return self.id

    @property
    def new_price(self) -> float:
        return self.trigger_price

    @property
    def price(self) -> float:
        return self.trigger_price

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "type": self.type,
            "direction": self.direction,
            "tf": self.tf,
            "timestamp": self.timestamp,
            "trigger_swing_id": self.trigger_swing_id,
            "broken_swing_id": self.broken_swing_id,
            "level": self.level,
            "structure_context": self.structure_context.to_dict(),
            "importance": self.importance,
            "confidence": self.confidence,
            "trigger_price": self.trigger_price,
            "broken_price": self.broken_price,
            "label": self.label,
            "impulse_strength": self.impulse_strength,
        }


# ============================================================================
# STRUCTURE STATE TRACKER
# ============================================================================

@dataclass
class StructureState:
    """Tracks the current market structure state for event detection.
    
    Protected swings are marked with is_protected=True on each swing by
    label_swing_structures(). This class also tracks the currently active
    protected low/high for CHoCH detection.
    """
    
    # Current dominant structure
    current_structure: str = "range"  # "bullish" | "bearish" | "range"
    
    # Last significant swings (for structure comparison)
    last_high: Optional[Dict[str, Any]] = None
    last_low: Optional[Dict[str, Any]] = None
    prev_high: Optional[Dict[str, Any]] = None
    prev_low: Optional[Dict[str, Any]] = None
    
    # Currently protected swings (for CHoCH detection)
    # These are set when we encounter a swing with is_protected=True
    protected_low: Optional[Dict[str, Any]] = None
    protected_high: Optional[Dict[str, Any]] = None
    
    # Swing history for context
    recent_highs: List[Dict[str, Any]] = field(default_factory=list)
    recent_lows: List[Dict[str, Any]] = field(default_factory=list)
    
    # Count for structure determination
    consecutive_hh_hl: int = 0
    consecutive_lh_ll: int = 0
    
    def update_structure(self) -> None:
        """Update current_structure based on recent swing patterns."""
        if self.consecutive_hh_hl >= 2 and self.consecutive_lh_ll == 0:
            self.current_structure = "bullish"
        elif self.consecutive_lh_ll >= 2 and self.consecutive_hh_hl == 0:
            self.current_structure = "bearish"
        elif self.consecutive_hh_hl == 0 and self.consecutive_lh_ll == 0:
            self.current_structure = "range"


# ============================================================================
# CONFIG
# ============================================================================

@dataclass
class SwingResolverConfig:
    # Enabled detectors
    detect_bos: bool = True
    detect_choch: bool = True

    # BOS rules (MORE LENIENT - don't require structure labels)
    bos_require_structure_label: bool = False  # Changed from True

    # Confirmation (MORE LENIENT - close confirmation optional)
    require_close_confirmation: bool = False  # Changed from True

    # Confidence scoring
    base_confidence: float = 0.65  # Slightly lower base (was 0.7)
    confirmation_bonus: float = 0.20  # Higher bonus when confirmed (was 0.15)
    strong_structure_bonus: float = 0.15  # Higher structure bonus (was 0.1)

    # Storage & output
    max_events_stored: int = 2000
    deduplicate_events: bool = True
    verbose: bool = False


# ============================================================================
# CORE EVENT DETECTION
# ============================================================================

def _calculate_confidence(
    event_type: str,
    direction: str,
    state: StructureState,
    has_close_confirmation: bool,
    config: SwingResolverConfig,
) -> float:
    """Calculate confidence score for an event."""
    confidence = config.base_confidence
    
    # Bonus for close confirmation
    if has_close_confirmation:
        confidence += config.confirmation_bonus
    
    # Bonus for strong structure context
    if event_type == "BOS":
        if direction == "bullish" and state.consecutive_hh_hl >= 2:
            confidence += config.strong_structure_bonus
        elif direction == "bearish" and state.consecutive_lh_ll >= 2:
            confidence += config.strong_structure_bonus
    elif event_type == "CHoCH":
        # CHoCH after strong opposing structure is more significant
        if direction == "bullish" and state.consecutive_lh_ll >= 2:
            confidence += config.strong_structure_bonus
        elif direction == "bearish" and state.consecutive_hh_hl >= 2:
            confidence += config.strong_structure_bonus
    
    return min(1.0, confidence)


def _determine_importance(
    event_type: str,
    direction: str,
    state: StructureState,
    swing_structure: Optional[str],
) -> str:
    """Determine if event is major or minor."""
    # CHoCH is always major (structure reversal)
    if event_type == "CHoCH":
        return "major"
    
    # BOS importance based on structure strength
    if event_type == "BOS":
        if direction == "bullish":
            # Major if continuing strong bullish structure
            if state.consecutive_hh_hl >= 2:
                return "major"
        elif direction == "bearish":
            # Major if continuing strong bearish structure
            if state.consecutive_lh_ll >= 2:
                return "major"
    
    return "minor"


def _find_break_candle(
    chart_data: Optional[Dict[str, Any]],
    broken_swing_ts: int,
    trigger_swing_ts: int,
    broken_price: float,
    is_bullish_break: bool
) -> tuple[Optional[int], Optional[float]]:
    """
    Find the exact candle that broke the structure level.
    
    Args:
        chart_data: Chart data with x, close, high, low arrays
        broken_swing_ts: Timestamp of the swing that was broken
        trigger_swing_ts: Timestamp of the swing that triggered the break
        broken_price: Price level that was broken
        is_bullish_break: True for bullish break (close above), False for bearish (close below)
    
    Returns:
        Tuple of (break_timestamp, break_close_price) or (None, None) if not found
    """
    if not chart_data:
        return None, None
    
    xs = chart_data.get("x", [])
    closes = chart_data.get("close", [])
    highs = chart_data.get("high", [])
    lows = chart_data.get("low", [])
    
    if not xs or not closes:
        return None, None
    
    # Find candles between the broken swing and trigger swing
    for i in range(len(xs)):
        candle_ts = _to_unix_seconds(xs[i])
        
        # Only look at candles after the broken swing and up to/including trigger swing
        if candle_ts <= broken_swing_ts or candle_ts > trigger_swing_ts:
            continue
        
        close_price = float(closes[i]) if i < len(closes) else None
        if close_price is None:
            continue
        
        # Check if this candle's close broke the level
        if is_bullish_break:
            # Bullish break: close above the broken high
            if close_price > broken_price:
                return candle_ts, close_price
        else:
            # Bearish break: close below the broken low
            if close_price < broken_price:
                return candle_ts, close_price
    
    return None, None


def detect_structure_events(
    swings: List[Dict[str, Any]],
    timeframe: str,
    *,
    config: SwingResolverConfig,
    close_lookup: Optional[Dict[int, float]] = None,
    chart_data: Optional[Dict[str, Any]] = None,
) -> List[StructureEvent]:
    """
    Detect BOS and CHoCH events from labeled swings.
    
    Events are registered at the CANDLE that breaks structure (closes above/below),
    not at the swing that triggers the detection.
    
    Rules:
    - BOS (Break of Structure): Continuation break in same direction
      - Bullish BOS: HH breaks previous high in bullish structure
      - Bearish BOS: LL breaks previous low in bearish structure
    - CHoCH (Change of Character): First break against structure
      - Bullish CHoCH: Break of protected high after bearish structure
      - Bearish CHoCH: Break of protected low after bullish structure
    
    Protected swing approach:
    - In bullish structure, swing LOW becomes protected when HH forms
    - In bearish structure, swing HIGH becomes protected when LL forms
    - Breaking protected level = CHoCH (structure reversal)
    """
    
    events: List[StructureEvent] = []
    state = StructureState()
    now_fallback = int(datetime.now().timestamp())

    for swing in swings:
        sid = _swing_id(swing)
        stype = _swing_type(swing)
        price = _swing_price(swing)
        
        if sid is None or stype is None or price is None:
            continue
        
        ts = _swing_ts(swing, fallback=now_fallback)
        struct = _swing_structure(swing)
        
        # Get close for confirmation
        trigger_close = _get_trigger_close(
            swing, close_lookup=close_lookup, fallback_ts=ts
        )
        has_close_confirmation = trigger_close is not None

        if stype == "high":
            # Track structure counts for confidence scoring
            if struct == "HH":
                state.consecutive_hh_hl += 1
                state.consecutive_lh_ll = 0
            elif struct == "LH":
                state.consecutive_hh_hl = 0
            
            # Check for bullish break (price > prev high)
            if state.prev_high is not None and price > _swing_price(state.prev_high):
                prev_id = _swing_id(state.prev_high)
                prev_price = _swing_price(state.prev_high)
                
                if prev_id and prev_price:
                    # Check if valid based on structure label
                    is_valid_break = (
                        not config.bos_require_structure_label or struct == "HH"
                    )
                    
                    # Check close confirmation
                    if config.require_close_confirmation:
                        if trigger_close is None or trigger_close <= prev_price:
                            is_valid_break = False
                    
                    if is_valid_break:
                        # Determine if CHoCH or BOS
                        is_choch = False
                        prev_struct = _swing_structure(state.prev_high)
                        
                        # CHoCH conditions:
                        # 1. Breaking the currently protected high
                        # 2. HL formed and breaking LH (early reversal)
                        if config.detect_choch:
                            # Check if we're breaking the protected high
                            if state.protected_high is not None:
                                protected_price = _swing_price(state.protected_high)
                                if protected_price and price > protected_price:
                                    is_choch = True
                            
                            # Early reversal: HL + break of LH
                            last_low_struct = _swing_structure(state.last_low) if state.last_low else None
                            if prev_struct == "LH" and last_low_struct == "HL":
                                is_choch = True
                        
                        event_type = "CHoCH" if is_choch else "BOS"
                        
                        # For CHoCH, use the protected high as the broken swing
                        broken_swing = state.protected_high if is_choch and state.protected_high else state.prev_high
                        broken_id = _swing_id(broken_swing)
                        broken_price = _swing_price(broken_swing)
                        
                        if (event_type == "CHoCH" and config.detect_choch) or \
                           (event_type == "BOS" and config.detect_bos):
                            
                            # Find the exact candle that broke the structure
                            broken_swing_ts = _swing_ts(broken_swing, fallback=0)
                            break_candle_ts, break_candle_close = _find_break_candle(
                                chart_data,
                                broken_swing_ts,
                                ts,  # trigger swing timestamp
                                broken_price or prev_price,
                                is_bullish_break=True
                            )
                            
                            # Use break candle timestamp/price if found, otherwise fall back to trigger swing
                            event_timestamp = break_candle_ts if break_candle_ts else ts
                            event_price = break_candle_close if break_candle_close else price
                            
                            # Determine structure context
                            from_structure = state.current_structure
                            to_structure = "bullish"
                            
                            confidence = _calculate_confidence(
                                event_type, "bullish", state,
                                has_close_confirmation, config
                            )
                            importance = _determine_importance(
                                event_type, "bullish", state, struct
                            )
                            
                            label = f"{event_type}↑"
                            event_id = f"{timeframe}_{event_type}_bull_{event_timestamp}_{sid}"
                            
                            # Calculate impulse strength (percentage break)
                            impulse_strength = 0.0
                            if broken_price or prev_price:
                                break_distance = abs(event_price - (broken_price or prev_price))
                                impulse_strength = (break_distance / (broken_price or prev_price)) * 100
                            
                            events.append(StructureEvent(
                                id=event_id,
                                type=event_type,
                                direction="bullish",
                                tf=timeframe,
                                timestamp=event_timestamp,
                                trigger_swing_id=sid,
                                broken_swing_id=broken_id,
                                level=broken_price or prev_price,
                                structure_context=StructureContextInfo(
                                    from_structure=from_structure,
                                    to_structure=to_structure
                                ),
                                importance=importance,
                                confidence=confidence,
                                trigger_price=event_price,
                                broken_price=broken_price or prev_price,
                                label=label,
                                impulse_strength=impulse_strength,
                            ))
                            
                            # Update structure after CHoCH - clear protected high
                            if event_type == "CHoCH":
                                state.current_structure = "bullish"
                                state.protected_high = None
            
            # Update protected high tracking - if this swing is marked protected
            if _swing_is_protected(swing):
                state.protected_high = swing.copy()
            
            # Update state
            state.prev_high = state.last_high
            state.last_high = swing.copy()
            state.recent_highs.append(swing.copy())
            if len(state.recent_highs) > 10:
                state.recent_highs.pop(0)
            state.update_structure()

        elif stype == "low":
            # Track structure counts for confidence scoring
            if struct == "LL":
                state.consecutive_lh_ll += 1
                state.consecutive_hh_hl = 0
            elif struct == "HL":
                state.consecutive_lh_ll = 0
            
            # Check for bearish break (price < prev low) OR protected low raid
            # A protected low raid is when price breaks below the protected low level
            protected_low_raided = False
            if config.detect_choch and state.protected_low is not None:
                protected_price = _swing_price(state.protected_low)
                if protected_price and price < protected_price:
                    protected_low_raided = True
            
            # Check for break of prev low OR protected low
            if state.prev_low is not None and price < _swing_price(state.prev_low):
                prev_id = _swing_id(state.prev_low)
                prev_price = _swing_price(state.prev_low)
                
                if prev_id and prev_price:
                    # Check if valid based on structure label
                    is_valid_break = (
                        not config.bos_require_structure_label or struct == "LL"
                    )
                    
                    # Check close confirmation
                    if config.require_close_confirmation:
                        if trigger_close is None or trigger_close >= prev_price:
                            is_valid_break = False
                    
                    if is_valid_break:
                        # Determine if CHoCH or BOS
                        # CHoCH: Breaking the protected low (raid of protected level)
                        is_choch = protected_low_raided
                        
                        event_type = "CHoCH" if is_choch else "BOS"
                        
                        # For CHoCH, use the protected low as the broken swing
                        broken_swing = state.protected_low if is_choch and state.protected_low else state.prev_low
                        broken_id = _swing_id(broken_swing)
                        broken_price = _swing_price(broken_swing)
                        
                        if (event_type == "CHoCH" and config.detect_choch) or \
                           (event_type == "BOS" and config.detect_bos):
                            
                            # Find the exact candle that broke the structure
                            broken_swing_ts = _swing_ts(broken_swing, fallback=0)
                            break_candle_ts, break_candle_close = _find_break_candle(
                                chart_data,
                                broken_swing_ts,
                                ts,  # trigger swing timestamp
                                broken_price or prev_price,
                                is_bullish_break=False
                            )
                            
                            # Use break candle timestamp/price if found, otherwise fall back to trigger swing
                            event_timestamp = break_candle_ts if break_candle_ts else ts
                            event_price = break_candle_close if break_candle_close else price
                            
                            # Determine structure context
                            from_structure = state.current_structure
                            to_structure = "bearish"
                            
                            confidence = _calculate_confidence(
                                event_type, "bearish", state,
                                has_close_confirmation, config
                            )
                            importance = _determine_importance(
                                event_type, "bearish", state, struct
                            )
                            
                            label = f"{event_type}↓"
                            event_id = f"{timeframe}_{event_type}_bear_{event_timestamp}_{sid}"
                            
                            # Calculate impulse strength (percentage break)
                            impulse_strength = 0.0
                            if broken_price or prev_price:
                                break_distance = abs((broken_price or prev_price) - event_price)
                                impulse_strength = (break_distance / (broken_price or prev_price)) * 100
                            
                            events.append(StructureEvent(
                                id=event_id,
                                type=event_type,
                                direction="bearish",
                                tf=timeframe,
                                timestamp=event_timestamp,
                                trigger_swing_id=sid,
                                broken_swing_id=broken_id,
                                level=broken_price or prev_price,
                                structure_context=StructureContextInfo(
                                    from_structure=from_structure,
                                    to_structure=to_structure
                                ),
                                importance=importance,
                                confidence=confidence,
                                trigger_price=event_price,
                                broken_price=broken_price or prev_price,
                                label=label,
                                impulse_strength=impulse_strength,
                            ))
                            
                            # Update structure after CHoCH - clear protected low
                            if event_type == "CHoCH":
                                state.current_structure = "bearish"
                                state.protected_low = None
            
            # Update protected low tracking - if this swing is marked protected
            if _swing_is_protected(swing):
                state.protected_low = swing.copy()
            
            # Update state
            state.prev_low = state.last_low
            state.last_low = swing.copy()
            state.recent_lows.append(swing.copy())
            if len(state.recent_lows) > 10:
                state.recent_lows.pop(0)
            state.update_structure()

    return events


# ============================================================================
# LEGACY FUNCTION (backward compatibility)
# ============================================================================

def detect_bos_events(
    swings: List[Dict[str, Any]],
    timeframe: str,
    *,
    require_structure_label: bool = True,
) -> List[StructureEvent]:
    """Legacy function for BOS-only detection. Use detect_structure_events instead."""
    config = SwingResolverConfig(
        detect_bos=True,
        detect_choch=False,
        bos_require_structure_label=require_structure_label,
        require_close_confirmation=False,
    )
    return detect_structure_events(swings, timeframe, config=config)


# ============================================================================
# STATEFUL RESOLVER CLASS
# ============================================================================

class SwingResolver:
    """Stateful scanner: compare current swings to previous swings and emit new events."""

    def __init__(self, config: Optional[SwingResolverConfig] = None):
        self.config = config or SwingResolverConfig()
        self.previous_state: Dict[str, List[Dict[str, Any]]] = {}
        self.all_events: List[StructureEvent] = []
        self._emitted_ids: Set[str] = set()

    def process_scan(
        self,
        swings_by_tf: Dict[str, List[Dict[str, Any]]],
        timestamp: Optional[int] = None,
        chart_data_by_tf: Optional[Dict[str, Dict[str, Any]]] = None,
    ) -> List[StructureEvent]:
        """Process a scan and return only *newly emitted* events.

        We consider an event "new" when its trigger swing is newly observed
        compared to the previous scan for that timeframe.
        """
        scan_ts = (
            int(timestamp)
            if isinstance(timestamp, (int, float))
            else int(datetime.now().timestamp())
        )
        emitted: List[StructureEvent] = []

        for tf, current_swings in (swings_by_tf or {}).items():
            if not current_swings:
                self.previous_state[tf] = []
                continue

            # Label swing structures
            current_swings = label_swing_structures(current_swings)

            prev_swings = self.previous_state.get(tf, [])
            prev_ids = {s.get("id") for s in prev_swings if s.get("id")}
            new_trigger_ids = {
                s.get("id")
                for s in current_swings
                if s.get("id") and s.get("id") not in prev_ids
            }

            # Build close lookup
            close_lookup = None
            tf_chart = None
            if chart_data_by_tf and isinstance(chart_data_by_tf, dict):
                tf_chart = chart_data_by_tf.get(tf)
                if isinstance(tf_chart, dict):
                    close_lookup = _build_close_lookup(tf_chart)

            # Detect events
            tf_events = detect_structure_events(
                current_swings,
                tf,
                config=self.config,
                close_lookup=close_lookup,
                chart_data=tf_chart,
            )

            # Emit only events triggered by newly observed swings
            for ev in tf_events:
                if ev.trigger_swing_id not in new_trigger_ids:
                    continue
                if self.config.deduplicate_events and ev.id in self._emitted_ids:
                    continue

                self._emitted_ids.add(ev.id)
                emitted.append(ev)
                self.all_events.append(ev)

            # Update state for tf
            self.previous_state[tf] = current_swings

        # Cap memory
        if len(self.all_events) > self.config.max_events_stored:
            overflow = len(self.all_events) - self.config.max_events_stored
            self.all_events = self.all_events[overflow:]

            if self.config.deduplicate_events:
                self._emitted_ids = {e.id for e in self.all_events}

        if self.config.verbose:
            logger.info(
                "SwingResolver scan emitted %s event(s) across %s TF(s)",
                len(emitted),
                len(swings_by_tf or {}),
            )

        return emitted

    def get_events(
        self,
        tf: Optional[str] = None,
        event_type: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> List[StructureEvent]:
        events = self.all_events
        if tf:
            events = [e for e in events if e.tf == tf]
        if event_type:
            events = [e for e in events if e.type == event_type]
        if limit:
            events = events[-int(limit):]
        return events

    def get_latest_event(self, tf: Optional[str] = None) -> Optional[StructureEvent]:
        events = self.get_events(tf=tf, limit=1)
        return events[0] if events else None

    def clear_state(self, tf: Optional[str] = None) -> None:
        if tf:
            self.previous_state.pop(tf, None)
        else:
            self.previous_state.clear()

    def clear_events(self) -> None:
        self.all_events.clear()
        self._emitted_ids.clear()


# ============================================================================
# CONVENIENCE FUNCTION
# ============================================================================

def process_scanner_output(
    scanner_output: Dict[str, List[Dict[str, Any]]],
    resolver: Optional[SwingResolver] = None,
    timestamp: Optional[int] = None,
    chart_data_by_tf: Optional[Dict[str, Dict[str, Any]]] = None,
) -> List[StructureEvent]:
    """Process swing scanner output and return events."""
    if resolver is None:
        resolver = SwingResolver()
    return resolver.process_scan(scanner_output, timestamp, chart_data_by_tf=chart_data_by_tf)


# ============================================================================
# EXPORTS
# ============================================================================

__all__ = [
    "StructureEvent",
    "StructureContextInfo",
    "StructureState",
    "SwingResolverConfig",
    "SwingResolver",
    "EventType",
    "Direction",
    "StructureContext",
    "Importance",
    "label_swing_structures",
    "detect_bos_events",
    "detect_structure_events",
    "process_scanner_output",
]
