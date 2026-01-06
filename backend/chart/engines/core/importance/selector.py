"""Element Selector - Applies category limits and visual hierarchy.

Enforces hard rules on what gets shown:
- Max N elements per category
- Only elements with explanations
- Visual styling based on importance
"""
from dataclasses import dataclass
from typing import List, Dict, Any

from backend.chart.engines.core.importance import ImportanceScore


# Hard limits per category - these are non-negotiable
CATEGORY_LIMITS = {
    # Swings
    "external_high": 1,
    "external_low": 1,
    "internal_high": 3,
    "internal_low": 3,
    
    # Protected levels
    "protected_high": 2,
    "protected_low": 2,
    
    # FVGs
    "fvg_bullish": 2,
    "fvg_bearish": 2,
    
    # Structure breaks (with direction)
    "structure_break_bullish": 2,
    "structure_break_bearish": 2,
    
    # Character changes (with direction)
    "choch_bullish": 2,
    "choch_bearish": 2,
    
    # Liquidity
    "liquidity_pool": 2,
}


# Visual hierarchy based on importance score
VISUAL_HIERARCHY = {
    (80, 101): {"thickness": 3, "opacity": 1.0, "style": "solid", "priority": "critical"},
    (60, 80):  {"thickness": 2, "opacity": 0.9, "style": "solid", "priority": "high"},
    (40, 60):  {"thickness": 1.5, "opacity": 0.7, "style": "solid", "priority": "medium"},
    (20, 40):  {"thickness": 1, "opacity": 0.5, "style": "dashed", "priority": "low"},
    (0, 20):   {"thickness": 1, "opacity": 0.3, "style": "dotted", "priority": "faded"},
}


@dataclass
class SelectedElement:
    """An element that passed selection with visual styling."""
    score: ImportanceScore
    visual: Dict[str, Any]
    included: bool = True
    reason_excluded: str = ""


def get_visual_style(importance_score: float) -> Dict[str, Any]:
    """Get visual style based on importance score."""
    for (low, high), style in VISUAL_HIERARCHY.items():
        if low <= importance_score < high:
            return style.copy()
    
    # Default to hidden
    return {"hidden": True, "priority": "hidden"}


def select_elements(
    scored_elements: List[ImportanceScore],
    limits: Dict[str, int] = None
) -> List[SelectedElement]:
    """Select top elements per category, apply visual styling.
    
    Rules:
    1. Elements without one_sentence are excluded
    2. Max N per category
    3. Elements get visual styling based on score
    
    Args:
        scored_elements: List of scored elements (already sorted by score)
        limits: Optional custom limits per category
    
    Returns:
        List of SelectedElement with visual styling
    """
    limits = limits or CATEGORY_LIMITS
    
    # Track counts per category
    category_counts: Dict[str, int] = {}
    
    selected: List[SelectedElement] = []
    
    for score in scored_elements:
        element_type = score.element_type
        
        # Rule 1: Must have explanation
        if not score.one_sentence:
            selected.append(SelectedElement(
                score=score,
                visual={"hidden": True},
                included=False,
                reason_excluded="no_explanation"
            ))
            continue
        
        # Rule 2: Check category limit
        limit = limits.get(element_type, 3)  # Default 3 if not specified
        current_count = category_counts.get(element_type, 0)
        
        if current_count >= limit:
            selected.append(SelectedElement(
                score=score,
                visual={"hidden": True},
                included=False,
                reason_excluded=f"category_limit_reached_{element_type}"
            ))
            continue
        
        # Element passes - apply visual styling
        visual = get_visual_style(score.final_score)
        
        selected.append(SelectedElement(
            score=score,
            visual=visual,
            included=True
        ))
        
        # Increment category count
        category_counts[element_type] = current_count + 1
    
    return selected


def filter_included(selected: List[SelectedElement]) -> List[SelectedElement]:
    """Return only included elements."""
    return [s for s in selected if s.included]


def get_category_summary(selected: List[SelectedElement]) -> Dict[str, Dict[str, int]]:
    """Get summary of included/excluded by category."""
    summary: Dict[str, Dict[str, int]] = {}
    
    for element in selected:
        element_type = element.score.element_type
        if element_type not in summary:
            summary[element_type] = {"included": 0, "excluded": 0}
        
        if element.included:
            summary[element_type]["included"] += 1
        else:
            summary[element_type]["excluded"] += 1
    
    return summary


def group_by_priority(selected: List[SelectedElement]) -> Dict[str, List[SelectedElement]]:
    """Group elements by visual priority."""
    groups = {
        "critical": [],
        "high": [],
        "medium": [],
        "low": [],
        "faded": [],
        "hidden": [],
    }
    
    for element in selected:
        priority = element.visual.get("priority", "hidden")
        if priority in groups:
            groups[priority].append(element)
        else:
            groups["hidden"].append(element)
    
    return groups
