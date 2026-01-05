"""Structure Break Detector - detect BOS/CHoCH

DETECTOR CONTRACT:
- FACT DETECTION ONLY
- NO interpretation
- NO phase decisions
"""
from dataclasses import dataclass
from typing import List, Optional, Tuple

from backend.chart.engines.price_action_engine.engine.schemas import Candle, SwingPoint, StructureBreak
from backend.chart.engines.price_action_engine.engine.utils import generate_id


@dataclass
class StructureBreakDetectorConfig:
    """Configuration for structure break detection."""
    min_break_percent: float = 0.001
    require_close: bool = False  # Require candle close beyond level


class StructureBreakDetector:
    """Detect structure breaks (BOS/CHoCH).
    
    CONTRACT: DETECT ONLY
    - Input: Candles + SwingPoints
    - Output: StructureBreak list
    - NO trend interpretation
    """
    
    def __init__(self, config: Optional[StructureBreakDetectorConfig] = None):
        self.config = config or StructureBreakDetectorConfig()
    
    def detect(
        self,
        candles: List[Candle],
        swings: List[SwingPoint],
        timeframe: str
    ) -> List[StructureBreak]:
        """Detect structure breaks."""
        if len(swings) < 3:
            return []
        
        breaks: List[StructureBreak] = []
        sorted_swings = sorted(swings, key=lambda s: s.index)
        
        # Track structure
        last_high: Optional[SwingPoint] = None
        last_low: Optional[SwingPoint] = None
        prev_direction: Optional[str] = None
        
        for swing in sorted_swings:
            if swing.kind == "high":
                if last_high is not None:
                    break_event = self._check_high_break(
                        candles, swing, last_high, prev_direction, timeframe
                    )
                    if break_event:
                        breaks.append(break_event)
                        prev_direction = "up"
                last_high = swing
                
            elif swing.kind == "low":
                if last_low is not None:
                    break_event = self._check_low_break(
                        candles, swing, last_low, prev_direction, timeframe
                    )
                    if break_event:
                        breaks.append(break_event)
                        prev_direction = "down"
                last_low = swing
        
        return breaks
    
    def _check_high_break(
        self,
        candles: List[Candle],
        current: SwingPoint,
        last_high: SwingPoint,
        prev_direction: Optional[str],
        timeframe: str
    ) -> Optional[StructureBreak]:
        """Check for break above previous high."""
        threshold = last_high.price * (1 + self.config.min_break_percent)
        
        if current.price > threshold:
            break_type = "BOS" if prev_direction != "down" else "CHoCH"
            
            return StructureBreak(
                id=generate_id("sb"),
                type=break_type,
                direction="up",
                level=last_high.price,
                break_price=current.price,
                swing_id=current.id,
                break_index=current.index,
                break_timestamp=current.timestamp,
                strength=(current.strength + last_high.strength) / 2,
                timeframe=timeframe
            )
        
        return None
    
    def _check_low_break(
        self,
        candles: List[Candle],
        current: SwingPoint,
        last_low: SwingPoint,
        prev_direction: Optional[str],
        timeframe: str
    ) -> Optional[StructureBreak]:
        """Check for break below previous low."""
        threshold = last_low.price * (1 - self.config.min_break_percent)
        
        if current.price < threshold:
            break_type = "BOS" if prev_direction != "up" else "CHoCH"
            
            return StructureBreak(
                id=generate_id("sb"),
                type=break_type,
                direction="down",
                level=last_low.price,
                break_price=current.price,
                swing_id=current.id,
                break_index=current.index,
                break_timestamp=current.timestamp,
                strength=(current.strength + last_low.strength) / 2,
                timeframe=timeframe
            )
        
        return None


def detect_structure_breaks(
    candles: List[Candle],
    swings: List[SwingPoint],
    timeframe: str,
    config: Optional[StructureBreakDetectorConfig] = None
) -> List[StructureBreak]:
    """Functional API for structure break detection."""
    detector = StructureBreakDetector(config)
    return detector.detect(candles, swings, timeframe)
