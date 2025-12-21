"""
Swing Scanner Legacy Compatibility Shim
Re-exports detect_swing_structure from the new universal_structure module

This file exists to maintain backwards compatibility with the old import path.
"""

from backend.chart.scanners.universal_structure.swing_scanner import detect_swing_structure

__all__ = ['detect_swing_structure']
