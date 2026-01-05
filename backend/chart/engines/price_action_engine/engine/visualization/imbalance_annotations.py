"""Imbalance Annotations - build FVG/imbalance annotations."""
from typing import List, Dict

from backend.chart.engines.price_action_engine.engine.schemas import FairValueGap


def build_fvg_boxes(fvgs: List[FairValueGap]) -> List[Dict]:
    """Build FVG box annotations.
    
    Creates rectangular zones for Fair Value Gaps.
    """
    boxes = []
    
    for fvg in fvgs:
        if fvg.filled:
            continue  # Don't show filled FVGs
        
        # Color based on direction
        if fvg.direction == "bullish":
            fill = "rgba(34, 197, 94, 0.15)"
            stroke = "#22c55e"
        else:
            fill = "rgba(239, 68, 68, 0.15)"
            stroke = "#ef4444"
        
        # Adjust opacity based on fill percentage
        if fvg.fill_percentage > 0:
            opacity_modifier = 1 - (fvg.fill_percentage * 0.5)
            fill = fill.replace("0.15", str(0.15 * opacity_modifier))
        
        boxes.append({
            "type": "fvg_box",
            "id": f"fvg_{fvg.id}",
            "direction": fvg.direction,
            "high": fvg.high,
            "low": fvg.low,
            "midpoint": fvg.midpoint,
            "timestamp": fvg.timestamp,
            "size": fvg.size,
            "respects": fvg.respects,
            "fill_percentage": fvg.fill_percentage,
            "draw": {
                "shape": "rectangle",
                "fill": fill,
                "stroke": stroke,
                "strokeWidth": 1,
                "extendRight": True,
            }
        })
    
    return boxes


def build_fvg_midlines(fvgs: List[FairValueGap]) -> List[Dict]:
    """Build FVG midpoint lines.
    
    Creates dashed lines at the 50% level of each FVG.
    """
    midlines = []
    
    for fvg in fvgs:
        if fvg.filled:
            continue
        
        color = "#22c55e" if fvg.direction == "bullish" else "#ef4444"
        
        midlines.append({
            "type": "fvg_midline",
            "id": f"fvgm_{fvg.id}",
            "price": fvg.midpoint,
            "timestamp": fvg.timestamp,
            "direction": fvg.direction,
            "draw": {
                "shape": "horizontal_line",
                "stroke": color,
                "strokeWidth": 1,
                "strokeStyle": "dotted",
                "extendRight": True,
                "opacity": 0.5,
            }
        })
    
    return midlines


def build_fvg_labels(fvgs: List[FairValueGap]) -> List[Dict]:
    """Build FVG labels.
    
    Creates labels showing FVG size and respects count.
    """
    labels = []
    
    for fvg in fvgs:
        if fvg.filled:
            continue
        
        color = "#22c55e" if fvg.direction == "bullish" else "#ef4444"
        
        # Build label text
        label_text = "FVG"
        if fvg.respects > 0:
            label_text += f" ×{fvg.respects}"
        
        labels.append({
            "type": "fvg_label",
            "id": f"fvgl_{fvg.id}",
            "text": label_text,
            "timestamp": fvg.timestamp,
            "price": fvg.midpoint,
            "direction": fvg.direction,
            "draw": {
                "shape": "label",
                "text": label_text,
                "fontSize": 9,
                "color": color,
                "background": "rgba(0, 0, 0, 0.6)",
                "padding": 3,
                "position": "right",
            }
        })
    
    return labels
