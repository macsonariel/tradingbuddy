"""Dependencies - module dependency rules.

This module documents which modules can depend on which.
It serves as documentation and can be used for validation.
"""

# Dependency rules for detectors
# Each detector can only depend on schemas and utils
DETECTOR_DEPENDENCIES = {
    "swings.swing_detector": ["schemas", "utils"],
    "swings.swing_classifier": ["schemas"],
    "swings.swing_strength": ["schemas"],
    "structure.structure_break_detector": ["schemas", "utils"],
    "structure.protected_level_tracker": ["schemas", "utils"],
    "ranges.range_detector": ["schemas", "utils"],
    "ranges.compression_detector": ["schemas"],
    "liquidity.equal_level_detector": ["schemas", "utils"],
    "liquidity.trendline_liquidity": ["schemas", "utils"],
    "liquidity.liquidity_sweep_detector": ["schemas", "utils"],
    "imbalance.fvg_detector": ["schemas", "utils"],
}

# FORBIDDEN cross-dependencies for detectors
# Detectors MUST NOT import from each other
FORBIDDEN_DETECTOR_IMPORTS = [
    ("swings", "structure"),
    ("swings", "liquidity"),
    ("swings", "ranges"),
    ("swings", "imbalance"),
    ("structure", "liquidity"),
    ("structure", "ranges"),
    ("structure", "imbalance"),
    ("liquidity", "structure"),
    ("liquidity", "ranges"),
    ("liquidity", "imbalance"),
    ("ranges", "structure"),
    ("ranges", "liquidity"),
    ("ranges", "imbalance"),
    ("imbalance", "structure"),
    ("imbalance", "liquidity"),
    ("imbalance", "ranges"),
]

# Aggregators can import from schemas only
AGGREGATOR_DEPENDENCIES = {
    "structure_aggregator": ["schemas"],
    "liquidity_aggregator": ["schemas"],
    "range_aggregator": ["schemas"],
    "market_snapshot_builder": ["schemas"],
}

# Timeframe modules can import from detectors and schemas
TIMEFRAME_DEPENDENCIES = {
    "htf.*": ["schemas", "detectors"],
    "ltf.*": ["schemas", "detectors"],
    "alignment": ["schemas"],
}

# Orchestration can import from everything except data
ORCHESTRATION_DEPENDENCIES = {
    "analyzer": ["schemas", "timeframe"],
    "pipeline": ["schemas", "detectors"],
}


def validate_import(module: str, importing: str) -> bool:
    """Validate that a module import is allowed.
    
    This is a documentation/validation helper.
    """
    # Placeholder for actual validation logic
    return True
