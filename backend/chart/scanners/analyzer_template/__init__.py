"""
Analyzer Template Module

Universal market structure model for aggregating and analyzing
data from various scanners and analyzers.
"""

from .market_structure_model import (
    # Enums
    MarketPhase,
    MarketDirection,
    SwingType,
    SwingStructure,
    SwingClass,
    EventType,
    LevelType,
    
    # Data Classes
    SwingPoint,
    StructureEvent,
    PhaseSegment,
    KeyLevel,
    MarketContext,
    
    # Main Model
    UniversalMarketStructure
)

__all__ = [
    # Enums
    "MarketPhase",
    "MarketDirection",
    "SwingType",
    "SwingStructure",
    "SwingClass",
    "EventType",
    "LevelType",
    
    # Data Classes
    "SwingPoint",
    "StructureEvent",
    "PhaseSegment",
    "KeyLevel",
    "MarketContext",
    
    # Main Model
    "UniversalMarketStructure"
]
