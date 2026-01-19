"""Core Interpreter - Interprets Core Engine Market Data.

This is the concrete implementation of UniversalInterpreter for core engine data.
It translates structure events (BOS, CHoCH), moves, and other core data into
universal market states.

Event Types Handled:
- BOS (Break of Structure) → CONTINUATION / TREND_CONFIRMED
- CHoCH (Change of Character) → STRUCTURE_SHIFT
- Liquidity Sweeps → EXHAUSTION / REVERSAL_SETUP
- FVG Formation → Context enhancement
- Move transitions → Phase updates
"""
from typing import Dict, Any, Optional, List
from dataclasses import asdict

from backend.chart.engines.core.core_interpreter.universal_interpreter import (
    UniversalInterpreter, InterpreterEvent
)
from backend.chart.engines.core.core_interpreter.state_machine import (
    MarketState, MarketBias, MarketPhase
)
from backend.chart.engines.core.schemas.snapshot import MarketSnapshot
from backend.chart.engines.core.schemas.structure import StructureBreak, CharacterChange
from backend.chart.engines.core.schemas.move import Move
from backend.chart.engines.core.schemas.liquidity import LiquiditySweep


class CoreInterpreter(UniversalInterpreter):
    """Interpreter for Core Engine market structure data.
    
    Translates core engine events into universal market states:
    - CHoCH → STRUCTURE_SHIFT (reversal)
    - BOS → CONTINUATION or TREND_CONFIRMED
    - Liquidity sweep → EXHAUSTION or REVERSAL_SETUP
    - Ranging detection → RANGING
    - Breakout detection → BREAKOUT
    """
    
    def __init__(self):
        super().__init__(name="core")
        
        # Core-specific tracking
        self.last_choch_direction: Optional[str] = None
        self.bos_streak = 0  # Consecutive BOS in same direction
        self.choch_count = 0
        self.active_move: Optional[Move] = None
    
    def translate_event(self, raw_event: Any) -> Optional[InterpreterEvent]:
        """Translate core engine events to universal events.
        
        Supported raw_event types:
        - StructureBreak: BOS event
        - CharacterChange: CHoCH event  
        - LiquiditySweep: Sweep event
        - Move: Move transition
        - Dict with 'event_type' key
        """
        if isinstance(raw_event, StructureBreak):
            return self._translate_bos(raw_event)
        
        elif isinstance(raw_event, CharacterChange):
            return self._translate_choch(raw_event)
        
        elif isinstance(raw_event, LiquiditySweep):
            return self._translate_sweep(raw_event)
        
        elif isinstance(raw_event, Move):
            return self._translate_move(raw_event)
        
        elif isinstance(raw_event, dict) and 'event_type' in raw_event:
            return self._translate_dict_event(raw_event)
        
        # Unknown event type
        return None
    
    def get_next_state(self, event: InterpreterEvent) -> MarketState:
        """Determine next state from event.
        
        State mapping:
        - structure_shift → STRUCTURE_SHIFT
        - trend_continuation → CONTINUATION or TREND_CONFIRMED
        - liquidity_sweep → Based on context (EXHAUSTION/REVERSAL_SETUP)
        - pullback → PULLBACK
        - breakout → BREAKOUT
        """
        event_type = event.event_type
        
        if event_type == "structure_shift":
            return MarketState.STRUCTURE_SHIFT
        
        elif event_type == "trend_continuation":
            # Multiple BOS in same direction = confirmed trend
            if self.bos_streak >= 3:
                return MarketState.TREND_CONFIRMED
            return MarketState.CONTINUATION
        
        elif event_type == "liquidity_sweep":
            # Sweep after trend = exhaustion
            if self.current_state == MarketState.TREND_CONFIRMED:
                return MarketState.EXHAUSTION
            # Sweep after shift = reversal setup
            elif self.current_state == MarketState.STRUCTURE_SHIFT:
                return MarketState.REVERSAL_SETUP
            return self.current_state
        
        elif event_type == "pullback":
            return MarketState.PULLBACK
        
        elif event_type == "breakout":
            return MarketState.BREAKOUT
        
        elif event_type == "ranging":
            return MarketState.RANGING
        
        elif event_type == "move_start":
            # New move starts, potentially shift
            return MarketState.STRUCTURE_SHIFT
        
        elif event_type == "move_continuation":
            # Move continuing, trend confirmed
            return MarketState.CONTINUATION
        
        # Default: stay in current state
        return self.current_state
    
    # ========== EVENT TRANSLATORS ==========
    
    def _translate_bos(self, bos: StructureBreak) -> InterpreterEvent:
        """Translate BOS to interpreter event."""
        direction = "bullish" if bos.direction == "up" else "bearish"
        
        # Track BOS streak
        if direction == self.last_choch_direction or self.last_choch_direction is None:
            self.bos_streak += 1
        else:
            self.bos_streak = 1
        
        return InterpreterEvent(
            timestamp=bos.break_timestamp,
            event_type="trend_continuation",
            direction=direction,
            strength=0.6,  # BOS is moderate strength
            source="core",
            data={
                'bos_id': bos.id,
                'break_price': bos.break_price,
                'level': bos.level,
                'streak': self.bos_streak
            }
        )
    
    def _translate_choch(self, choch: CharacterChange) -> InterpreterEvent:
        """Translate CHoCH to interpreter event."""
        direction = "bullish" if choch.direction == "up" else "bearish"
        
        # CHoCH resets BOS streak and sets new direction
        self.last_choch_direction = direction
        self.bos_streak = 0
        self.choch_count += 1
        
        return InterpreterEvent(
            timestamp=choch.break_timestamp,
            event_type="structure_shift",
            direction=direction,
            strength=0.8,  # CHoCH is high strength
            source="core",
            data={
                'choch_id': choch.id,
                'break_price': choch.break_price,
                'level': choch.level,
                'choch_count': self.choch_count
            }
        )
    
    def _translate_sweep(self, sweep: LiquiditySweep) -> InterpreterEvent:
        """Translate liquidity sweep to interpreter event.
        
        Sweep direction logic:
        - direction="down" means sweep below (sell-side taken) → bullish signal
        - direction="up" means sweep above (buy-side taken) → bearish signal
        """
        # Sweep down (sell-side) is bullish, sweep up (buy-side) is bearish
        direction = "bullish" if sweep.direction == "down" else "bearish"
        
        return InterpreterEvent(
            timestamp=sweep.sweep_timestamp,
            event_type="liquidity_sweep",
            direction=direction,
            strength=0.7,
            source="core",
            data={
                'sweep_id': sweep.id,
                'sweep_price': sweep.sweep_price,
                'rejected': sweep.rejected,
                'continuation': sweep.continuation
            }
        )
    
    def _translate_move(self, move: Move) -> InterpreterEvent:
        """Translate move transition to interpreter event."""
        direction = "bullish" if move.is_bullish else "bearish"
        
        # Track active move
        self.active_move = move
        
        # Determine event type
        if move.is_active:
            event_type = "move_continuation"
        else:
            event_type = "move_start"
        
        return InterpreterEvent(
            timestamp=0,  # Moves don't have timestamps
            event_type=event_type,
            direction=direction,
            strength=0.5,
            source="core",
            data={
                'move_id': move.id,
                'move_direction': move.direction,
                'has_choch': move.has_choch
            }
        )
    
    def _translate_dict_event(self, event_dict: Dict[str, Any]) -> InterpreterEvent:
        """Translate dict-based event."""
        return InterpreterEvent(
            timestamp=event_dict.get('timestamp', 0),
            event_type=event_dict.get('event_type', 'unknown'),
            direction=event_dict.get('direction', 'neutral'),
            strength=event_dict.get('strength', 0.5),
            source="core",
            data=event_dict.get('data', {})
        )
    
    # ========== HOOKS ==========
    
    def on_state_enter(self, new_state: MarketState, event: InterpreterEvent):
        """Handle entering a new state."""
        # Update phase based on state
        if new_state == MarketState.STRUCTURE_SHIFT:
            if event.direction == "bullish":
                self.current_phase = MarketPhase.ACCUMULATION
            else:
                self.current_phase = MarketPhase.DISTRIBUTION
        
        elif new_state == MarketState.TREND_CONFIRMED:
            if self.current_bias == MarketBias.BULLISH:
                self.current_phase = MarketPhase.MARKUP
            else:
                self.current_phase = MarketPhase.MARKDOWN
    
    # ========== SNAPSHOT PROCESSING ==========
    
    def process_snapshot(self, snapshot: MarketSnapshot) -> Dict[str, Any]:
        """Process a complete market snapshot and return interpretation.
        
        This is the main entry point for processing core engine output.
        It processes all relevant events from the snapshot in order.
        
        Args:
            snapshot: Complete MarketSnapshot from core pipeline
            
        Returns:
            Interpretation result with state, bias, confidence, narrative
        """
        results = []
        
        # Process structure events in order (by timestamp)
        all_events = []
        
        # Add CHoCH events
        for choch in snapshot.character_changes:
            all_events.append((choch.break_timestamp, 'choch', choch))
        
        # Add BOS events
        for bos in snapshot.structure_breaks:
            all_events.append((bos.break_timestamp, 'bos', bos))
        
        # Add sweeps
        for sweep in snapshot.recent_sweeps:
            all_events.append((sweep.timestamp, 'sweep', sweep))
        
        # Sort by timestamp
        all_events.sort(key=lambda x: x[0])
        
        # Process each event
        for timestamp, event_type, event in all_events:
            result = self.process_event(event)
            results.append(result)
        
        # Process active move
        if snapshot.active_move:
            self.process_event(snapshot.active_move)
        
        # Return final state
        return {
            'state': self.current_state.name,
            'bias': self.current_bias.name,
            'phase': self.current_phase.name,
            'confidence': self.confidence.current_confidence,
            'bos_streak': self.bos_streak,
            'choch_count': self.choch_count,
            'event_count': self.event_count,
            'narrative': self.narrative.get_current_thesis(),
            'full_state': self.get_state()
        }
    
    def get_thesis(self) -> str:
        """Get current market thesis."""
        return self.narrative.get_current_thesis()

