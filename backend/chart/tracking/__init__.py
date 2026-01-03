"""
Price Proximity Tracking System

Tracks price in relation to significant market structures and generates alerts.
"""

from .price_proximity_tracker import (
    MarketStructure,
    MarketStructureRegistry,
    PriceProximityTracker,
    AlertGenerator,
    AlertManager,
    ProximityAlert,
    StructureType,
    AlertPriority,
    ProximityDirection,
    ProximityConfig
)

from .market_tracker_integration import (
    IntegratedMarketTracker,
    SwingAdapter,
    EventAdapter,
    KeyLevelAdapter,
    ZoneAdapter
)

__all__ = [
    # Core components
    "MarketStructure",
    "MarketStructureRegistry",
    "PriceProximityTracker",
    "AlertGenerator",
    "AlertManager",
    "ProximityAlert",

    # Enums
    "StructureType",
    "AlertPriority",
    "ProximityDirection",

    # Config
    "ProximityConfig",

    # Integration
    "IntegratedMarketTracker",
    "SwingAdapter",
    "EventAdapter",
    "KeyLevelAdapter",
    "ZoneAdapter"
]
