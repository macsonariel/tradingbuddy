"""Confidence Scoring Engine.

Confidence is derived, not guessed. Scoring is based on:
- Confirmation events
- Time spent in state
- Momentum confirmation
- Multi-engine agreement (optional)

Output: confidence float 0.0 - 1.0
"""
from dataclasses import dataclass, field
from typing import List, Dict, Optional
from backend.chart.engines.core.universal_interpreter.state_machine import MarketState, MarketBias


@dataclass
class ConfidenceWeights:
    """Weights for confidence factors."""
    confirmations: float = 0.30      # Event confirmations
    time_in_state: float = 0.20      # Duration stability
    momentum: float = 0.25           # Price momentum alignment
    multi_engine: float = 0.15       # Agreement across interpreters
    context_alignment: float = 0.10  # HTF/session alignment


@dataclass
class ConfidenceFactors:
    """Individual confidence factor scores."""
    confirmations: float = 0.5
    time_in_state: float = 0.5
    momentum: float = 0.5
    multi_engine: float = 0.5
    context_alignment: float = 0.5
    
    def to_dict(self) -> dict:
        return {
            'confirmations': round(self.confirmations, 3),
            'time_in_state': round(self.time_in_state, 3),
            'momentum': round(self.momentum, 3),
            'multi_engine': round(self.multi_engine, 3),
            'context_alignment': round(self.context_alignment, 3)
        }


class ConfidenceScorer:
    """Calculates and tracks confidence scores."""
    
    def __init__(self, weights: Optional[ConfidenceWeights] = None):
        self.weights = weights or ConfidenceWeights()
        self.current_confidence: float = 0.5
        self.factors = ConfidenceFactors()
        self.confirmation_count: int = 0
        self.state_entry_time: int = 0
    
    def calculate(self) -> float:
        """Calculate weighted confidence score.
        
        Returns:
            Confidence score 0.0 - 1.0
        """
        total = (
            self.factors.confirmations * self.weights.confirmations +
            self.factors.time_in_state * self.weights.time_in_state +
            self.factors.momentum * self.weights.momentum +
            self.factors.multi_engine * self.weights.multi_engine +
            self.factors.context_alignment * self.weights.context_alignment
        )
        
        self.current_confidence = max(0.0, min(1.0, total))
        return self.current_confidence
    
    def add_confirmation(self, strength: float = 1.0):
        """Add a confirmation event.
        
        Args:
            strength: Confirmation strength 0.0 - 1.0
        """
        self.confirmation_count += 1
        
        # Diminishing returns after 3 confirmations
        base = min(0.3 + (self.confirmation_count * 0.15), 0.9)
        self.factors.confirmations = base * strength
        self.calculate()
    
    def update_time_factor(self, time_in_state_ms: int, expected_duration_ms: int = 60000):
        """Update time-in-state confidence factor.
        
        Args:
            time_in_state_ms: Milliseconds in current state
            expected_duration_ms: Expected stable duration (default 1 min)
        """
        ratio = time_in_state_ms / expected_duration_ms
        
        # Sweet spot is 0.5x to 2x expected duration
        if ratio < 0.2:
            score = 0.3  # Too quick, uncertain
        elif ratio < 0.5:
            score = 0.5 + (ratio * 0.4)
        elif ratio < 2.0:
            score = 0.7 + (min(ratio, 1.5) * 0.2)
        else:
            score = 0.9 - (min(ratio - 2.0, 1.0) * 0.2)  # Decay after too long
        
        self.factors.time_in_state = score
        self.calculate()
    
    def update_momentum(self, momentum_aligned: bool, strength: float = 0.5):
        """Update momentum alignment factor.
        
        Args:
            momentum_aligned: Whether momentum confirms state
            strength: Momentum strength 0.0 - 1.0
        """
        if momentum_aligned:
            self.factors.momentum = 0.6 + (strength * 0.4)
        else:
            self.factors.momentum = 0.4 - (strength * 0.2)
        
        self.calculate()
    
    def update_multi_engine(self, agreement_ratio: float):
        """Update multi-engine agreement factor.
        
        Args:
            agreement_ratio: Ratio of engines agreeing (0.0 - 1.0)
        """
        self.factors.multi_engine = 0.3 + (agreement_ratio * 0.7)
        self.calculate()
    
    def update_context(self, context_score: float):
        """Update context alignment factor.
        
        Args:
            context_score: Context alignment score (0.0 - 1.0)
        """
        self.factors.context_alignment = context_score
        self.calculate()
    
    def apply_delta(self, delta: float):
        """Apply a confidence delta (boost or penalty).
        
        Args:
            delta: Confidence change (-1.0 to 1.0)
        """
        self.current_confidence = max(0.0, min(1.0, 
            self.current_confidence + delta
        ))
        return self.current_confidence
    
    def reset(self, initial: float = 0.5):
        """Reset confidence to initial value."""
        self.current_confidence = initial
        self.factors = ConfidenceFactors()
        self.confirmation_count = 0
    
    def on_state_change(self, new_state: MarketState, timestamp: int):
        """Handle state change - partial reset."""
        self.confirmation_count = 0
        self.factors.confirmations = 0.5
        self.factors.time_in_state = 0.3  # New state starts uncertain
        self.state_entry_time = timestamp
        self.calculate()
    
    def get_rating(self) -> str:
        """Get confidence rating.
        
        Returns:
            'high', 'medium', or 'low'
        """
        if self.current_confidence >= 0.7:
            return 'high'
        elif self.current_confidence >= 0.4:
            return 'medium'
        else:
            return 'low'
    
    def to_dict(self) -> dict:
        return {
            'score': round(self.current_confidence, 3),
            'rating': self.get_rating(),
            'factors': self.factors.to_dict(),
            'confirmations': self.confirmation_count
        }
