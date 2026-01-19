"""Price Action Engine - Pattern-based market analysis.

This engine focuses on observable price patterns and behavior:
- Candlestick patterns (doji, engulfing, hammer, etc.)
- Chart patterns (double top/bottom, head & shoulders, triangles)
- Volume characteristics
- Price behavior (rejections, momentum)

It integrates with the Core Engine for:
- Support/Resistance zones
- Market structure (swings, BOS, CHoCH)
- Fair Value Gaps
- Multi-timeframe alignment
"""

from backend.chart.engines.price_action.pipeline import PriceActionPipeline, run_price_action_pipeline
from backend.chart.engines.price_action.schemas import (
    PriceActionSnapshot,
    CandlestickPattern,
    ChartPattern,
    VolumeProfile,
)

__all__ = [
    'PriceActionPipeline',
    'run_price_action_pipeline',
    'PriceActionSnapshot',
    'CandlestickPattern',
    'ChartPattern',
    'VolumeProfile',
]

