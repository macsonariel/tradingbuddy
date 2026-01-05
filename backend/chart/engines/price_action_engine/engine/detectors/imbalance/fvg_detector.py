"""FVG Detector - detect Fair Value Gaps

DETECTOR CONTRACT:
- FACT DETECTION ONLY
- NO interpretation
- NO phase decisions
"""
from dataclasses import dataclass
from typing import List, Optional

from backend.chart.engines.price_action_engine.engine.schemas import Candle, FairValueGap
from backend.chart.engines.price_action_engine.engine.utils import generate_id


@dataclass
class FVGDetectorConfig:
    """Configuration for FVG detection."""
    min_gap_percent: float = 0.001


class FVGDetector:
    """Detect Fair Value Gaps (imbalances).
    
    CONTRACT: DETECT ONLY
    - Input: Candles
    - Output: FairValueGap list
    - NO interpretation
    """
    
    def __init__(self, config: Optional[FVGDetectorConfig] = None):
        self.config = config or FVGDetectorConfig()
    
    def detect(
        self,
        candles: List[Candle],
        timeframe: str
    ) -> List[FairValueGap]:
        """Detect FVGs in candle data."""
        if len(candles) < 3:
            return []
        
        fvgs: List[FairValueGap] = []
        
        for i in range(1, len(candles) - 1):
            c1 = candles[i - 1]  # First candle
            c2 = candles[i]      # Middle candle (impulse)
            c3 = candles[i + 1]  # Third candle
            
            # Bullish FVG: gap between c1.high and c3.low
            if c3.low > c1.high:
                gap_size = c3.low - c1.high
                if gap_size / c2.close >= self.config.min_gap_percent:
                    fvgs.append(FairValueGap(
                        id=generate_id("fvg"),
                        direction="bullish",
                        high=c3.low,
                        low=c1.high,
                        midpoint=(c3.low + c1.high) / 2,
                        size=gap_size,
                        index=i,
                        timestamp=c2.timestamp,
                        timeframe=timeframe
                    ))
            
            # Bearish FVG: gap between c1.low and c3.high
            if c3.high < c1.low:
                gap_size = c1.low - c3.high
                if gap_size / c2.close >= self.config.min_gap_percent:
                    fvgs.append(FairValueGap(
                        id=generate_id("fvg"),
                        direction="bearish",
                        high=c1.low,
                        low=c3.high,
                        midpoint=(c1.low + c3.high) / 2,
                        size=gap_size,
                        index=i,
                        timestamp=c2.timestamp,
                        timeframe=timeframe
                    ))
        
        # Check fill status
        fvgs = self._update_fill_status(fvgs, candles)
        
        return fvgs
    
    def _update_fill_status(
        self,
        fvgs: List[FairValueGap],
        candles: List[Candle]
    ) -> List[FairValueGap]:
        """Update fill status for FVGs."""
        updated: List[FairValueGap] = []
        
        for fvg in fvgs:
            filled = False
            fill_pct = 0.0
            respects = 0
            
            # Check candles after FVG formation
            for candle in candles[fvg.index + 2:]:
                if fvg.direction == "bullish":
                    if candle.low <= fvg.low:
                        filled = True
                        fill_pct = 1.0
                    elif candle.low <= fvg.midpoint:
                        fill_pct = max(fill_pct, 0.5)
                    elif fvg.low <= candle.low <= fvg.high:
                        respects += 1
                else:
                    if candle.high >= fvg.high:
                        filled = True
                        fill_pct = 1.0
                    elif candle.high >= fvg.midpoint:
                        fill_pct = max(fill_pct, 0.5)
                    elif fvg.low <= candle.high <= fvg.high:
                        respects += 1
            
            updated.append(FairValueGap(
                id=fvg.id,
                direction=fvg.direction,
                high=fvg.high,
                low=fvg.low,
                midpoint=fvg.midpoint,
                size=fvg.size,
                index=fvg.index,
                timestamp=fvg.timestamp,
                timeframe=fvg.timeframe,
                filled=filled,
                fill_percentage=fill_pct,
                respects=respects
            ))
        
        return updated


def detect_fvgs(
    candles: List[Candle],
    timeframe: str,
    config: Optional[FVGDetectorConfig] = None
) -> List[FairValueGap]:
    """Functional API for FVG detection."""
    detector = FVGDetector(config)
    return detector.detect(candles, timeframe)
