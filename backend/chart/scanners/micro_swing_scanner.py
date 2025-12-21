"""
Micro Swing Scanner Compatibility Shim
Re-exports detect_swing_structure from the new universal_structure module

This file exists to maintain backwards compatibility with the old import path.
Micro swings use higher sensitivity (smaller lookback) for intra-structure detection.
"""

from backend.chart.scanners.universal_structure.swing_scanner import (
    detect_swing_structure as _detect_swing_structure
)


def detect_swing_structure(
    chart_data,
    timeframe="1h",
    sensitivity_factor=1.6,  # Higher sensitivity for micro swings
    **kwargs
):
    """
    Detect micro swing structure (smaller, intra-structure swings)
    
    Uses a higher sensitivity factor by default for identifying
    minor swing points within larger market structure.
    """
    return _detect_swing_structure(
        chart_data=chart_data,
        timeframe=timeframe,
        sensitivity_factor=sensitivity_factor,
        detect_micro=True,  # Micro mode
        **kwargs
    )


__all__ = ['detect_swing_structure']

