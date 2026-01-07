"""PA Engine Zone Detectors.

Re-exports from core detectors for backward compatibility.
"""
from backend.chart.engines.core.detectors.zone_detector import (
    SupplyDemandDetector,
    detect_supply_demand_zones,
    update_zone_status,
    ZoneDetectorConfig,
)

__all__ = [
    "SupplyDemandDetector",
    "detect_supply_demand_zones",
    "update_zone_status",
    "ZoneDetectorConfig",
]
