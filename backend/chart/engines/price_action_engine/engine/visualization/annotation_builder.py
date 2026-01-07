"""Annotation Builder - build chart annotations from price action data.

Converts MarketSnapshot data into D3-compatible annotation objects.
"""
from typing import List, Dict, Any, Optional
from dataclasses import asdict

from backend.chart.engines.price_action_engine.engine.schemas import (
    MarketSnapshot, MultiTimeframeSnapshot,
    SwingPoint, StructureBreak, ProtectedLevel,
    PriceRange, LiquidityPool, LiquiditySweep, FairValueGap
)


class AnnotationBuilder:
    """Build chart annotations from price action data.
    
    Converts detected facts into D3-compatible drawing instructions.
    """
    
    def __init__(self, config: Optional[Dict] = None):
        self.config = config or {}
        # Default colors
        self.colors = {
            "swing_high": "#ef4444",      # Red
            "swing_low": "#22c55e",       # Green
            "bos_up": "#22c55e",          # Green
            "bos_down": "#ef4444",        # Red
            "choch_up": "#3b82f6",        # Blue
            "choch_down": "#f97316",      # Orange
            "protected_high": "#fbbf24",  # Yellow
            "protected_low": "#a855f7",   # Purple
            "range": "#6b7280",           # Gray
            "fvg_bullish": "rgba(34, 197, 94, 0.2)",   # Green transparent
            "fvg_bearish": "rgba(239, 68, 68, 0.2)",   # Red transparent
            "liquidity_high": "#ef4444",  # Red
            "liquidity_low": "#22c55e",   # Green
        }
    
    def build_all(self, snapshot: MarketSnapshot) -> Dict[str, List[Dict]]:
        """Build all annotations from a market snapshot.
        
        Returns:
            Dict with annotation categories as keys
        """
        # Build recent events annotations
        recent_events = []
        if hasattr(snapshot, 'recent_events') and snapshot.recent_events:
            recent_events = [
                e.to_dict() if hasattr(e, 'to_dict') else e 
                for e in snapshot.recent_events
            ]
        
        # Build actionable context
        actionable = None
        if hasattr(snapshot, 'actionable') and snapshot.actionable:
            actionable = snapshot.actionable.to_dict() if hasattr(snapshot.actionable, 'to_dict') else snapshot.actionable
        
        # Build market analysis
        analysis = None
        if hasattr(snapshot, 'analysis') and snapshot.analysis:
            analysis = snapshot.analysis.to_dict() if hasattr(snapshot.analysis, 'to_dict') else snapshot.analysis
        
        return {
            "swings": self.build_swing_annotations(snapshot.swings),
            "structure_breaks": self.build_structure_annotations(snapshot.structure_breaks),
            "protected_levels": self.build_level_annotations(snapshot.protected_levels),
            "ranges": self.build_range_annotations(snapshot.ranges),
            "liquidity_pools": self.build_liquidity_annotations(snapshot.liquidity_pools),
            "sweeps": self.build_sweep_annotations(snapshot.recent_sweeps),
            "fvgs": self.build_fvg_annotations(snapshot.fair_value_gaps),
            "recent_events": recent_events,
            "actionable": actionable,
            "analysis": analysis,
        }
    
    def build_swing_annotations(self, swings: List[SwingPoint]) -> List[Dict]:
        """Build swing point annotations."""
        annotations = []
        
        for swing in swings:
            color = self.colors["swing_high"] if swing.kind == "high" else self.colors["swing_low"]
            
            annotations.append({
                "type": "swing",
                "id": swing.id,
                "timestamp": swing.timestamp,
                "price": swing.price,
                "kind": swing.kind,
                "degree": swing.degree,
                "label": swing.label,
                "strength": swing.strength,
                "color": color,
                # D3 drawing instructions
                "draw": {
                    "shape": "circle",
                    "radius": 4 if swing.degree == "internal" else 6,
                    "fill": color,
                    "stroke": "#ffffff",
                    "strokeWidth": 1,
                }
            })
        
        return annotations
    
    def build_structure_annotations(self, breaks: List[StructureBreak]) -> List[Dict]:
        """Build structure break annotations."""
        annotations = []
        
        for brk in breaks:
            if brk.type == "BOS":
                color = self.colors["bos_up"] if brk.direction == "up" else self.colors["bos_down"]
            else:
                color = self.colors["choch_up"] if brk.direction == "up" else self.colors["choch_down"]
            
            annotations.append({
                "annotation_type": "structure_break",
                "type": brk.type,  # "BOS" or "CHoCH" - used for label display
                "id": brk.id,
                "break_type": brk.type,  # Keep for backwards compatibility
                "direction": brk.direction,
                "level": brk.level,
                "break_price": brk.break_price,
                "timestamp": brk.break_timestamp,
                "strength": brk.strength,
                "color": color,
                # D3 drawing instructions
                "draw": {
                    "shape": "label",
                    "text": f"{brk.type}",
                    "fontSize": 10,
                    "fill": color,
                    "background": "rgba(0,0,0,0.7)",
                    "padding": 4,
                }
            })
        
        return annotations
    
    def build_level_annotations(self, levels: List[ProtectedLevel]) -> List[Dict]:
        """Build protected level annotations."""
        annotations = []
        
        for level in levels:
            if level.broken:
                continue  # Don't show broken levels
            
            color = self.colors["protected_high"] if level.kind == "high" else self.colors["protected_low"]
            
            annotations.append({
                "type": "protected_level",
                "id": level.id,
                "price": level.price,
                "kind": level.kind,
                "timestamp": level.timestamp,
                "color": color,
                # D3 drawing instructions
                "draw": {
                    "shape": "horizontal_line",
                    "style": "dashed",
                    "stroke": color,
                    "strokeWidth": 1,
                    "extendRight": True,
                }
            })
        
        return annotations
    
    def build_range_annotations(self, ranges: List[PriceRange]) -> List[Dict]:
        """Build range/consolidation annotations."""
        annotations = []
        
        for rng in ranges:
            annotations.append({
                "type": "range",
                "id": rng.id,
                "high": rng.high,
                "low": rng.low,
                "equilibrium": rng.equilibrium,
                "premium_zone": rng.premium_zone,
                "discount_zone": rng.discount_zone,
                "start_timestamp": rng.start_timestamp,
                "end_timestamp": rng.end_timestamp,
                "active": rng.active,
                "compression": rng.compression,
                "color": self.colors["range"],
                # D3 drawing instructions
                "draw": {
                    "shape": "rectangle",
                    "fill": "rgba(107, 114, 128, 0.1)",
                    "stroke": self.colors["range"],
                    "strokeWidth": 1,
                    "zones": [
                        {"price": rng.premium_zone, "label": "Premium", "color": "rgba(239, 68, 68, 0.1)"},
                        {"price": rng.equilibrium, "label": "EQ", "color": "rgba(107, 114, 128, 0.2)"},
                        {"price": rng.discount_zone, "label": "Discount", "color": "rgba(34, 197, 94, 0.1)"},
                    ]
                }
            })
        
        return annotations
    
    def build_liquidity_annotations(self, pools: List[LiquidityPool]) -> List[Dict]:
        """Build liquidity pool annotations."""
        annotations = []
        
        for pool in pools:
            if pool.swept:
                continue  # Don't show swept pools
            
            color = self.colors["liquidity_high"] if pool.type == "equal_highs" else self.colors["liquidity_low"]
            
            annotations.append({
                "type": "liquidity_pool",
                "id": pool.id,
                "pool_type": pool.type,
                "price": pool.price,
                "touch_count": pool.touch_count,
                "strength": pool.strength,
                "first_timestamp": pool.first_timestamp,
                "last_timestamp": pool.last_timestamp,
                "color": color,
                # D3 drawing instructions
                "draw": {
                    "shape": "horizontal_zone",
                    "fill": f"{color}20",  # 20% opacity
                    "stroke": color,
                    "strokeWidth": 2,
                    "style": "dotted",
                    "label": f"EQH x{pool.touch_count}" if pool.type == "equal_highs" else f"EQL x{pool.touch_count}",
                }
            })
        
        return annotations
    
    def build_sweep_annotations(self, sweeps: List[LiquiditySweep]) -> List[Dict]:
        """Build liquidity sweep annotations."""
        annotations = []
        
        for sweep in sweeps:
            color = "#ef4444" if sweep.direction == "up" else "#22c55e"
            
            annotations.append({
                "type": "liquidity_sweep",
                "id": sweep.id,
                "pool_id": sweep.pool_id,
                "sweep_type": sweep.sweep_type,
                "direction": sweep.direction,
                "pool_price": sweep.pool_price,
                "sweep_price": sweep.sweep_price,
                "timestamp": sweep.timestamp,
                "reversed": sweep.reversed,
                "color": color,
                # D3 drawing instructions
                "draw": {
                    "shape": "arrow",
                    "from_price": sweep.pool_price,
                    "to_price": sweep.sweep_price,
                    "stroke": color,
                    "strokeWidth": 2,
                    "label": "SWEEP" if sweep.reversed else "BREAK",
                }
            })
        
        return annotations
    
    def build_fvg_annotations(self, fvgs: List[FairValueGap]) -> List[Dict]:
        """Build Fair Value Gap annotations."""
        annotations = []
        
        for fvg in fvgs:
            if fvg.filled:
                continue  # Don't show filled FVGs
            
            color = self.colors["fvg_bullish"] if fvg.direction == "bullish" else self.colors["fvg_bearish"]
            border_color = "#22c55e" if fvg.direction == "bullish" else "#ef4444"
            
            annotations.append({
                "type": "fvg",
                "id": fvg.id,
                "direction": fvg.direction,
                "high": fvg.high,
                "low": fvg.low,
                "midpoint": fvg.midpoint,
                "timestamp": fvg.timestamp,
                "filled": fvg.filled,
                "fill_percentage": fvg.fill_percentage,
                "color": color,
                # D3 drawing instructions
                "draw": {
                    "shape": "rectangle",
                    "fill": color,
                    "stroke": border_color,
                    "strokeWidth": 1,
                    "extendRight": True,
                    "midline": True,
                }
            })
        
        return annotations


def build_annotations(snapshot: MarketSnapshot) -> Dict[str, List[Dict]]:
    """Functional API for building annotations."""
    builder = AnnotationBuilder()
    return builder.build_all(snapshot)


def build_mtf_annotations(mtf: MultiTimeframeSnapshot) -> Dict[str, Dict]:
    """Build annotations for multi-timeframe snapshot."""
    builder = AnnotationBuilder()
    return {
        "htf": builder.build_all(mtf.htf),
        "ltf": builder.build_all(mtf.ltf),
        "alignment": mtf.alignment,
    }
