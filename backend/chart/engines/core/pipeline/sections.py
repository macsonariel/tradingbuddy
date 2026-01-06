"""Structural Sections - Layer 2 of analysis pipeline.

Segments the chart by structure, not by time.
Each section has a type, boundaries, and context.
"""
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional, Dict, Any

from backend.chart.engines.core.schemas import SwingPoint, Leg, StructureBreak, CharacterChange
from backend.chart.engines.core.pipeline.skeleton import StructureSkeleton


class SectionType(Enum):
    """Types of structural sections."""
    IMPULSE = "impulse"           # External leg expansion
    CORRECTION = "correction"     # Pullback inside structure
    RANGE = "range"               # Equal highs/lows
    TRANSITION = "transition"     # CHoCH zone - character change
    UNKNOWN = "unknown"


@dataclass
class StructuralSection:
    """A structure-bounded segment of the chart.
    
    Sections are NOT defined by time, but by structural events.
    Each section contains internal structure that is analyzed separately.
    """
    section_id: int
    section_type: SectionType
    
    # Boundaries (candle indices)
    start_index: int
    end_index: int
    
    # Defining events
    start_event: str = ""  # e.g., "external_low", "bos_up"
    end_event: str = ""    # e.g., "external_high", "choch_down"
    
    # Structural context from parent skeleton
    skeleton_bias: str = "neutral"
    parent_range: tuple = (0.0, 0.0)
    
    # Internal structure (populated by Layer 3)
    internal_swings: List[SwingPoint] = field(default_factory=list)
    internal_breaks: List[StructureBreak] = field(default_factory=list)
    
    # Analysis results
    direction: str = ""  # bullish | bearish
    momentum: str = ""   # impulsive | corrective | neutral
    
    @property
    def length(self) -> int:
        """Number of candles in section."""
        return self.end_index - self.start_index + 1
    
    def to_dict(self) -> dict:
        return {
            "section_id": self.section_id,
            "section_type": self.section_type.value,
            "start_index": self.start_index,
            "end_index": self.end_index,
            "start_event": self.start_event,
            "end_event": self.end_event,
            "direction": self.direction,
            "momentum": self.momentum,
            "length": self.length,
        }


def segment_by_structure(
    skeleton: StructureSkeleton,
    legs: List[Leg],
    swings: List[SwingPoint],
    structure_breaks: List[StructureBreak] = None,
    character_changes: List[CharacterChange] = None
) -> List[StructuralSection]:
    """Segment the chart into structure-bounded sections.
    
    This is Layer 2 of analysis. Sections are defined by:
    - Leg boundaries (impulse vs correction)
    - Structure breaks (external BOS)
    - Character changes (CHoCH)
    
    Args:
        skeleton: The structure skeleton (Layer 1)
        legs: Detected legs
        swings: All swing points
        structure_breaks: BOS events
        character_changes: CHoCH events
    
    Returns:
        List of StructuralSection objects
    """
    if not legs:
        return []
    
    structure_breaks = structure_breaks or []
    character_changes = character_changes or []
    
    sections = []
    section_id = 0
    
    for leg in legs:
        # Determine section type
        section_type = _classify_leg_section(leg, skeleton, character_changes)
        
        # Determine events
        start_event = _get_start_event(leg, swings)
        end_event = _get_end_event(leg, swings, structure_breaks, character_changes)
        
        # Determine direction and momentum
        direction = "bullish" if leg.direction == "up" else "bearish"
        momentum = "impulsive" if leg.leg_type == "impulse" else "corrective"
        
        section = StructuralSection(
            section_id=section_id,
            section_type=section_type,
            start_index=leg.start_index,
            end_index=leg.end_index,
            start_event=start_event,
            end_event=end_event,
            skeleton_bias=skeleton.structural_bias,
            parent_range=skeleton.structural_range,
            direction=direction,
            momentum=momentum,
        )
        
        # Add internal swings (Layer 3 prep)
        section.internal_swings = [
            s for s in swings 
            if leg.start_index <= s.index <= leg.end_index
            and s.degree == "internal"
        ]
        
        sections.append(section)
        section_id += 1
    
    return sections


def _classify_leg_section(
    leg: Leg,
    skeleton: StructureSkeleton,
    character_changes: List[CharacterChange]
) -> SectionType:
    """Classify a leg into a section type."""
    
    # Check for transition (CHoCH within leg)
    for choch in character_changes:
        if leg.start_index <= choch.break_index <= leg.end_index:
            return SectionType.TRANSITION
    
    # Check if leg extends external structure (impulse)
    if leg.leg_type == "impulse":
        # Does this leg make new external high/low?
        if skeleton.external_high and skeleton.external_low:
            if leg.direction in ["up", "bullish"]:
                if leg.end_price >= skeleton.external_high.price:
                    return SectionType.IMPULSE
            elif leg.direction in ["down", "bearish"]:
                if leg.end_price <= skeleton.external_low.price:
                    return SectionType.IMPULSE
    
    # Default to correction if not impulse or transition
    if leg.leg_type == "corrective":
        return SectionType.CORRECTION
    
    # Check for range (minimal movement) - use size compared to start price
    if leg.start_price > 0:
        move_pct = (leg.size / leg.start_price) * 100
        if move_pct < 1.0:  # Less than 1% movement
            return SectionType.RANGE
    
    return SectionType.CORRECTION


def _get_start_event(leg: Leg, swings: List[SwingPoint]) -> str:
    """Get the event that started this section."""
    # Find swing at start index
    for swing in swings:
        if swing.index == leg.start_index:
            degree = swing.degree if swing.degree else "internal"
            kind = swing.kind  # high or low
            return f"{degree}_{kind}"
    
    # Infer from leg direction
    if leg.direction in ["up", "bullish"]:
        return "swing_low"
    elif leg.direction in ["down", "bearish"]:
        return "swing_high"
    
    return "unknown"


def _get_end_event(
    leg: Leg,
    swings: List[SwingPoint],
    structure_breaks: List[StructureBreak],
    character_changes: List[CharacterChange]
) -> str:
    """Get the event that ended this section."""
    
    # Check for CHoCH at end
    for choch in character_changes:
        if abs(choch.break_index - leg.end_index) <= 2:
            direction = "up" if choch.direction == "up" else "down"
            return f"choch_{direction}"
    
    # Check for BOS at end
    for bos in structure_breaks:
        if abs(bos.break_index - leg.end_index) <= 2:
            direction = "up" if bos.direction == "up" else "down"
            return f"bos_{direction}"
    
    # Find swing at end index
    for swing in swings:
        if swing.index == leg.end_index:
            degree = swing.degree if swing.degree else "internal"
            kind = swing.kind
            return f"{degree}_{kind}"
    
    return "unknown"


def get_current_section(sections: List[StructuralSection]) -> Optional[StructuralSection]:
    """Get the most recent (current) section."""
    return sections[-1] if sections else None


def get_section_by_index(
    sections: List[StructuralSection],
    candle_index: int
) -> Optional[StructuralSection]:
    """Find which section contains a specific candle index."""
    for section in sections:
        if section.start_index <= candle_index <= section.end_index:
            return section
    return None
