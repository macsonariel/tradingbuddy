"""Price Action Engine - Main Entry Point

A modular, contract-based price action analysis engine.
"""
from backend.chart.engines.price_action_engine.engine.schemas import (
    # Market
    Candle, TimeframeContext,
    # Structure
    SwingPoint, StructureBreak, ProtectedLevel,
    # Range
    PriceRange,
    # Liquidity
    LiquidityPool, LiquiditySweep,
    # Imbalance
    FairValueGap,
    # Snapshot
    MarketSnapshot, MultiTimeframeSnapshot,
)
from backend.chart.engines.price_action_engine.engine.orchestration import PriceActionAnalyzer, analyze, run_pipeline

__version__ = "1.0.0"

__all__ = [
    # Main entry points
    "PriceActionAnalyzer",
    "analyze",
    "run_pipeline",
    # Schemas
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
