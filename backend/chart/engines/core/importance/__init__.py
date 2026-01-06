"""Importance Scoring - Layer 6 of analysis pipeline.

Scores elements by contextual relevance, not absolute detection.
Importance is scored on 5 dimensions:
1. Structural Relevance (40%)
2. Recency (25%)
3. Validation Quality (20%)
4. Proximity (15%)
5. Confluence (Multiplier)
"""
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Any, Optional

from backend.chart.engines.core.pipeline.skeleton import StructureSkeleton
from backend.chart.engines.core.pipeline.sections import StructuralSection


class LifecycleState(Enum):
    """Element lifecycle states.
    
    Importance drops at each stage unless revalidated.
    Only OBSOLETE elements are hidden.
    """
    CREATED = "created"       # Just detected
    VALID = "valid"           # Active and unbroken
    TESTED = "tested"         # Reacted to but held
    MITIGATED = "mitigated"   # Partially consumed
    BROKEN = "broken"         # Price closed through
    OBSOLETE = "obsolete"     # Structurally irrelevant - HIDDEN


# Lifecycle state score modifiers
LIFECYCLE_MODIFIERS = {
    LifecycleState.CREATED: 0.9,
    LifecycleState.VALID: 1.0,
    LifecycleState.TESTED: 0.95,
    LifecycleState.MITIGATED: 0.6,
    LifecycleState.BROKEN: 0.3,
    LifecycleState.OBSOLETE: 0.0,  # Hidden
}


@dataclass
class ImportanceScore:
    """Complete importance score for an element."""
    element_id: str
    element_type: str  # swing, level, fvg, ob, etc.
    
    # Individual dimension scores (0-100 scale)
    structural_relevance: float = 0.0    # Weight: 40%
    recency: float = 0.0                 # Weight: 25%
    validation_quality: float = 0.0      # Weight: 20%
    proximity: float = 0.0               # Weight: 15%
    
    # Multipliers
    confluence_multiplier: float = 1.0
    state_modifier: float = 1.0  # Based on market state
    
    # Lifecycle
    lifecycle_state: LifecycleState = LifecycleState.VALID
    
    # Computed scores
    raw_score: float = 0.0      # Before multipliers
    final_score: float = 0.0    # After all modifiers
    
    # Interpretation (if empty, element is hidden)
    one_sentence: str = ""
    
    # Element data for rendering (price, timestamp, index, etc.)
    # This stores the data needed to position the element on chart
    element_data: Dict[str, Any] = field(default_factory=dict)
    
    def compute_final_score(self):
        """Compute final score from dimensions and modifiers."""
        # Weighted dimension scores
        self.raw_score = (
            self.structural_relevance * 0.40 +
            self.recency * 0.25 +
            self.validation_quality * 0.20 +
            self.proximity * 0.15
        )
        
        # Apply lifecycle modifier
        lifecycle_mod = LIFECYCLE_MODIFIERS.get(self.lifecycle_state, 1.0)
        
        # Apply all multipliers
        self.final_score = (
            self.raw_score *
            self.confluence_multiplier *
            self.state_modifier *
            lifecycle_mod
        )
        
        return self.final_score
    
    def to_dict(self) -> dict:
        return {
            "element_id": self.element_id,
            "element_type": self.element_type,
            "structural_relevance": self.structural_relevance,
            "recency": self.recency,
            "validation_quality": self.validation_quality,
            "proximity": self.proximity,
            "confluence_multiplier": self.confluence_multiplier,
            "state_modifier": self.state_modifier,
            "lifecycle_state": self.lifecycle_state.value,
            "raw_score": self.raw_score,
            "final_score": self.final_score,
            "one_sentence": self.one_sentence,
        }


# Dimension 1: Structural Relevance Scores
STRUCTURAL_SCORES = {
    "external_high": 40,
    "external_low": 40,
    "external_bos": 35,
    "external_choch": 38,
    "internal_swing": 15,
    "internal_bos": 12,
    "noise": 5,
}


# Dimension 2: Recency Scores (by legs ago)
RECENCY_SCORES = {
    0: 25,    # Current leg
    1: 20,    # 1 leg ago
    2: 15,    # 2 legs ago
    3: 12,    # 3 legs ago
    4: 8,     # 4 legs ago
    5: 5,     # 5 legs ago
}


# Dimension 3: Validation Quality Scores
VALIDATION_SCORES = {
    "strong_displacement": 25,
    "multiple_reactions": 20,
    "single_reaction": 15,
    "weak_bounce": 10,
    "untested": 5,
    "chopped_through": -20,
}


# Dimension 4: Proximity Scores (by ATR distance)
def proximity_score(distance_atr: float) -> float:
    """Score based on distance from current price in ATR units."""
    if distance_atr <= 0.5:
        return 25
    elif distance_atr <= 1.0:
        return 20
    elif distance_atr <= 2.0:
        return 10
    elif distance_atr <= 3.0:
        return 5
    else:
        return 0


# Dimension 5: Confluence Multipliers
CONFLUENCE_MULTIPLIERS = {
    "structure_liquidity": 1.3,
    "structure_momentum": 1.2,
    "structure_htf": 1.4,
    "structure_fvg": 1.25,
    "multiple_confluences": 1.5,
}
