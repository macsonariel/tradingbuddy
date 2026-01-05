"""Range Annotations - build range/consolidation annotations."""
from typing import List, Dict

from backend.chart.engines.price_action_engine.engine.schemas import PriceRange


def build_range_boxes(ranges: List[PriceRange]) -> List[Dict]:
    """Build range box annotations.
    
    Creates rectangular zones for consolidation areas.
    """
    boxes = []
    
    for rng in ranges:
        # Active ranges have stronger colors
        opacity = 0.15 if rng.active else 0.08
        stroke_opacity = 0.8 if rng.active else 0.4
        
        boxes.append({
            "type": "range_box",
            "id": f"rb_{rng.id}",
            "high": rng.high,
            "low": rng.low,
            "from_timestamp": rng.start_timestamp,
            "to_timestamp": rng.end_timestamp,
            "active": rng.active,
            "compression": rng.compression,
            "draw": {
                "shape": "rectangle",
                "fill": f"rgba(107, 114, 128, {opacity})",
                "stroke": f"rgba(107, 114, 128, {stroke_opacity})",
                "strokeWidth": 1,
                "extendRight": rng.active,
            }
        })
    
    return boxes


def build_equilibrium_lines(ranges: List[PriceRange]) -> List[Dict]:
    """Build equilibrium (50%) lines for ranges.
    
    Creates horizontal lines at the range midpoint.
    """
    lines = []
    
    for rng in ranges:
        if not rng.active:
            continue  # Only show EQ for active ranges
        
        lines.append({
            "type": "equilibrium_line",
            "id": f"eq_{rng.id}",
            "price": rng.equilibrium,
            "from_timestamp": rng.start_timestamp,
            "label": "EQ",
            "draw": {
                "shape": "horizontal_line",
                "stroke": "#6b7280",
                "strokeWidth": 1,
                "strokeStyle": "dashed",
                "extendRight": True,
                "label": {
                    "text": "EQ",
                    "position": "right",
                    "fontSize": 9,
                    "color": "#6b7280",
                }
            }
        })
    
    return lines


def build_premium_discount_zones(ranges: List[PriceRange]) -> List[Dict]:
    """Build premium and discount zones for ranges.
    
    Creates shaded zones above and below equilibrium.
    """
    zones = []
    
    for rng in ranges:
        if not rng.active:
            continue  # Only show zones for active ranges
        
        # Premium zone (above EQ)
        zones.append({
            "type": "premium_zone",
            "id": f"prm_{rng.id}",
            "high": rng.high,
            "low": rng.premium_zone,
            "from_timestamp": rng.start_timestamp,
            "label": "Premium",
            "draw": {
                "shape": "zone",
                "fill": "rgba(239, 68, 68, 0.08)",
                "stroke": "none",
                "extendRight": True,
            }
        })
        
        # Discount zone (below EQ)
        zones.append({
            "type": "discount_zone",
            "id": f"dsc_{rng.id}",
            "high": rng.discount_zone,
            "low": rng.low,
            "from_timestamp": rng.start_timestamp,
            "label": "Discount",
            "draw": {
                "shape": "zone",
                "fill": "rgba(34, 197, 94, 0.08)",
                "stroke": "none",
                "extendRight": True,
            }
        })
    
    return zones
