"""Structure Detector - Detect StructureBreak and CharacterChange events.

CONTRACT:
- FACT DETECTION ONLY
- NO interpretation
- NO phase decisions

Events:
- StructureBreak (BOS) = Continuation
- CharacterChange (CHoCH) = Reversal
"""
from typing import List, Optional

from backend.chart.engines.core.schemas import Candle, SwingPoint, StructureBreak, CharacterChange


def generate_id(prefix: str) -> str:
    """Generate unique ID."""
    import time
    import random
    return f"{prefix}_{int(time.time() * 1000) % 1000000}_{random.randint(100, 999)}"


class StructureDetector:
    """Detect structure breaks and character changes.
    
    StructureBreak (BOS): Continuation
    - Bullish: Break above previous swing high in bullish structure
    - Bearish: Break below previous swing low in bearish structure
    
    CharacterChange (CHoCH): Reversal
    - Bullish to Bearish: Break below swing low after bullish structure
    - Bearish to Bullish: Break above swing high after bearish structure
    """
    
    def __init__(self, min_break_percent: float = 0.001):
        self.min_break_percent = min_break_percent
    
    def detect(
        self,
        candles: List[Candle],
        swings: List[SwingPoint],
        timeframe: str
    ) -> tuple:
        """Detect structure events.
        
        Returns:
            Tuple of (structure_breaks, character_changes)
        """
        if len(swings) < 3:
            return [], []
        
        structure_breaks: List[StructureBreak] = []
        character_changes: List[CharacterChange] = []
        
        sorted_swings = sorted(swings, key=lambda s: s.index)
        
        last_high: Optional[SwingPoint] = None
        last_low: Optional[SwingPoint] = None
        prev_direction: Optional[str] = None
        
        for swing in sorted_swings:
            if swing.kind == "high":
                if last_high is not None:
                    threshold = last_high.price * (1 + self.min_break_percent)
                    if swing.price > threshold:
                        event = self._create_break_event(
                            swing, last_high, prev_direction, timeframe, "up"
                        )
                        if event:
                            if isinstance(event, CharacterChange):
                                character_changes.append(event)
                            else:
                                structure_breaks.append(event)
                            prev_direction = "up"
                last_high = swing
                
            elif swing.kind == "low":
                if last_low is not None:
                    threshold = last_low.price * (1 - self.min_break_percent)
                    if swing.price < threshold:
                        event = self._create_break_event(
                            swing, last_low, prev_direction, timeframe, "down"
                        )
                        if event:
                            if isinstance(event, CharacterChange):
                                character_changes.append(event)
                            else:
                                structure_breaks.append(event)
                            prev_direction = "down"
                last_low = swing
        
        return structure_breaks, character_changes
    
    def _create_break_event(
        self,
        current: SwingPoint,
        broken: SwingPoint,
        prev_direction: Optional[str],
        timeframe: str,
        direction: str
    ):
        """Create appropriate structure event."""
        is_choch = (
            (direction == "up" and prev_direction == "down") or
            (direction == "down" and prev_direction == "up")
        )
        
        if is_choch:
            return CharacterChange(
                id=generate_id("choch"),
                event_type="choch",
                direction=direction,
                level=broken.price,
                break_price=current.price,
                break_index=current.index,
                break_timestamp=current.timestamp,
                swing_id=current.id,
                strength=(current.strength + broken.strength) / 2,
                timeframe=timeframe,
                type="CHoCH"
            )
        else:
            return StructureBreak(
                id=generate_id("bos"),
                event_type="break",
                direction=direction,
                level=broken.price,
                break_price=current.price,
                break_index=current.index,
                break_timestamp=current.timestamp,
                swing_id=current.id,
                strength=(current.strength + broken.strength) / 2,
                timeframe=timeframe,
                type="BOS"
            )


def detect_structure_events(
    candles: List[Candle],
    swings: List[SwingPoint],
    timeframe: str,
    min_break_percent: float = 0.001
) -> tuple:
    """Functional API for structure detection.
    
    Returns:
        Tuple of (structure_breaks, character_changes)
    """
    detector = StructureDetector(min_break_percent)
    return detector.detect(candles, swings, timeframe)
