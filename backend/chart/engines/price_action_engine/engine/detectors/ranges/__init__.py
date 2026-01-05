"""Range detectors."""
from .range_detector import RangeDetector, RangeDetectorConfig, detect_ranges
from .compression_detector import CompressionDetector, detect_compression

__all__ = [
    "RangeDetector",
    "RangeDetectorConfig",
    "detect_ranges",
    "CompressionDetector",
    "detect_compression",
]
