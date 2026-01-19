"""
Neutral Pattern Detectors

This module contains detectors for neutral chart patterns that don't have
an inherent directional bias. These patterns can break either direction
and are often continuation patterns but can also mark reversals.

Patterns included:
- Symmetrical Triangle (coiling pattern, breaks either way)
- Rectangle/Range (flat support and resistance, breaks either way)
"""

from .triangles import SymmetricalTriangleDetector
from .rectangles import RectangleDetector

__all__ = [
    'SymmetricalTriangleDetector',
    'RectangleDetector',
]

