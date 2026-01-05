"""Structure Annotations - build structure-related annotations."""
from typing import List, Dict

from backend.chart.engines.price_action_engine.engine.schemas import SwingPoint, StructureBreak, ProtectedLevel


def build_swing_lines(swings: List[SwingPoint]) -> List[Dict]:
    """Build swing connection lines (zigzag pattern).
    
    Creates lines connecting alternating swing highs and lows.
    """
    if len(swings) < 2:
        return []
    
    # Sort by index
    sorted_swings = sorted(swings, key=lambda s: s.index)
    
    lines = []
    for i in range(1, len(sorted_swings)):
        prev = sorted_swings[i - 1]
        curr = sorted_swings[i]
        
        # Determine color based on direction
        if curr.price > prev.price:
            color = "#22c55e"  # Green for up
        else:
            color = "#ef4444"  # Red for down
        
        lines.append({
            "type": "swing_line",
            "id": f"sl_{prev.id}_{curr.id}",
            "from": {
                "timestamp": prev.timestamp,
                "price": prev.price,
            },
            "to": {
                "timestamp": curr.timestamp,
                "price": curr.price,
            },
            "color": color,
            "draw": {
                "shape": "line",
                "stroke": color,
                "strokeWidth": 1.5,
                "opacity": 0.8,
            }
        })
    
    return lines


def build_structure_levels(
    breaks: List[StructureBreak],
    current_timestamp: int
) -> List[Dict]:
    """Build horizontal lines at structure break levels."""
    annotations = []
    
    for brk in breaks:
        color = "#22c55e" if brk.direction == "up" else "#ef4444"
        
        annotations.append({
            "type": "structure_level",
            "id": f"strl_{brk.id}",
            "price": brk.level,
            "from_timestamp": brk.break_timestamp,
            "to_timestamp": current_timestamp,
            "break_type": brk.type,
            "direction": brk.direction,
            "color": color,
            "draw": {
                "shape": "horizontal_line",
                "stroke": color,
                "strokeWidth": 1,
                "style": "solid",
                "opacity": 0.5,
            }
        })
    
    return annotations


def build_bos_choch_labels(breaks: List[StructureBreak]) -> List[Dict]:
    """Build BOS/CHoCH labels at break points."""
    labels = []
    
    for brk in breaks:
        if brk.type == "BOS":
            color = "#22c55e" if brk.direction == "up" else "#ef4444"
            bg_color = "rgba(34, 197, 94, 0.2)" if brk.direction == "up" else "rgba(239, 68, 68, 0.2)"
        else:
            color = "#3b82f6" if brk.direction == "up" else "#f97316"
            bg_color = "rgba(59, 130, 246, 0.2)" if brk.direction == "up" else "rgba(249, 115, 22, 0.2)"
        
        # Position label above or below based on direction
        offset = 10 if brk.direction == "up" else -10
        
        labels.append({
            "type": "structure_label",
            "id": f"lbl_{brk.id}",
            "text": brk.type,
            "timestamp": brk.break_timestamp,
            "price": brk.break_price,
            "offset": offset,
            "color": color,
            "draw": {
                "shape": "label",
                "text": brk.type,
                "fontSize": 10,
                "fontWeight": "bold",
                "fill": color,
                "background": bg_color,
                "padding": {"x": 4, "y": 2},
                "borderRadius": 2,
            }
        })
    
    return labels
