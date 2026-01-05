"""Universal Interpreter - Concept-Agnostic Market Interpretation Framework.

This package provides the core framework for interpreting market events
without knowledge of specific trading concepts (ICT, SMC, PA, etc.).

Concept interpreters inherit from UniversalInterpreter and only add:
Translation of concept-specific events → neutral market states

Components:
- state_machine: Market state definitions
- transitions: Allowed state transition rules
- confidence: Confidence scoring engine
- context: Market context awareness
- narrative: Human-readable explanation builder
- utils: Shared helper functions
- universal_interpreter: Main orchestrator
"""

from backend.chart.engines.core.universal_interpreter.state_machine import (
    MarketState, MarketBias, MarketPhase, StateSnapshot, StateHistory
)
from backend.chart.engines.core.universal_interpreter.transitions import (
    can_transition, get_allowed_transitions, validate_transition,
    get_transition_confidence_delta, ALLOWED_TRANSITIONS
)
from backend.chart.engines.core.universal_interpreter.confidence import (
    ConfidenceScorer, ConfidenceWeights, ConfidenceFactors
)
from backend.chart.engines.core.universal_interpreter.context import (
    ContextAnalyzer, MarketContext, TradingSession, VolatilityRegime
)
from backend.chart.engines.core.universal_interpreter.narrative import (
    NarrativeBuilder, NarrativeStep
)
from backend.chart.engines.core.universal_interpreter.universal_interpreter import (
    UniversalInterpreter, InterpreterEvent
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
    # Interpreter
    'UniversalInterpreter', 'InterpreterEvent'
]
