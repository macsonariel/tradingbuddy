"""Rendering Package - Centralized Drawing Control.

This package provides the RenderOrchestrator which controls what drawings
are displayed on the chart based on zone boundaries.

Main Components:
- RenderOrchestrator: Central controller for filtering drawings by zone
- DrawingZone: Zone between external swing points
- ZoneFilter: Utility functions for filtering data by zone boundaries

Usage:
    from backend.chart.rendering import RenderOrchestrator, render_for_zone
    
    # Get filtered data for the most recent zone only
    filtered = render_for_zone(snapshot)
"""

from backend.chart.rendering.render_orchestrator import (
    RenderOrchestrator,
    DrawingZone,
    ZoneDirection,
    detect_drawing_zones,
    render_for_zone,
    get_active_zone,
)

__all__ = [
    'RenderOrchestrator',
    'DrawingZone', 
    'ZoneDirection',
    'detect_drawing_zones',
    'render_for_zone',
    'get_active_zone',
]

