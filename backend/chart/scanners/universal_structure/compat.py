"""Compatibility Layer - Redirects old imports to new core package.

This module provides backward compatibility during the transition.
Old imports like `from backend.chart.scanners.universal_structure import ...`
will continue to work but should be migrated to `from backend.chart.core import ...`

DEPRECATED: This module will be removed in a future version.
Please update imports to use backend.chart.core instead.
"""
import warnings

# Emit deprecation warning on import
warnings.warn(
    "backend.chart.scanners.universal_structure is deprecated. "
    "Use backend.chart.core instead.",
    DeprecationWarning,
    stacklevel=2
)

# Re-export from new core package
from backend.chart.core import (
    SwingPoint, StructureBreak, CharacterChange,
    detect_swings, score_swings, classify_swings,
    detect_structure_events, run_pipeline,
    MarketSnapshot, Candle
)

# Legacy aliases for old function names
def detect_swing_structure(candles, timeframe="1h", **kwargs):
    """Legacy wrapper - use detect_swings from backend.chart.core instead."""
    from backend.chart.core import detect_swings, score_swings, classify_swings
    
    # Convert candle format if needed
    core_candles = []
    for c in candles:
        if hasattr(c, 'timestamp'):
            core_candles.append(c)
        else:
            from backend.chart.core.schemas import Candle
            core_candles.append(Candle(
                timestamp=c.get('timestamp', 0),
                open=c.get('open', 0),
                high=c.get('high', 0),
                low=c.get('low', 0),
                close=c.get('close', 0),
                volume=c.get('volume', 0)
            ))
    
    swings = detect_swings(core_candles, timeframe)
    swings = score_swings(core_candles, swings)
    swings = classify_swings(swings)
    
    # Convert to legacy format
    result = []
    for s in swings:
        result.append({
            'type': s.kind.upper(),
            'index': s.index,
            'timestamp': s.timestamp,
            'price': s.price,
            'label': s.label,
            'degree': s.degree,
            'strength': s.strength
        })
    
    return result

# Legacy constants
HTF_PHASE_DISPLAY_MAP = {
    'trend_bullish': 'Bullish Trend',
    'trend_bearish': 'Bearish Trend',
    'ranging': 'Ranging',
    'transitional': 'Transitional',
    'accumulation': 'Accumulation',
    'distribution': 'Distribution',
}

def get_htf_for_timeframe(timeframe: str) -> str:
    """Get higher timeframe for a given timeframe."""
    htf_map = {
        '1m': '15m', '3m': '30m', '5m': '1h',
        '15m': '4h', '30m': '4h', '1h': '4h',
        '2h': '1d', '4h': '1d', '6h': '1d',
        '8h': '1d', '12h': '1w', '1d': '1w',
        '3d': '1M', '1w': '1M', '1M': '1M'
    }
    return htf_map.get(timeframe, '4h')

# Export for backward compatibility
__all__ = [
    'detect_swing_structure',
    'HTF_PHASE_DISPLAY_MAP',
    'get_htf_for_timeframe',
    'SwingPoint',
    'StructureBreak',
    'CharacterChange',
]
