"""Core Detectors Package - Fact Detection Only.

All detectors follow the contract:
- FACT DETECTION ONLY
- NO interpretation
- NO phase decisions
- NO concept-specific terminology

Detectors output neutral data models that can be
interpreted by concept-specific interpreters.
"""

from .swing_detector import SwingDetector, detect_swings
from .swing_strength import SwingStrengthScorer, score_swings
from .swing_classifier import SwingClassifier, classify_swings
from .structure_detector import StructureDetector, detect_structure_events
from .leg_detector import LegDetector, detect_legs
from .level_tracker import LevelTracker, track_levels
from .liquidity_detector import LiquidityDetector, detect_liquidity
from .fvg_detector import FVGDetector, detect_fvgs
from .range_detector import RangeDetector, detect_ranges
from .zone_detector import (
    SupplyDemandDetector, detect_supply_demand_zones,
    update_zone_status, ZoneDetectorConfig
)
from .pattern_detector import (
    CandlestickPatternDetector, detect_patterns, PatternDetectorConfig
)

__all__ = [
    # Swings
    "SwingDetector", "detect_swings",
    "SwingStrengthScorer", "score_swings",
    "SwingClassifier", "classify_swings",
    # Structure
    "StructureDetector", "detect_structure_events",
    # Legs
    "LegDetector", "detect_legs",
    # Levels
    "LevelTracker", "track_levels",
    # Liquidity
    "LiquidityDetector", "detect_liquidity",
    # FVG
    "FVGDetector", "detect_fvgs",
    # Ranges
    "RangeDetector", "detect_ranges",
    # Supply/Demand Zones
    "SupplyDemandDetector", "detect_supply_demand_zones",
    "update_zone_status", "ZoneDetectorConfig",
    # Candlestick Patterns
    "CandlestickPatternDetector", "detect_patterns", "PatternDetectorConfig",
]
