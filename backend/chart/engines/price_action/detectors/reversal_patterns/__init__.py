"""
Reversal Patterns Package

Contains detectors for:
- Double Top/Bottom
- Head and Shoulders (regular and inverse)
- Triple Top/Bottom (future)
"""

from .double_top_bottom import DoublePatternDetector
from .head_shoulders import HeadShouldersDetector

__all__ = [
    'DoublePatternDetector',
    'HeadShouldersDetector',
]
