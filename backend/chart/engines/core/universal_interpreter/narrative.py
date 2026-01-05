"""Narrative Builder - Human-Readable Explanation.

Converts state changes into clear reasoning steps.
Builds ordered steps with reasons and maintains timeline.

NO logic - NO state changes - Output only.
"""
from dataclasses import dataclass, field
from typing import List, Optional
from datetime import datetime, timezone
from backend.chart.engines.core.universal_interpreter.state_machine import (
    MarketState, MarketBias, StateSnapshot
)


@dataclass
class NarrativeStep:
    """A single step in the market narrative."""
    timestamp: int
    action: str          # What happened
    reason: str          # Why it matters
    state: str           # Market state at this point
    confidence: float    # Confidence level
    concept: str = ""    # Source concept (SMC, PA, etc.) - optional
    
    def to_dict(self) -> dict:
        return {
            'timestamp': self.timestamp,
            'time': datetime.fromtimestamp(
                self.timestamp / 1000, tz=timezone.utc
            ).strftime('%H:%M:%S'),
            'action': self.action,
            'reason': self.reason,
            'state': self.state,
            'confidence': round(self.confidence, 2),
            'concept': self.concept
        }
    
    def to_text(self) -> str:
        """Convert to human-readable text."""
        time_str = datetime.fromtimestamp(
            self.timestamp / 1000, tz=timezone.utc
        ).strftime('%H:%M')
        return f"[{time_str}] {self.action} → {self.reason}"


class NarrativeBuilder:
    """Builds human-readable market narratives."""
    
    def __init__(self, max_steps: int = 50):
        self.steps: List[NarrativeStep] = []
        self.max_steps = max_steps
    
    def add_step(
        self,
        timestamp: int,
        action: str,
        reason: str,
        state: MarketState,
        confidence: float,
        concept: str = ""
    ):
        """Add a narrative step.
        
        Args:
            timestamp: Unix timestamp (ms)
            action: What happened
            reason: Why it matters
            state: Current market state
            confidence: Confidence level
            concept: Source concept (optional)
        """
        step = NarrativeStep(
            timestamp=timestamp,
            action=action,
            reason=reason,
            state=state.name,
            confidence=confidence,
            concept=concept
        )
        
        self.steps.append(step)
        
        if len(self.steps) > self.max_steps:
            self.steps = self.steps[-self.max_steps:]
    
    def add_state_change(
        self,
        timestamp: int,
        old_state: MarketState,
        new_state: MarketState,
        trigger: str,
        confidence: float,
        concept: str = ""
    ):
        """Add a state change step.
        
        Args:
            timestamp: Unix timestamp (ms)
            old_state: Previous state
            new_state: New state
            trigger: What triggered the change
            confidence: Confidence level
            concept: Source concept
        """
        action = f"State: {old_state.name} → {new_state.name}"
        reason = f"Triggered by: {trigger}"
        
        self.add_step(
            timestamp=timestamp,
            action=action,
            reason=reason,
            state=new_state,
            confidence=confidence,
            concept=concept
        )
    
    def add_confirmation(
        self,
        timestamp: int,
        what: str,
        state: MarketState,
        confidence: float,
        concept: str = ""
    ):
        """Add a confirmation step.
        
        Args:
            timestamp: Unix timestamp (ms)
            what: What was confirmed
            state: Current state
            confidence: Confidence level
            concept: Source concept
        """
        self.add_step(
            timestamp=timestamp,
            action=f"Confirmed: {what}",
            reason="Added confluence to current thesis",
            state=state,
            confidence=confidence,
            concept=concept
        )
    
    def add_warning(
        self,
        timestamp: int,
        warning: str,
        state: MarketState,
        confidence: float
    ):
        """Add a warning step.
        
        Args:
            timestamp: Unix timestamp (ms)
            warning: Warning message
            state: Current state
            confidence: Confidence level
        """
        self.add_step(
            timestamp=timestamp,
            action=f"⚠️ Warning: {warning}",
            reason="Potential thesis invalidation",
            state=state,
            confidence=confidence
        )
    
    def get_recent(self, count: int = 10) -> List[NarrativeStep]:
        """Get recent narrative steps.
        
        Args:
            count: Number of steps to return
            
        Returns:
            List of recent steps
        """
        return self.steps[-count:]
    
    def get_summary(self) -> str:
        """Get narrative summary.
        
        Returns:
            Multi-line summary of recent events
        """
        recent = self.get_recent(5)
        if not recent:
            return "No market narrative yet."
        
        lines = [step.to_text() for step in recent]
        return "\n".join(lines)
    
    def get_current_thesis(self) -> str:
        """Get current market thesis based on narrative.
        
        Returns:
            Single-line thesis statement
        """
        if not self.steps:
            return "Waiting for market structure..."
        
        last = self.steps[-1]
        
        # Build thesis based on state
        state_thesis = {
            'NEUTRAL': "Market lacks clear direction",
            'STRUCTURE_SHIFT': "Market structure has shifted",
            'TREND_CONFIRMED': "Trend direction is confirmed",
            'PULLBACK': "Price is pulling back within trend",
            'CONTINUATION': "Trend is resuming",
            'EXHAUSTION': "Trend showing signs of exhaustion",
            'REVERSAL_SETUP': "Potential reversal setup forming",
            'RANGING': "Market is consolidating",
            'BREAKOUT': "Price breaking out of range"
        }
        
        thesis = state_thesis.get(last.state, "Analyzing market...")
        conf_text = f"({last.confidence:.0%} confidence)"
        
        return f"{thesis} {conf_text}"
    
    def clear(self):
        """Clear all narrative steps."""
        self.steps = []
    
    def to_dict(self) -> dict:
        return {
            'steps': [s.to_dict() for s in self.steps],
            'summary': self.get_summary(),
            'thesis': self.get_current_thesis(),
            'step_count': len(self.steps)
        }
