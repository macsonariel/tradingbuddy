"""Geometry utilities."""
from typing import Tuple


def point_to_line_distance(
    point: Tuple[float, float],
    line_start: Tuple[float, float],
    line_end: Tuple[float, float]
) -> float:
    """Calculate perpendicular distance from point to line."""
    x0, y0 = point
    x1, y1 = line_start
    x2, y2 = line_end
    
    dx = x2 - x1
    dy = y2 - y1
    
    if dx == 0 and dy == 0:
        return ((x0 - x1) ** 2 + (y0 - y1) ** 2) ** 0.5
    
    t = max(0, min(1, ((x0 - x1) * dx + (y0 - y1) * dy) / (dx * dx + dy * dy)))
    
    proj_x = x1 + t * dx
    proj_y = y1 + t * dy
    
    return ((x0 - proj_x) ** 2 + (y0 - proj_y) ** 2) ** 0.5


def line_slope(
    p1: Tuple[float, float],
    p2: Tuple[float, float]
) -> float:
    """Calculate slope of line between two points."""
    dx = p2[0] - p1[0]
    if dx == 0:
        return float('inf')
    return (p2[1] - p1[1]) / dx
