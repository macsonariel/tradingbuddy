"""Structure Break Detector - detect BOS/CHoCH

DETECTOR CONTRACT:
- FACT DETECTION ONLY
- NO interpretation
- NO phase decisions

CHoCH LOGIC:
- A CHoCH (Change of Character) ONLY occurs when breaking a PROTECTED swing
- Protected swing = the key swing point that must hold for trend to continue
- In uptrend: the protected low is the most recent significant low
- In downtrend: the protected high is the most recent significant high
- Breaking a non-protected swing is always a BOS (Break of Structure)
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
    
    CHoCH vs BOS:
    - CHoCH: Breaking a PROTECTED swing (reversal signal)
    - BOS: Breaking a non-protected swing (continuation)
    
    Protected swing tracking:
    - In uptrend: protected_low = last significant low before new high
    - In downtrend: protected_high = last significant high before new low
    """
    
    def __init__(self, config: Optional[StructureBreakDetectorConfig] = None):
        self.config = config or StructureBreakDetectorConfig()
    
    def detect(
        self,
        candles: List[Candle],
        swings: List[SwingPoint],
        timeframe: str
    ) -> List[StructureBreak]:
        """Detect structure breaks with proper CHoCH logic.
        
        CHoCH only occurs when:
        - Bullish CHoCH: Break above protected high during a downtrend
        - Bearish CHoCH: Break below protected low during an uptrend
        """
        if len(swings) < 3:
            return []
        
        breaks: List[StructureBreak] = []
        sorted_swings = sorted(swings, key=lambda s: s.index)
        
        # Current trend direction (None = unknown, "up" = uptrend, "down" = downtrend)
        current_trend: Optional[str] = None
        
        # Protected levels - these are the key swings that define the trend
        # Breaking these would signal a CHoCH (reversal)
        protected_high: Optional[SwingPoint] = None  # Protected in downtrend
        protected_low: Optional[SwingPoint] = None   # Protected in uptrend
        
        # Track most recent swings for structure break detection
        last_high: Optional[SwingPoint] = None
        last_low: Optional[SwingPoint] = None
        
        for swing in sorted_swings:
            if swing.kind == "high":
                if last_high is not None:
                    # Check for break above previous high
                    threshold = last_high.price * (1 + self.config.min_break_percent)
                    
                    if swing.price > threshold:
                        # Determine if this is a CHoCH or BOS
                        is_choch = False
                        
                        # CHoCH UP: Must break the protected high during a downtrend
                        if current_trend == "down" and protected_high is not None:
                            if swing.price > protected_high.price * (1 + self.config.min_break_percent):
                                is_choch = True
                        
                        break_type = "CHoCH" if is_choch else "BOS"
                        
                        breaks.append(StructureBreak(
                            id=generate_id("sb"),
                            type=break_type,
                            direction="up",
                            level=last_high.price,
                            break_price=swing.price,
                            swing_id=swing.id,
                            break_index=swing.index,
                            break_timestamp=swing.timestamp,
                            strength=(swing.strength + last_high.strength) / 2,
                            timeframe=timeframe
                        ))
                        
                        if is_choch:
                            # Trend reversed to up, set protected low
                            current_trend = "up"
                            protected_low = last_low
                            protected_high = None
                        else:
                            # Continuation in uptrend or new uptrend starting
                            if current_trend != "down":
                                current_trend = "up"
                                # Update protected low to most recent low before this high
                                if last_low is not None:
                                    protected_low = last_low
                
                # Update last high
                last_high = swing
                
                # In downtrend, update protected high if this is higher
                if current_trend == "down":
                    if protected_high is None or swing.price > protected_high.price:
                        protected_high = swing
                
            elif swing.kind == "low":
                if last_low is not None:
                    # Check for break below previous low
                    threshold = last_low.price * (1 - self.config.min_break_percent)
                    
                    if swing.price < threshold:
                        # Determine if this is a CHoCH or BOS
                        is_choch = False
                        
                        # CHoCH DOWN: Must break the protected low during an uptrend
                        if current_trend == "up" and protected_low is not None:
                            if swing.price < protected_low.price * (1 - self.config.min_break_percent):
                                is_choch = True
                        
                        break_type = "CHoCH" if is_choch else "BOS"
                        
                        breaks.append(StructureBreak(
                            id=generate_id("sb"),
                            type=break_type,
                            direction="down",
                            level=last_low.price,
                            break_price=swing.price,
                            swing_id=swing.id,
                            break_index=swing.index,
                            break_timestamp=swing.timestamp,
                            strength=(swing.strength + last_low.strength) / 2,
                            timeframe=timeframe
                        ))
                        
                        if is_choch:
                            # Trend reversed to down, set protected high
                            current_trend = "down"
                            protected_high = last_high
                            protected_low = None
                        else:
                            # Continuation in downtrend or new downtrend starting
                            if current_trend != "up":
                                current_trend = "down"
                                # Update protected high to most recent high before this low
                                if last_high is not None:
                                    protected_high = last_high
                
                # Update last low
                last_low = swing
                
                # In uptrend, update protected low if this is lower
                if current_trend == "up":
                    if protected_low is None or swing.price < protected_low.price:
                        protected_low = swing
        
        return breaks


def detect_structure_breaks(
    candles: List[Candle],
    swings: List[SwingPoint],
    timeframe: str,
    config: Optional[StructureBreakDetectorConfig] = None
) -> List[StructureBreak]:
    """Functional API for structure break detection."""
    detector = StructureBreakDetector(config)
    return detector.detect(candles, swings, timeframe)
