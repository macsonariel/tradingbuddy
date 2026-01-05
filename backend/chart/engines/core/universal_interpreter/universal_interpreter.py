"""Universal Interpreter - The Orchestrator.

This is the brain, but not the logic owner.

Responsibilities:
- Receives events
- Routes them to concept-specific logic (via inheritance)
- Routes to common logic (state, confidence, narrative)
- Maintains interpreter lifecycle

What it should NOT do:
- ❌ Detect price action
- ❌ Know about ICT/SMC/PA names
- ❌ Decide transitions itself

Concept interpreters inherit from this and only add:
Translation of concept-specific events → neutral market states
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Dict, Any, Optional, List
from backend.chart.engines.core.universal_interpreter.state_machine import (
    MarketState, MarketBias, MarketPhase, StateSnapshot, StateHistory
)
from backend.chart.engines.core.universal_interpreter.transitions import (
    validate_transition, get_transition_confidence_delta
)
from backend.chart.engines.core.universal_interpreter.confidence import ConfidenceScorer
from backend.chart.engines.core.universal_interpreter.context import ContextAnalyzer, MarketContext
from backend.chart.engines.core.universal_interpreter.narrative import NarrativeBuilder


@dataclass
class InterpreterEvent:
    """Base event structure for all interpreters."""
    timestamp: int
    event_type: str          # Concept-agnostic event type
    direction: str = ""      # bullish, bearish, neutral
    strength: float = 0.5    # Event strength 0.0 - 1.0
    source: str = ""         # Source concept (smc, pa, etc.)
    data: Dict[str, Any] = field(default_factory=dict)


class UniversalInterpreter(ABC):
    """Base interpreter that all concept interpreters inherit from.
    
    Subclasses must implement:
    - translate_event(): Convert concept event to InterpreterEvent
    - get_next_state(): Determine next state based on event
    """
    
    def __init__(self, name: str = "universal"):
        self.name = name
        
        # State management
        self.current_state = MarketState.NEUTRAL
        self.current_bias = MarketBias.NEUTRAL
        self.current_phase = MarketPhase.ACCUMULATION
        self.state_history = StateHistory()
        
        # Components
        self.confidence = ConfidenceScorer()
        self.context_analyzer = ContextAnalyzer()
        self.narrative = NarrativeBuilder()
        
        # Event tracking
        self.event_count = 0
        self.last_event_time = 0
    
    # ========== PUBLIC API ==========
    
    def process_event(self, raw_event: Any) -> Dict[str, Any]:
        """Main entry point - process an incoming event.
        
        Args:
            raw_event: Concept-specific event (translated by subclass)
            
        Returns:
            Result dict with state, confidence, narrative
        """
        # Step 1: Translate event (subclass responsibility)
        event = self.translate_event(raw_event)
        
        if event is None:
            return self._no_change_result("Event ignored")
        
        self.event_count += 1
        self.last_event_time = event.timestamp
        
        # Step 2: Update context
        self._update_context(event)
        
        # Step 3: Get proposed next state (subclass responsibility)
        proposed_state = self.get_next_state(event)
        
        # Step 4: Validate and execute transition
        result = self._execute_transition(event, proposed_state)
        
        return result
    
    def get_state(self) -> Dict[str, Any]:
        """Get current interpreter state."""
        return {
            'name': self.name,
            'state': self.current_state.name,
            'bias': self.current_bias.name,
            'phase': self.current_phase.name,
            'confidence': self.confidence.to_dict(),
            'context': self.context_analyzer.context.to_dict(),
            'narrative': self.narrative.to_dict(),
            'event_count': self.event_count
        }
    
    def reset(self):
        """Reset interpreter to initial state."""
        self.current_state = MarketState.NEUTRAL
        self.current_bias = MarketBias.NEUTRAL
        self.current_phase = MarketPhase.ACCUMULATION
        self.state_history = StateHistory()
        self.confidence.reset()
        self.narrative.clear()
        self.event_count = 0
    
    # ========== ABSTRACT METHODS (Subclass must implement) ==========
    
    @abstractmethod
    def translate_event(self, raw_event: Any) -> Optional[InterpreterEvent]:
        """Translate concept-specific event to universal event.
        
        Subclass responsibility - this is where concept knowledge lives.
        
        Args:
            raw_event: Concept-specific event
            
        Returns:
            InterpreterEvent or None if event should be ignored
        """
        pass
    
    @abstractmethod
    def get_next_state(self, event: InterpreterEvent) -> MarketState:
        """Determine next state based on event.
        
        Subclass responsibility - maps concept events to states.
        
        Args:
            event: Translated interpreter event
            
        Returns:
            Proposed next MarketState
        """
        pass
    
    # ========== OPTIONAL HOOKS (Subclass can override) ==========
    
    def on_state_enter(self, new_state: MarketState, event: InterpreterEvent):
        """Called when entering a new state. Override for custom logic."""
        pass
    
    def on_state_exit(self, old_state: MarketState, event: InterpreterEvent):
        """Called when exiting a state. Override for custom logic."""
        pass
    
    def on_confirmation(self, event: InterpreterEvent):
        """Called when event confirms current state. Override for custom logic."""
        pass
    
    # ========== INTERNAL METHODS ==========
    
    def _execute_transition(
        self,
        event: InterpreterEvent,
        proposed_state: MarketState
    ) -> Dict[str, Any]:
        """Execute state transition with validation.
        
        Args:
            event: The triggering event
            proposed_state: Proposed next state
            
        Returns:
            Result dictionary
        """
        old_state = self.current_state
        
        # Validate transition
        is_valid, actual_state, reason = validate_transition(
            self.current_state,
            proposed_state
        )
        
        if not is_valid:
            # Invalid transition - stay in current state
            self.narrative.add_warning(
                timestamp=event.timestamp,
                warning=f"Invalid transition rejected: {proposed_state.name}",
                state=self.current_state,
                confidence=self.confidence.current_confidence
            )
            return self._no_change_result(reason)
        
        # Check if state actually changed
        if actual_state == old_state:
            # Same state - treat as confirmation
            self._handle_confirmation(event)
            return self._confirmation_result(event)
        
        # Execute transition
        self._transition_to(actual_state, event, reason)
        
        return self._transition_result(old_state, actual_state, event)
    
    def _transition_to(
        self,
        new_state: MarketState,
        event: InterpreterEvent,
        reason: str
    ):
        """Execute transition to new state.
        
        Args:
            new_state: New market state
            event: Triggering event
            reason: Transition reason
        """
        old_state = self.current_state
        
        # Exit old state
        self.on_state_exit(old_state, event)
        
        # Update state
        self.current_state = new_state
        self._update_bias(event)
        
        # Update confidence
        delta = get_transition_confidence_delta(old_state, new_state)
        self.confidence.apply_delta(delta)
        self.confidence.on_state_change(new_state, event.timestamp)
        
        # Update context score
        context_score = self.context_analyzer.get_context_score()
        self.confidence.update_context(context_score)
        
        # Record in history
        snapshot = StateSnapshot(
            state=new_state,
            bias=self.current_bias,
            phase=self.current_phase,
            timestamp=event.timestamp,
            confidence=self.confidence.current_confidence,
            reason=reason
        )
        self.state_history.add(snapshot)
        
        # Add to narrative
        self.narrative.add_state_change(
            timestamp=event.timestamp,
            old_state=old_state,
            new_state=new_state,
            trigger=event.event_type,
            confidence=self.confidence.current_confidence,
            concept=event.source
        )
        
        # Enter new state
        self.on_state_enter(new_state, event)
    
    def _handle_confirmation(self, event: InterpreterEvent):
        """Handle event that confirms current state.
        
        Args:
            event: Confirming event
        """
        self.confidence.add_confirmation(event.strength)
        
        self.narrative.add_confirmation(
            timestamp=event.timestamp,
            what=event.event_type,
            state=self.current_state,
            confidence=self.confidence.current_confidence,
            concept=event.source
        )
        
        self.on_confirmation(event)
    
    def _update_bias(self, event: InterpreterEvent):
        """Update market bias based on event direction.
        
        Args:
            event: Current event
        """
        if event.direction == 'bullish':
            self.current_bias = MarketBias.BULLISH
        elif event.direction == 'bearish':
            self.current_bias = MarketBias.BEARISH
        # Keep existing bias if neutral direction
    
    def _update_context(self, event: InterpreterEvent):
        """Update context from event.
        
        Args:
            event: Current event
        """
        self.context_analyzer.update_time(event.timestamp)
        
        # Extract price info from event data if available
        if 'current_price' in event.data:
            self.context_analyzer.update_price(
                current=event.data['current_price'],
                daily_high=event.data.get('daily_high', 0),
                daily_low=event.data.get('daily_low', 0),
                atr=event.data.get('atr', 0)
            )
    
    # ========== RESULT BUILDERS ==========
    
    def _no_change_result(self, reason: str) -> Dict[str, Any]:
        """Build result for no state change."""
        return {
            'changed': False,
            'state': self.current_state.name,
            'confidence': self.confidence.current_confidence,
            'reason': reason
        }
    
    def _confirmation_result(self, event: InterpreterEvent) -> Dict[str, Any]:
        """Build result for confirmation event."""
        return {
            'changed': False,
            'confirmed': True,
            'state': self.current_state.name,
            'confidence': self.confidence.current_confidence,
            'reason': f"Confirmed by {event.event_type}"
        }
    
    def _transition_result(
        self,
        old_state: MarketState,
        new_state: MarketState,
        event: InterpreterEvent
    ) -> Dict[str, Any]:
        """Build result for state transition."""
        return {
            'changed': True,
            'old_state': old_state.name,
            'new_state': new_state.name,
            'bias': self.current_bias.name,
            'confidence': self.confidence.current_confidence,
            'reason': f"Transition triggered by {event.event_type}",
            'thesis': self.narrative.get_current_thesis()
        }
