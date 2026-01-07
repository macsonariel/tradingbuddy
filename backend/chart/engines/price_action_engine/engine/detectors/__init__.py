"""All detectors - FACT DETECTION ONLY.

NOTE: Core detectors are available in backend.chart.core.detectors
These engine-specific detectors remain for backward compatibility
and have engine-specific configurations.
"""
from .swings import (
    SwingDetector, SwingDetectorConfig, detect_swings,
    SwingClassifier, classify_swings,
    SwingStrengthScorer, score_swings,
)
from .structure import (
    StructureBreakDetector, StructureBreakDetectorConfig, detect_structure_breaks,
    ProtectedLevelTracker, track_protected_levels,
)
from .ranges import (
    RangeDetector, RangeDetectorConfig, detect_ranges,
    CompressionDetector, detect_compression,
)
from .liquidity import (
    EqualLevelDetector, EqualLevelConfig, detect_equal_levels,
    TrendlineLiquidityDetector, detect_trendline_liquidity,
    LiquiditySweepDetector, SweepDetectorConfig, detect_liquidity_sweeps,
)
from .imbalance import FVGDetector, FVGDetectorConfig, detect_fvgs
from .zones import (
    SupplyDemandDetector, detect_supply_demand_zones,
    update_zone_status, ZoneDetectorConfig,
)

__all__ = [
    # Swings
    "SwingDetector", "SwingDetectorConfig", "detect_swings",
    "SwingClassifier", "classify_swings",
    "SwingStrengthScorer", "score_swings",
    # Structure
    "StructureBreakDetector", "StructureBreakDetectorConfig", "detect_structure_breaks",
    "ProtectedLevelTracker", "track_protected_levels",
    # Ranges
    "RangeDetector", "RangeDetectorConfig", "detect_ranges",
    "CompressionDetector", "detect_compression",
    # Liquidity
    "EqualLevelDetector", "EqualLevelConfig", "detect_equal_levels",
    "TrendlineLiquidityDetector", "detect_trendline_liquidity",
    "LiquiditySweepDetector", "SweepDetectorConfig", "detect_liquidity_sweeps",
    # Imbalance
    "FVGDetector", "FVGDetectorConfig", "detect_fvgs",
    # Supply/Demand Zones
    "SupplyDemandDetector", "detect_supply_demand_zones",
    "update_zone_status", "ZoneDetectorConfig",
]
