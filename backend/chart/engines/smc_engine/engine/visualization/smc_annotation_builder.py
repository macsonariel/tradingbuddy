"""SMC Annotation Builder - convert SMC analysis to D3-ready annotations."""
from typing import Dict, Any, List
from backend.chart.engines.smc_engine.engine.schemas import SMCSnapshot


def build_smc_annotations(snapshot: SMCSnapshot) -> Dict[str, Any]:
    """Convert SMCSnapshot to D3-ready annotation format.
    
    Args:
        snapshot: Complete SMC analysis snapshot
        
    Returns:
        Dictionary with annotations for each SMC element type
    """
    return {
        'order_blocks': _build_order_block_annotations(snapshot),
        'breaker_blocks': _build_breaker_block_annotations(snapshot),
        'inducements': _build_inducement_annotations(snapshot),
        'kill_zones': _build_kill_zone_annotations(snapshot),
        'ote_zones': _build_ote_zone_annotations(snapshot),
        'meta': {
            'symbol': snapshot.symbol,
            'timeframe': snapshot.timeframe,
            'timestamp': snapshot.timestamp,
            'current_price': snapshot.current_price,
            'in_kill_zone': snapshot.in_kill_zone,
            'active_kill_zone': snapshot.active_kill_zone.name if snapshot.active_kill_zone else None
        }
    }


def _build_order_block_annotations(snapshot: SMCSnapshot) -> List[Dict[str, Any]]:
    """Build Order Block annotations."""
    annotations = []
    
    for ob in snapshot.order_blocks:
        # Get confidence data if available
        confidence_score = round(ob.strength * 100, 1)
        confidence_rating = getattr(ob, '_confidence_rating', 'medium')
        
        annotations.append({
            'id': ob.id,
            'type': 'order_block',
            'timestamp': ob.timestamp,
            'index': ob.index,
            'high': ob.high,
            'low': ob.low,
            'midpoint': ob.midpoint,
            'direction': ob.direction,
            'status': ob.status,
            'strength': ob.strength,
            'confidence_score': confidence_score,
            'confidence_rating': confidence_rating,
            'mitigated_percent': ob.mitigated_percent,
            'touches': ob.touches,
            'is_fresh': ob.is_fresh,
            'label': f"{'Demand' if ob.direction == 'bullish' else 'Supply'} OB",
            'draw': {
                'shape': 'rectangle',
                'fill': 'rgba(34, 197, 94, 0.15)' if ob.direction == 'bullish' else 'rgba(239, 68, 68, 0.15)',
                'stroke': '#22c55e' if ob.direction == 'bullish' else '#ef4444',
                'strokeWidth': 2 if ob.is_fresh else 1,
                'strokeDasharray': None if ob.is_fresh else '4,4',
                'extend_right': ob.is_fresh,
                'opacity': 1.0 if confidence_rating == 'high' else (0.7 if confidence_rating == 'medium' else 0.4)
            }
        })
    
    return annotations


def _build_breaker_block_annotations(snapshot: SMCSnapshot) -> List[Dict[str, Any]]:
    """Build Breaker Block annotations."""
    annotations = []
    
    for bb in snapshot.breaker_blocks:
        annotations.append({
            'id': bb.id,
            'type': 'breaker_block',
            'timestamp': bb.timestamp,
            'broken_timestamp': bb.broken_timestamp,
            'high': bb.high,
            'low': bb.low,
            'direction': bb.direction,
            'retested': bb.retested,
            'label': f"Breaker {'↑' if bb.direction == 'bullish' else '↓'}",
            'draw': {
                'shape': 'rectangle',
                'fill': 'rgba(147, 51, 234, 0.15)',  # Purple
                'stroke': '#9333ea',
                'strokeWidth': 1,
                'strokeDasharray': '2,2'
            }
        })
    
    return annotations


def _build_inducement_annotations(snapshot: SMCSnapshot) -> List[Dict[str, Any]]:
    """Build Inducement annotations."""
    annotations = []
    
    for ind in snapshot.inducements:
        annotations.append({
            'id': ind.id,
            'type': 'inducement',
            'timestamp': ind.timestamp,
            'index': ind.index,
            'price': ind.price,
            'direction': ind.direction,
            'swept': ind.swept,
            'label': 'IDM' if not ind.swept else 'IDM ✓',
            'draw': {
                'shape': 'line',
                'stroke': '#f59e0b' if not ind.swept else '#6b7280',  # Amber or gray
                'strokeWidth': 1,
                'strokeDasharray': '3,3'
            }
        })
    
    return annotations


def _build_kill_zone_annotations(snapshot: SMCSnapshot) -> List[Dict[str, Any]]:
    """Build Kill Zone annotations."""
    annotations = []
    
    for kz in snapshot.kill_zones:
        annotations.append({
            'id': kz.id,
            'type': 'kill_zone',
            'name': kz.name,
            'display_name': kz.display_name,
            'start_hour': kz.start_hour_utc,
            'end_hour': kz.end_hour_utc,
            'active': kz.active,
            'label': kz.display_name,
            'draw': {
                'shape': 'vertical_band',
                'fill': kz.color,
                'stroke': None
            }
        })
    
    return annotations


def _build_ote_zone_annotations(snapshot: SMCSnapshot) -> List[Dict[str, Any]]:
    """Build OTE Zone annotations."""
    annotations = []
    
    for ote in snapshot.ote_zones:
        annotations.append({
            'id': ote.id,
            'type': 'ote_zone',
            'timestamp': ote.timestamp,
            'high': ote.high,
            'low': ote.low,
            'midpoint': ote.midpoint,
            'direction': ote.direction,
            'active': ote.active,
            'swing_high': ote.swing_high_price,
            'swing_low': ote.swing_low_price,
            'label': f"OTE {'↑' if ote.direction == 'bullish' else '↓'}",
            'draw': {
                'shape': 'rectangle',
                'fill': 'rgba(59, 130, 246, 0.15)' if ote.direction == 'bullish' else 'rgba(249, 115, 22, 0.15)',
                'stroke': '#3b82f6' if ote.direction == 'bullish' else '#f97316',
                'strokeWidth': 1.5 if ote.active else 1,
                'strokeDasharray': None if ote.active else '4,4'
            }
        })
    
    return annotations
