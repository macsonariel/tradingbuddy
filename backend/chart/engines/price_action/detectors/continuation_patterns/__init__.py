"""
Continuation Patterns Package

Contains detectors for:
- Flags (bull/bear)
- Pennants (bull/bear)
- Triangles (ascending, descending)
- Rectangles
- Wedges (rising, falling)
"""

from .flags import FlagDetector
from .pennants import PennantDetector
from .triangles import TriangleDetector
from .rectangles import RectangleDetector
from .wedges import WedgeDetector

__all__ = [
    'FlagDetector',
    'PennantDetector',
    'TriangleDetector',
    'RectangleDetector',
    'WedgeDetector',
]
