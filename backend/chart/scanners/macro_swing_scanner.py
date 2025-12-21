"""
Macro Swing Scanner Compatibility Shim
Re-exports detect_swing_structure from the new universal_structure module

This file exists to maintain backwards compatibility with the old import path.
Macro swings use lower sensitivity (larger lookback) for higher-timeframe structure.
"""

from backend.chart.scanners.universal_structure.swing_scanner import (
    detect_swing_structure as _detect_swing_structure
)


def detect_swing_structure(
    chart_data,
    timeframe="1h",
    sensitivity_factor=0.5,  # Lower sensitivity for macro swings
    **kwargs
):
    """
    Detect macro swing structure (larger, higher-timeframe swings)
    
    Uses a lower sensitivity factor by default for identifying
    major swing points rather than minor intra-structure swings.
    """
    return _detect_swing_structure(
        chart_data=chart_data,
        timeframe=timeframe,
        sensitivity_factor=sensitivity_factor,
        detect_micro=False,  # Macro mode
        **kwargs
    )


__all__ = ['detect_swing_structure']

