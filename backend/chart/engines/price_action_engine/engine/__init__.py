"""Price Action Engine Package."""
import sys
import os

# Ensure project root is in path
_current_dir = os.path.dirname(os.path.abspath(__file__))
_price_action_engine = os.path.dirname(_current_dir)  # price_action_engine
_chart_engines = os.path.dirname(_price_action_engine)  # engines
_chart = os.path.dirname(_chart_engines)              # chart
_backend = os.path.dirname(_chart)                    # backend
_project_root = os.path.dirname(_backend)             # project root

if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

from backend.chart.engines.price_action_engine.engine.main import (
    PriceActionAnalyzer,
    analyze,
    run_pipeline,
    Candle,
    TimeframeContext,
    SwingPoint,
    StructureBreak,
    ProtectedLevel,
    PriceRange,
    LiquidityPool,
    LiquiditySweep,
    FairValueGap,
    MarketSnapshot,
    MultiTimeframeSnapshot,
)

__version__ = "1.0.0"

__all__ = [
    "PriceActionAnalyzer",
    "analyze",
    "run_pipeline",
    "Candle",
    "TimeframeContext",
    "SwingPoint",
    "StructureBreak",
    "ProtectedLevel",
    "PriceRange",
    "LiquidityPool",
    "LiquiditySweep",
    "FairValueGap",
    "MarketSnapshot",
    "MultiTimeframeSnapshot",
]
