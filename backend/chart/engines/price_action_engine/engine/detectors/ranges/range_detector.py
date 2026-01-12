"""Range Detector - Delegates to Core Engine.

REFACTORED: This module now delegates range detection to the Core engine
to ensure consistent consolidation detection across all engines.

PA Engine adds:
- Spread-based compression scoring
- Custom filtering options (min_bars, spread_threshold)
- PA-specific schema conversion
"""
from dataclasses import dataclass
from typing import List, Optional

from backend.chart.engines.price_action_engine.engine.schemas import Candle, PriceRange
from backend.chart.engines.price_action_engine.engine.utils import generate_id


@dataclass
class RangeDetectorConfig:
    """Configuration for range detection.
    
    PA Engine specific config that maps to Core's touch-based detection.
    """
    min_bars: int = 6               # Minimum bars for a range
    spread_threshold: float = 0.35  # Spread threshold for compression
    min_touches: int = 2            # Passthrough to Core's touch detection
    touch_tolerance_pct: float = 0.005  # Passthrough to Core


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


def _convert_core_range_to_pa(core_range, candles: List[Candle], config: RangeDetectorConfig) -> PriceRange:
    """Convert Core PriceRange to PA PriceRange format with compression scoring."""
    # Calculate compression based on spread (PA-specific feature)
    start_idx = getattr(core_range, 'start_index', 0)
    end_idx = min(start_idx + getattr(core_range, 'duration_candles', len(candles)), len(candles))
    window = candles[start_idx:end_idx] if end_idx > start_idx else candles
    
    avg_spread = sum(c.spread for c in window) / len(window) if window else 0.0
    range_size = core_range.high - core_range.low
    compression = min(1.0, avg_spread / range_size) if range_size > 0 else 0.5
    
    return PriceRange(
        id=core_range.id,
        high=core_range.high,
        low=core_range.low,
        equilibrium=core_range.equilibrium,
        premium_zone=getattr(core_range, 'premium_zone', core_range.equilibrium + (core_range.high - core_range.equilibrium) * 0.5),
        discount_zone=getattr(core_range, 'discount_zone', core_range.equilibrium - (core_range.equilibrium - core_range.low) * 0.5),
        start_index=start_idx,
        end_index=end_idx - 1 if end_idx > 0 else 0,
        start_timestamp=getattr(core_range, 'start_timestamp', candles[start_idx].timestamp if candles else 0),
        end_timestamp=getattr(core_range, 'end_timestamp', candles[end_idx - 1].timestamp if candles and end_idx > 0 else 0),
        compression=round(compression, 3),
        active=getattr(core_range, 'active', True),
        timeframe=core_range.timeframe,
    )


class RangeDetector:
    """Detect price ranges/consolidations by delegating to Core engine.
    
    This class acts as an adapter, using Core's RangeDetector
    and converting its output to PA Engine's schema format.
    
    PA Engine specific features:
    - Spread-based compression scoring
    - Minimum bars filtering
    """
    
    def __init__(self, config: Optional[RangeDetectorConfig] = None):
        self.config = config or RangeDetectorConfig()
    
    def detect(
        self,
        candles: List[Candle],
        timeframe: str
    ) -> List[PriceRange]:
        """Detect consolidation ranges using Core engine.
        
        Converts PA candles to Core format, runs Core's detector,
        then converts results back to PA format with compression scoring.
        """
        from backend.chart.engines.core.detectors.range_detector import RangeDetector as CoreRangeDetector
        
        if len(candles) < self.config.min_bars:
            return []
        
        # Convert PA candles to Core candles
        core_candles = [_convert_pa_candle_to_core(c) for c in candles]
        
        # Run Core's detector
        core_detector = CoreRangeDetector(
            min_touches=self.config.min_touches,
            touch_tolerance_pct=self.config.touch_tolerance_pct
        )
        core_ranges = core_detector.detect(core_candles, timeframe, lookback=len(candles))
        
        # Convert to PA format with compression scoring
        pa_ranges = [_convert_core_range_to_pa(r, candles, self.config) for r in core_ranges]
        
        # Apply PA-specific filtering (min_bars)
        pa_ranges = self._filter_by_duration(pa_ranges)
        
        return pa_ranges
    
    def _filter_by_duration(self, ranges: List[PriceRange]) -> List[PriceRange]:
        """Filter ranges by minimum bar count."""
        filtered = []
        for r in ranges:
            duration = r.end_index - r.start_index + 1 if hasattr(r, 'end_index') else self.config.min_bars
            if duration >= self.config.min_bars:
                filtered.append(r)
        return filtered


def detect_ranges(
    candles: List[Candle],
    timeframe: str,
    config: Optional[RangeDetectorConfig] = None
) -> List[PriceRange]:
    """Functional API for range detection."""
    detector = RangeDetector(config)
    return detector.detect(candles, timeframe)
