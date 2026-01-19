"""Price Action detectors - Pattern detection.

Detects:
- Single candlestick patterns (doji, hammer, marubozu, etc.)
- Multi-candle patterns (engulfing, morning star, etc.)
- Trendlines and channels
- Chart patterns (double top/bottom, triangles, etc.)

Volume/momentum analysis imported from indicators.
"""

from backend.chart.engines.price_action.detectors.single_candle_patterns import (
    SingleCandleDetector,
    SingleCandlePattern,
    SingleCandleType,
    detect_single_candle_patterns,
)
from backend.chart.engines.price_action.detectors.candlestick_detector import (
    CandlestickDetector,
    detect_candlestick_patterns,
)
from backend.chart.engines.price_action.detectors.trendline_detector import (
    TrendlineDetector,
    Trendline,
    Channel,
    TouchPoint,
    TrendlineType,
    ChannelType,
    detect_trendlines,
)
from backend.chart.engines.price_action.detectors.chart_pattern_detector import (
    ChartPatternDetector,
    ChartPattern,
    PatternType,
    PatternStatus,
    detect_chart_patterns,
)

# Re-export from indicators for convenience
from backend.chart.engines.indicators.volume import (
    VolumeAnalyzer,
    analyze_volume,
)

__all__ = [
    # Single candle patterns
    'SingleCandleDetector',
    'SingleCandlePattern',
    'SingleCandleType',
    'detect_single_candle_patterns',
    # Multi-candle patterns
    'CandlestickDetector',
    'detect_candlestick_patterns',
    # Trendlines
    'TrendlineDetector',
    'Trendline',
    'Channel',
    'TouchPoint',
    'TrendlineType',
    'ChannelType',
    'detect_trendlines',
    # Chart patterns
    'ChartPatternDetector',
    'ChartPattern',
    'PatternType',
    'PatternStatus',
    'detect_chart_patterns',
    # Re-exported from indicators
    'VolumeAnalyzer',
    'analyze_volume',
]
