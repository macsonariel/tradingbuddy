"""Price Action Engine Detectors - Delegates to Core Engine.

ARCHITECTURE:
=============
The Price Action Engine follows a delegation pattern where Core Engine
provides the base detection logic, and PA Engine adds its own filtering
and configuration on top.

Pattern: CORE ENGINE → PA ENGINE ADAPTER → PA-SPECIFIC FEATURES

Re-exports from Core (direct inheritance):
- Swings: SwingDetector, SwingClassifier, SwingStrengthScorer
- Zones: SupplyDemandDetector, ZoneDetectorConfig

Delegates to Core (adapter pattern):
- Structure: StructureBreakDetector → Core's StructureDetector
- FVG: FVGDetector → Core's FVGDetector (adds percent filtering)
- Ranges: RangeDetector → Core's RangeDetector (adds compression scoring)
- Liquidity: EqualLevelDetector → Core's LiquidityDetector.detect_range_liquidity
- Sweeps: LiquiditySweepDetector → Core's LiquidityDetector.detect_sweeps

PA-specific additions:
- CompressionDetector: Range compression analysis
- Sweep classification: stop_hunt vs breakout
- Respect counting for FVGs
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
