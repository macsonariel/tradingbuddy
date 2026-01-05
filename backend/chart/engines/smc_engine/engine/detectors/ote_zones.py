"""OTE Zone Detector - detect Optimal Trade Entry zones.

OTE (Optimal Trade Entry) is the 61.8% to 78.6% Fibonacci
retracement zone, considered the ideal entry in SMC trading.
"""
from typing import List, Optional
from backend.chart.engines.price_action_engine.engine.schemas import SwingPoint
from backend.chart.engines.smc_engine.engine.schemas import OTEZone


def detect_ote_zones(
    swings: List[SwingPoint],
    current_price: float,
    timeframe: str
) -> List[OTEZone]:
    """Detect OTE Zones from swing structure.
    
    Args:
        swings: List of SwingPoint objects
        current_price: Current market price
        timeframe: Timeframe string
        
    Returns:
        List of detected OTEZone objects
    """
    if len(swings) < 2:
        return []
    
    ote_zones: List[OTEZone] = []
    
    # Sort swings by index
    sorted_swings = sorted(swings, key=lambda s: s.index)
    
    # Find recent swing pairs for OTE calculation
    for i in range(len(sorted_swings) - 1):
        swing1 = sorted_swings[i]
        swing2 = sorted_swings[i + 1]
        
        # Need opposite types (high-low or low-high)
        if swing1.kind == swing2.kind:
            continue
        
        # Calculate OTE
        ote = _calculate_ote(swing1, swing2, current_price, timeframe)
        if ote:
            ote_zones.append(ote)
    
    return ote_zones


def get_active_ote(
    ote_zones: List[OTEZone],
    current_price: float
) -> Optional[OTEZone]:
    """Get OTE zone that price is currently in.
    
    Args:
        ote_zones: List of OTEZone objects
        current_price: Current market price
        
    Returns:
        Active OTEZone or None
    """
    for ote in ote_zones:
        if ote.low <= current_price <= ote.high:
            return ote
    return None


def _calculate_ote(
    swing1: SwingPoint,
    swing2: SwingPoint,
    current_price: float,
    timeframe: str
) -> Optional[OTEZone]:
    """Calculate OTE zone from swing pair.
    
    For bullish OTE (swing high followed by swing low):
    - OTE is in the discount zone (61.8%-78.6% from low)
    
    For bearish OTE (swing low followed by swing high):  
    - OTE is in the premium zone (61.8%-78.6% from high)
    """
    # Determine direction based on swing order
    if swing1.kind == 'high' and swing2.kind == 'low':
        # Bearish move completed, looking for bullish OTE
        direction = 'bullish'
        high = swing1.price
        low = swing2.price
        timestamp = swing2.timestamp
        high_idx = swing1.index
        low_idx = swing2.index
    elif swing1.kind == 'low' and swing2.kind == 'high':
        # Bullish move completed, looking for bearish OTE
        direction = 'bearish'
        high = swing2.price
        low = swing1.price
        timestamp = swing2.timestamp
        high_idx = swing2.index
        low_idx = swing1.index
    else:
        return None
    
    if high <= low:
        return None
    
    # Calculate Fibonacci levels
    range_size = high - low
    
    if direction == 'bullish':
        # OTE in discount (lower portion)
        # 61.8% retracement from high = low + (range * 0.382)
        # 78.6% retracement from high = low + (range * 0.214)
        ote_high = low + (range_size * 0.382)  # 61.8% level
        ote_low = low + (range_size * 0.214)   # 78.6% level
    else:
        # OTE in premium (upper portion)
        # 61.8% retracement from low = high - (range * 0.382)
        # 78.6% retracement from low = high - (range * 0.214)
        ote_high = high - (range_size * 0.214)  # 78.6% level
        ote_low = high - (range_size * 0.382)   # 61.8% level
    
    # Check if OTE is active (price approaching or in zone)
    active = _is_ote_active(current_price, ote_high, ote_low, direction)
    
    return OTEZone(
        id=f"ote_{direction}_{low_idx}_{high_idx}",
        swing_high_index=high_idx,
        swing_low_index=low_idx,
        swing_high_price=high,
        swing_low_price=low,
        high=ote_high,
        low=ote_low,
        direction=direction,
        active=active,
        timestamp=timestamp,
        timeframe=timeframe
    )


def _is_ote_active(
    current_price: float,
    ote_high: float,
    ote_low: float,
    direction: str
) -> bool:
    """Check if OTE zone is active (price is approaching or in zone)."""
    # In zone
    if ote_low <= current_price <= ote_high:
        return True
    
    # Approaching zone (within 20% of zone size)
    zone_size = ote_high - ote_low
    approach_distance = zone_size * 0.2
    
    if direction == 'bullish':
        # Price approaching from above
        return current_price <= ote_high + approach_distance
    else:
        # Price approaching from below
        return current_price >= ote_low - approach_distance
