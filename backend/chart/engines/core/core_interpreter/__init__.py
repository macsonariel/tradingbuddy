"""Core Interpreter - Market State Interpretation for Core Engine.

This package provides the interpreter framework for analyzing core engine output
and determining market state, bias, phase, and confidence.

Components:
- state_machine: Market state definitions (MarketState, MarketBias, MarketPhase)
- transitions: Allowed state transition rules
- confidence: Confidence scoring engine
- context: Market context awareness
- narrative: Human-readable explanation builder
- core_interpreter: Main interpreter for core engine data
"""

from backend.chart.engines.core.core_interpreter.state_machine import (
    MarketState, MarketBias, MarketPhase, StateSnapshot, StateHistory
)
from backend.chart.engines.core.core_interpreter.transitions import (
    can_transition, get_allowed_transitions, validate_transition,
    get_transition_confidence_delta, ALLOWED_TRANSITIONS
)
from backend.chart.engines.core.core_interpreter.confidence import (
    ConfidenceScorer, ConfidenceWeights, ConfidenceFactors
)
from backend.chart.engines.core.core_interpreter.context import (
    ContextAnalyzer, MarketContext, TradingSession, VolatilityRegime
)
from backend.chart.engines.core.core_interpreter.narrative import (
    NarrativeBuilder, NarrativeStep
)
from backend.chart.engines.core.core_interpreter.universal_interpreter import (
    UniversalInterpreter, InterpreterEvent
)
from backend.chart.engines.core.core_interpreter.core_interpreter import (
    CoreInterpreter
)


__all__ = [
    # State machine
    'MarketState', 'MarketBias', 'MarketPhase', 'StateSnapshot', 'StateHistory',
    # Transitions
    'can_transition', 'get_allowed_transitions', 'validate_transition',
    'get_transition_confidence_delta', 'ALLOWED_TRANSITIONS',
    # Confidence
    'ConfidenceScorer', 'ConfidenceWeights', 'ConfidenceFactors',
    # Context
    'ContextAnalyzer', 'MarketContext', 'TradingSession', 'VolatilityRegime',
    # Narrative
    'NarrativeBuilder', 'NarrativeStep',
    # Interpreters
    'UniversalInterpreter', 'InterpreterEvent',
    'CoreInterpreter'
]
