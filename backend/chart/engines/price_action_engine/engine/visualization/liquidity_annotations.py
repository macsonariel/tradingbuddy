"""Liquidity Annotations - build liquidity-related annotations."""
from typing import List, Dict

from backend.chart.engines.price_action_engine.engine.schemas import LiquidityPool, LiquiditySweep


def build_equal_level_zones(pools: List[LiquidityPool]) -> List[Dict]:
    """Build equal high/low liquidity zones.
    
    Creates horizontal zones where liquidity is resting.
    """
    zones = []
    
    for pool in pools:
        if pool.swept:
            continue
        
        # Color based on type
        if pool.type == "equal_highs":
            color = "#ef4444"
            fill = "rgba(239, 68, 68, 0.15)"
            label = f"EQH ×{pool.touch_count}"
        else:
            color = "#22c55e"
            fill = "rgba(34, 197, 94, 0.15)"
            label = f"EQL ×{pool.touch_count}"
        
        # Zone height based on price tolerance
        zone_height = pool.price * 0.001  # 0.1% zone
        
        zones.append({
            "type": "liquidity_zone",
            "id": f"lz_{pool.id}",
            "pool_type": pool.type,
            "price": pool.price,
            "high": pool.price + zone_height,
            "low": pool.price - zone_height,
            "from_timestamp": pool.first_timestamp,
            "touch_count": pool.touch_count,
            "strength": pool.strength,
            "label": label,
            "color": color,
            "draw": {
                "shape": "zone",
                "fill": fill,
                "stroke": color,
                "strokeWidth": 1.5,
                "strokeStyle": "dotted",
                "extendRight": True,
                "label": {
                    "text": label,
                    "position": "right",
                    "fontSize": 9,
                    "color": color,
                }
            }
        })
    
    return zones


def build_sweep_markers(sweeps: List[LiquiditySweep]) -> List[Dict]:
    """Build sweep event markers.
    
    Creates visual markers where liquidity was taken.
    """
    markers = []
    
    for sweep in sweeps:
        # Color based on direction
        if sweep.direction == "up":
            color = "#ef4444"
            icon = "↑"
        else:
            color = "#22c55e"
            icon = "↓"
        
        # Label based on sweep type
        label = "SWEEP" if sweep.reversed else "BREAK"
        
        markers.append({
            "type": "sweep_marker",
            "id": f"swm_{sweep.id}",
            "pool_id": sweep.pool_id,
            "sweep_type": sweep.sweep_type,
            "direction": sweep.direction,
            "pool_price": sweep.pool_price,
            "sweep_price": sweep.sweep_price,
            "timestamp": sweep.timestamp,
            "reversed": sweep.reversed,
            "label": label,
            "color": color,
            "draw": {
                "shape": "marker",
                "x": sweep.timestamp,
                "y": sweep.sweep_price,
                "icon": icon,
                "label": label,
                "fontSize": 9,
                "color": color,
                "background": "rgba(0, 0, 0, 0.7)",
                "padding": 3,
            }
        })
    
    return markers


def build_liquidity_arrows(sweeps: List[LiquiditySweep]) -> List[Dict]:
    """Build arrows showing sweep direction.
    
    Creates arrows from pool level to sweep price.
    """
    arrows = []
    
    for sweep in sweeps:
        color = "#ef4444" if sweep.direction == "up" else "#22c55e"
        
        arrows.append({
            "type": "sweep_arrow",
            "id": f"swa_{sweep.id}",
            "from": {
                "timestamp": sweep.timestamp,
                "price": sweep.pool_price,
            },
            "to": {
                "timestamp": sweep.timestamp,
                "price": sweep.sweep_price,
            },
            "color": color,
            "draw": {
                "shape": "arrow",
                "stroke": color,
                "strokeWidth": 2,
                "arrowSize": 6,
                "opacity": 0.8,
            }
        })
    
    return arrows
