"""
Market Phase Detection Module
Detects market phases using swing structure logic: Accumulation, Mark-Up, Distribution, Mark-Down

Uses:
- HH / HL / LH / LL structure
- BOS (Break of Structure)
- CHOCH (Change of Character)
- Macro swings only
"""

from typing import List, Dict, Optional, Any
from dataclasses import dataclass
from typing import TypedDict
import logging

logger = logging.getLogger(__name__)


# TypedDict for phase results
class PhaseResult(TypedDict, total=False):
    """Phase detection result structure"""
    type: str  # 'Accumulation', 'Mark-Up', 'Distribution', 'Mark-Down'
    startIndex: int  # Swing index where phase starts
    endIndex: int  # Swing index where phase ends
    confidence: float  # 0.0-1.0
    strength: float  # 0.0-1.0
    supportingSignals: Dict[str, Any]
    layer: str  # 'macro' or 'micro' - indicates which layer detected this phase


@dataclass
class PhaseConfig:
    """Configuration for phase detection"""
    verbose: bool = False
    lookback: int = 6  # Number of recent swings to analyze


def detect_market_phases(
    swings: List[Dict],
    chart_data: Optional[Dict] = None,
    config: Optional[PhaseConfig] = None,
    **kwargs
) -> List[PhaseResult]:
    """
    Detect market phases from swing points using structure-based logic
    
    Args:
        swings: List of swing objects with structure labels (HH, HL, LH, LL)
        chart_data: Chart data with OHLCV (optional, not used in structure-based detection)
        config: PhaseConfig object
        **kwargs: Configuration overrides
    
    Returns:
        List of PhaseResult objects (typically one phase for current market state)
    """
    if config is None:
        config = PhaseConfig()
    
    # Override config with kwargs
    for key, value in kwargs.items():
        if hasattr(config, key):
            setattr(config, key, value)
    
    if not swings or len(swings) < 2:
        if config.verbose:
            logger.warning("Not enough swings for phase detection")
        return []
    
    # Detect current market phase using structure logic
    phase_result = detect_market_phase(swings, config.lookback, config.verbose)
    
    if phase_result["phase"] == "unknown":
        return []
    
    # Convert to PhaseResult format
    # Find the swing indices that correspond to the recent lookback period
    macro_swings = [s for s in swings if s.get("swingType") == "macro"]
    
    if len(macro_swings) < config.lookback:
        return []
    
    # Get the indices of the recent swings used for detection
    recent_macro_swings = macro_swings[-config.lookback:]
    
    # Map back to original swing indices
    start_swing_idx = None
    end_swing_idx = None
    
    for orig_idx, swing in enumerate(swings):
        if swing.get("swingType") == "macro":
            if swing == recent_macro_swings[0]:
                start_swing_idx = orig_idx
            if swing == recent_macro_swings[-1]:
                end_swing_idx = orig_idx
    
    # Fallback: use last macro swing indices if mapping fails
    if start_swing_idx is None or end_swing_idx is None:
        macro_indices = [i for i, s in enumerate(swings) if s.get("swingType") == "macro"]
        if len(macro_indices) >= config.lookback:
            start_swing_idx = macro_indices[-config.lookback]
            end_swing_idx = macro_indices[-1]
        else:
            start_swing_idx = len(swings) - config.lookback if len(swings) >= config.lookback else 0
            end_swing_idx = len(swings) - 1
    
    # Convert phase name to match expected format
    phase_type_map = {
        "accumulation": "Accumulation",
        "markup": "Mark-Up",
        "distribution": "Distribution",
        "markdown": "Mark-Down"
    }
    
    phase_type = phase_type_map.get(phase_result["phase"], phase_result["phase"].title())
    
    return [{
        "type": phase_type,
        "startIndex": start_swing_idx,
        "endIndex": end_swing_idx,
        "confidence": phase_result["confidence"],
        "strength": phase_result["confidence"],
        "supportingSignals": {
            "reason": phase_result["reason"],
            "phase": phase_result["phase"]
        },
        "layer": "macro"  # This detection uses macro swings only
    }]


def detect_market_phase(
    swings: list,
    lookback: int = 6,
    verbose: bool = False
) -> Dict:
    """
    Detect current market phase using ONLY swing structure logic.
    
    Uses:
    - HH / HL / LH / LL
    - BOS
    - CHOCH
    - Macro swings only
    
    Args:
        swings: List of swing objects
        lookback: Number of recent swings to analyze
        verbose: Whether to log debug information
    
    Returns:
        {
            "phase": "accumulation" | "markup" | "distribution" | "markdown" | "unknown",
            "confidence": float (0–1),
            "reason": str
        }
    """
    # ---- FILTER MACRO SWINGS ONLY ----
    macro_swings = [
        s for s in swings
        if s.get("swingType") == "macro"
    ]

    if len(macro_swings) < lookback:
        if verbose:
            logger.warning(f"Not enough macro swings: {len(macro_swings)} < {lookback}")
        return {
            "phase": "unknown",
            "confidence": 0.0,
            "reason": "Not enough macro structure data"
        }

    recent = macro_swings[-lookback:]

    structures = [s.get("structure") for s in recent]
    bos_events = [s for s in recent if s.get("bos") or s.get("BOS")]
    choch_events = [s for s in recent if s.get("choch") or s.get("CHOCH")]

    if verbose:
        logger.info(f"Analyzing {len(recent)} macro swings")
        logger.info(f"Structures: {structures}")
        logger.info(f"BOS events: {len(bos_events)}, CHOCH events: {len(choch_events)}")

    # ---- COUNT STRUCTURE TYPES ----
    # Normalize structure labels (handle both uppercase and lowercase)
    hh = sum(1 for s in structures if s and s.upper() == "HH")
    hl = sum(1 for s in structures if s and s.upper() == "HL")
    lh = sum(1 for s in structures if s and s.upper() == "LH")
    ll = sum(1 for s in structures if s and s.upper() == "LL")

    if verbose:
        logger.info(f"Structure counts: HH={hh}, HL={hl}, LH={lh}, LL={ll}")

    # ---- LAST BOS DIRECTION ----
    last_bos = None
    for s in reversed(recent):
        if s.get("bos") or s.get("BOS"):
            if s.get("type") == "high":
                last_bos = "bullish"
            elif s.get("type") == "low":
                last_bos = "bearish"
            break

    if verbose:
        logger.info(f"Last BOS direction: {last_bos}")

    # ---- PHASE RULES ----

    # MARK-UP
    if (
        last_bos == "bullish" and
        hh >= 1 and
        hl >= 1 and
        len(choch_events) == 0
    ):
        confidence = min(1.0, (hh + hl) / lookback)
        reason = "Bullish BOS with HH + HL continuation"
        if verbose:
            logger.info(f"✅ Detected Mark-Up: {reason} (confidence: {confidence:.2f})")
        return {
            "phase": "markup",
            "confidence": confidence,
            "reason": reason
        }

    # MARK-DOWN
    if (
        last_bos == "bearish" and
        ll >= 1 and
        lh >= 1 and
        len(choch_events) == 0
    ):
        confidence = min(1.0, (ll + lh) / lookback)
        reason = "Bearish BOS with LL + LH continuation"
        if verbose:
            logger.info(f"✅ Detected Mark-Down: {reason} (confidence: {confidence:.2f})")
        return {
            "phase": "markdown",
            "confidence": confidence,
            "reason": reason
        }

    # DISTRIBUTION
    if (
        last_bos == "bullish" and
        lh >= 1 and
        len(choch_events) >= 1
    ):
        confidence = min(1.0, (lh + len(choch_events)) / lookback)
        reason = "Bullish structure weakened with LH + CHOCH"
        if verbose:
            logger.info(f"✅ Detected Distribution: {reason} (confidence: {confidence:.2f})")
        return {
            "phase": "distribution",
            "confidence": confidence,
            "reason": reason
        }

    # ACCUMULATION
    if (
        last_bos is None or
        (hh > 0 and ll > 0) or
        len(choch_events) >= 1
    ):
        reason = "Mixed structure, no sustained BOS"
        if verbose:
            logger.info(f"✅ Detected Accumulation: {reason}")
        return {
            "phase": "accumulation",
            "confidence": 0.6,
            "reason": reason
        }

    reason = "No dominant structural behavior"
    if verbose:
        logger.info(f"⚠️ Unknown phase: {reason}")
    return {
        "phase": "unknown",
        "confidence": 0.3,
        "reason": reason
    }
