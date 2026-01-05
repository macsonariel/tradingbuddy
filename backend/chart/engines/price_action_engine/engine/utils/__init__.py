"""Utility modules."""
from .math_utils import average, percentage_change, normalize, clamp
from .geometry_utils import point_to_line_distance, line_slope
from .validation_utils import validate_candles, validate_price, validate_timestamp
from .id_generator import generate_id, reset_counter
from .enums import Trend, ValueZone, VolatilityState, Alignment

__all__ = [
    # Math
    "average",
    "percentage_change",
    "normalize",
    "clamp",
    # Geometry
    "point_to_line_distance",
    "line_slope",
    # Validation
    "validate_candles",
    "validate_price",
    "validate_timestamp",
    # ID
    "generate_id",
    "reset_counter",
    # Enums
    "Trend",
    "ValueZone",
    "VolatilityState",
    "Alignment",
]
