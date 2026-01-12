"""FVG Detector - Delegates to Core Engine.

REFACTORED: This module now delegates FVG detection to the Core engine
to ensure consistent Fair Value Gap detection across all engines.

PA Engine adds:
- Custom filtering options (min_gap_percent config)
- PA-specific schema conversion
- Respect counting for unfilled gaps
"""
from dataclasses import dataclass
from typing import List, Optional

from backend.chart.engines.price_action_engine.engine.schemas import Candle, FairValueGap
from backend.chart.engines.price_action_engine.engine.utils import generate_id


@dataclass
class FVGDetectorConfig:
    """Configuration for FVG detection.
    
    PA Engine specific config that maps to Core's ATR-based detection.
    """
    min_gap_percent: float = 0.001  # Minimum gap as percentage of price
    min_atr_ratio: float = 0.1      # Passthrough to Core's ATR ratio


def _convert_pa_candle_to_core(candle: Candle):
    """Convert PA Candle to Core Candle format."""
    from backend.chart.engines.core.schemas.candle import Candle as CoreCandle
    return CoreCandle(
        timestamp=candle.timestamp() if callable(candle.timestamp) else candle.timestamp,
        open=candle.open() if callable(candle.open) else candle.open,
        high=candle.high() if callable(candle.high) else candle.high,
        low=candle.low() if callable(candle.low) else candle.low,
        close=candle.close() if callable(candle.close) else candle.close,
        volume=candle.volume() if callable(candle.volume) else getattr(candle, 'volume', 0.0),
    )


def _convert_core_fvg_to_pa(core_fvg) -> FairValueGap:
    """Convert Core FairValueGap to PA FairValueGap format."""
    return FairValueGap(
        id=core_fvg.id,
        direction=core_fvg.direction,
        high=core_fvg.high,
        low=core_fvg.low,
        midpoint=core_fvg.midpoint,
        size=getattr(core_fvg, 'size', core_fvg.high - core_fvg.low),
        index=core_fvg.index,
        timestamp=core_fvg.timestamp,
        timeframe=core_fvg.timeframe,
        filled=getattr(core_fvg, 'filled', False),
        fill_percentage=getattr(core_fvg, 'fill_percentage', 0.0),
        respects=getattr(core_fvg, 'respects', 0),
    )


class FVGDetector:
    """Detect Fair Value Gaps (imbalances) by delegating to Core engine.
    
    This class acts as an adapter, using Core's FVGDetector
    and converting its output to PA Engine's schema format.
    
    PA Engine specific features:
    - Configurable minimum gap percentage
    - Respect counting for unfilled gaps
    """
    
    def __init__(self, config: Optional[FVGDetectorConfig] = None):
        self.config = config or FVGDetectorConfig()
    
    def detect(
        self,
        candles: List[Candle],
        timeframe: str
    ) -> List[FairValueGap]:
        """Detect FVGs using Core engine.
        
        Converts PA candles to Core format, runs Core's detector,
        then converts results back to PA format with additional filtering.
        """
        from backend.chart.engines.core.detectors.fvg_detector import FVGDetector as CoreFVGDetector
        
        if len(candles) < 3:
            return []
        
        # Convert PA candles to Core candles
        core_candles = [_convert_pa_candle_to_core(c) for c in candles]
        
        # Run Core's detector
        core_detector = CoreFVGDetector(min_gap_atr_ratio=self.config.min_atr_ratio)
        core_fvgs = core_detector.detect(core_candles, timeframe)
        
        # Convert to PA format
        pa_fvgs = [_convert_core_fvg_to_pa(fvg) for fvg in core_fvgs]
        
        # Apply PA-specific filtering (min_gap_percent)
        if self.config.min_gap_percent > 0:
            pa_fvgs = self._filter_by_percent(pa_fvgs, candles)
        
        # Add PA-specific respect counting
        pa_fvgs = self._count_respects(pa_fvgs, candles)
        
        return pa_fvgs
    
    def _filter_by_percent(
        self,
        fvgs: List[FairValueGap],
        candles: List[Candle]
    ) -> List[FairValueGap]:
        """Filter FVGs by minimum percentage threshold."""
        filtered = []
        for fvg in fvgs:
            # Get reference price (close of middle candle)
            if fvg.index < len(candles):
                ref_price = candles[fvg.index].close
                gap_percent = fvg.size / ref_price if ref_price > 0 else 0
                if gap_percent >= self.config.min_gap_percent:
                    filtered.append(fvg)
            else:
                filtered.append(fvg)
        return filtered
    
    def _count_respects(
        self,
        fvgs: List[FairValueGap],
        candles: List[Candle]
    ) -> List[FairValueGap]:
        """Count how many times price respected each FVG without filling."""
        for fvg in fvgs:
            respects = 0
            # Check candles after FVG formation
            start_idx = fvg.index + 2 if fvg.index + 2 < len(candles) else len(candles)
            for candle in candles[start_idx:]:
                if fvg.direction == "bullish":
                    # Respect = price touches FVG zone but doesn't fill
                    if fvg.low <= candle.low <= fvg.high and candle.low > fvg.low:
                        respects += 1
                else:
                    if fvg.low <= candle.high <= fvg.high and candle.high < fvg.high:
                        respects += 1
            fvg.respects = respects
        return fvgs


def detect_fvgs(
    candles: List[Candle],
    timeframe: str,
    config: Optional[FVGDetectorConfig] = None
) -> List[FairValueGap]:
    """Functional API for FVG detection."""
    detector = FVGDetector(config)
    return detector.detect(candles, timeframe)
