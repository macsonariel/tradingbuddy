"""Transitions - Allowed State Transition Rules.

Defines which state transitions are valid.
This is where meaning lives, but not concept language.
Prevents illegal jumps and keeps interpreter deterministic.
"""
from typing import Dict, Set, Optional
from backend.chart.engines.core.universal_interpreter.state_machine import MarketState


# Allowed transitions from each state
ALLOWED_TRANSITIONS: Dict[MarketState, Set[MarketState]] = {
    MarketState.NEUTRAL: {
        MarketState.STRUCTURE_SHIFT,
        MarketState.RANGING,
        MarketState.BREAKOUT,
    },
    
    MarketState.STRUCTURE_SHIFT: {
        MarketState.TREND_CONFIRMED,
        MarketState.NEUTRAL,
        MarketState.RANGING,
    },
    
    MarketState.TREND_CONFIRMED: {
        MarketState.PULLBACK,
        MarketState.CONTINUATION,
        MarketState.EXHAUSTION,
        MarketState.STRUCTURE_SHIFT,  # Trend reversal
    },
    
    MarketState.PULLBACK: {
        MarketState.CONTINUATION,
        MarketState.STRUCTURE_SHIFT,  # Failed pullback → reversal
        MarketState.EXHAUSTION,
        MarketState.NEUTRAL,
    },
    
    MarketState.CONTINUATION: {
        MarketState.PULLBACK,
        MarketState.EXHAUSTION,
        MarketState.TREND_CONFIRMED,
        MarketState.STRUCTURE_SHIFT,
    },
    
    MarketState.EXHAUSTION: {
        MarketState.REVERSAL_SETUP,
        MarketState.CONTINUATION,  # False exhaustion
        MarketState.RANGING,
        MarketState.NEUTRAL,
    },
    
    MarketState.REVERSAL_SETUP: {
        MarketState.STRUCTURE_SHIFT,
        MarketState.CONTINUATION,  # Failed reversal
        MarketState.NEUTRAL,
    },
    
    MarketState.RANGING: {
        MarketState.BREAKOUT,
        MarketState.NEUTRAL,
        MarketState.STRUCTURE_SHIFT,
    },
    
    MarketState.BREAKOUT: {
        MarketState.TREND_CONFIRMED,
        MarketState.RANGING,  # Failed breakout
        MarketState.NEUTRAL,
    },
}


def can_transition(current: MarketState, new: MarketState) -> bool:
    """Check if transition from current to new state is allowed.
    
    Args:
        current: Current market state
        new: Proposed new state
        
    Returns:
        True if transition is valid
    """
    if current == new:
        return True  # Staying in same state is always allowed
    
    allowed = ALLOWED_TRANSITIONS.get(current, set())
    return new in allowed


def get_allowed_transitions(current: MarketState) -> Set[MarketState]:
    """Get all states that can be transitioned to from current.
    
    Args:
        current: Current market state
        
    Returns:
        Set of valid next states
    """
    return ALLOWED_TRANSITIONS.get(current, set())


def validate_transition(
    current: MarketState,
    new: MarketState,
    force: bool = False
) -> tuple:
    """Validate a state transition.
    
    Args:
        current: Current market state
        new: Proposed new state
        force: If True, allow transition even if invalid
        
    Returns:
        (is_valid, actual_new_state, reason)
    """
    if current == new:
        return (True, new, "No change")
    
    if can_transition(current, new):
        return (True, new, f"Valid transition: {current.name} → {new.name}")
    
    if force:
        return (True, new, f"Forced transition: {current.name} → {new.name}")
    
    # Invalid transition
    allowed = get_allowed_transitions(current)
    allowed_names = [s.name for s in allowed]
    return (
        False,
        current,
        f"Invalid transition: {current.name} → {new.name}. "
        f"Allowed: {allowed_names}"
    )


# Transition weights for confidence scoring
TRANSITION_CONFIDENCE_BOOSTS: Dict[tuple, float] = {
    # Strong confirmations
    (MarketState.STRUCTURE_SHIFT, MarketState.TREND_CONFIRMED): 0.15,
    (MarketState.PULLBACK, MarketState.CONTINUATION): 0.10,
    (MarketState.RANGING, MarketState.BREAKOUT): 0.10,
    (MarketState.BREAKOUT, MarketState.TREND_CONFIRMED): 0.15,
    
    # Weak/uncertain transitions (reduce confidence)
    (MarketState.EXHAUSTION, MarketState.CONTINUATION): -0.10,
    (MarketState.REVERSAL_SETUP, MarketState.CONTINUATION): -0.15,
    (MarketState.BREAKOUT, MarketState.RANGING): -0.20,
}


def get_transition_confidence_delta(
    current: MarketState,
    new: MarketState
) -> float:
    """Get confidence boost/penalty for a transition.
    
    Args:
        current: Current market state
        new: New market state
        
    Returns:
        Confidence delta (-1.0 to 1.0)
    """
    return TRANSITION_CONFIDENCE_BOOSTS.get((current, new), 0.0)
