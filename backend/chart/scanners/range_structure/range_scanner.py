"""
Consolidation Zones Indicator
Detects consolidation/ranging zones in price action and identifies breakouts
Based on Pine Script "Consolidation Zones - Live" by LonesomeTheBlue
"""

from typing import List, Dict, Any, Optional
from dataclasses import dataclass
import numpy as np


@dataclass
class ConsolidationConfig:
    """Configuration for Consolidation Zones indicator"""
    loopback_period: int = 10  # Period to look back for highest/lowest bars
    min_consolidation_length: int = 5  # Minimum bars for a consolidation zone
    max_bars_back: int = 1100  # Maximum bars to look back


class ConsolidationZone:
    """Represents a consolidation zone"""
    def __init__(self, start_index: int, end_index: int, high: float, low: float, 
                 direction: int, breakout_up: bool = False, breakout_down: bool = False):
        self.start_index = start_index
        self.end_index = end_index
        self.high = high
        self.low = low
        self.direction = direction  # 1 for uptrend, -1 for downtrend
        self.breakout_up = breakout_up
        self.breakout_down = breakout_down
    
    def to_dict(self):
        return {
            "startIndex": self.start_index,
            "endIndex": self.end_index,
            "high": self.high,
            "low": self.low,
            "direction": self.direction,
            "breakoutUp": self.breakout_up,
            "breakoutDown": self.breakout_down
        }


def find_highest_bars(highs: List[float], period: int, index: int) -> bool:
    """
    Check if current bar is the highest in the lookback period
    
    Args:
        highs: List of high prices
        period: Lookback period
        index: Current bar index
    
    Returns:
        True if current bar is the highest, False otherwise
    """
    if index < period - 1:
        return False
    
    current_high = highs[index]
    for i in range(max(0, index - period + 1), index):
        if highs[i] >= current_high:
            return False
    return True

def find_lowest_bars(lows: List[float], period: int, index: int) -> bool:
    """
    Check if current bar is the lowest in the lookback period
    
    Args:
        lows: List of low prices
        period: Lookback period
        index: Current bar index
    
    Returns:
        True if current bar is the lowest, False otherwise
    """
    if index < period - 1:
        return False
    
    current_low = lows[index]
    for i in range(max(0, index - period + 1), index):
        if lows[i] <= current_low:
            return False
    return True
    


def calculate_consolidation_zones(
    chart_data: Dict[str, Any],
    config: Optional[ConsolidationConfig] = None
) -> Dict[str, Any]:
    """
    Calculate consolidation zones from chart data
    
    Args:
        chart_data: Dictionary with 'open', 'high', 'low', 'close' arrays
        config: ConsolidationConfig object (optional, uses defaults if not provided)
    
    Returns:
        Dictionary with 'zones' array and 'config' metadata
    """
    if config is None:
        config = ConsolidationConfig()
    
    highs = chart_data.get("high", [])
    lows = chart_data.get("low", [])
    closes = chart_data.get("close", [])
    
    if not highs or not lows or len(highs) == 0:
        return {
            "zones": [],
            "config": {
                "loopback_period": config.loopback_period,
                "min_consolidation_length": config.min_consolidation_length,
                "max_bars_back": config.max_bars_back
            }
        }
    
    n = len(highs)
    if n < config.loopback_period:
        return {
            "zones": [],
            "config": {
                "loopback_period": config.loopback_period,
                "min_consolidation_length": config.min_consolidation_length,
                "max_bars_back": config.max_bars_back
            }
        }
    
    # Initialize variables (using lists to track state across bars)
    dir_ = 0  # Direction: 1 for up, -1 for down, 0 for neutral (persists like var)
    zz = [None] * n  # Zigzag points (highs/lows)
    pp = [None] * n  # Pivot points (most recent significant high/low)
    
    # Track consolidation state (persists like var)
    conscnt = 0  # Consolidation counter (var)
    condhigh_val = None  # Consolidation zone high (var)
    condlow_val = None  # Consolidation zone low (var)
    
    # Results arrays
    condhigh = [None] * n  # Consolidation zone high for each bar
    condlow = [None] * n  # Consolidation zone low for each bar
    breakout_up = [False] * n
    breakout_down = [False] * n
    
    # Process each bar
    for i in range(config.loopback_period - 1, n):
        # Find highest and lowest bars
        hb_ = find_highest_bars(highs, config.loopback_period, i)
        lb_ = find_lowest_bars(lows, config.loopback_period, i)
        
        # Determine direction (persists like var)
        if hb_ and not lb_:
            dir_ = 1
        elif lb_ and not hb_:
            dir_ = -1
        # else: keep previous direction (dir_ persists)
        
        # Set zigzag point
        if hb_ and lb_:
            if dir_ == 1:
                zz[i] = highs[i]
            else:
                zz[i] = lows[i]
        elif hb_:
            zz[i] = highs[i]
        elif lb_:
            zz[i] = lows[i]
        
        # Find pivot point (most recent significant high/low in same direction)
        # Look back up to max_bars_back to find previous pivot
        if zz[i] is not None:
            pp[i] = zz[i]
            # Look back to find the most recent pivot in the same direction
            for x in range(1, min(i + 1, config.max_bars_back)):
                lookback_idx = i - x
                if lookback_idx < config.loopback_period - 1:
                    break
                
                # Check if direction changed at lookback point
                prev_hb = find_highest_bars(highs, config.loopback_period, lookback_idx)
                prev_lb = find_lowest_bars(lows, config.loopback_period, lookback_idx)
                
                prev_dir = dir_
                if prev_hb and not prev_lb:
                    prev_dir = 1
                elif prev_lb and not prev_hb:
                    prev_dir = -1
                
                # If direction changed, stop looking
                if prev_dir != dir_:
                    break
                
                # If we found a zigzag point at this lookback
                if zz[lookback_idx] is not None:
                    if pp[i] is None:
                        pp[i] = zz[lookback_idx]
                    else:
                        if dir_ == 1 and zz[lookback_idx] > pp[i]:
                            pp[i] = zz[lookback_idx]
                        elif dir_ == -1 and zz[lookback_idx] < pp[i]:
                            pp[i] = zz[lookback_idx]
        else:
            # Carry forward previous pivot
            if i > 0:
                pp[i] = pp[i - 1]
        
        # Calculate highest/lowest in consolidation window
        H_ = None
        L_ = None
        if i >= config.min_consolidation_length - 1:
            H_ = max(highs[i - config.min_consolidation_length + 1:i + 1])
            L_ = min(lows[i - config.min_consolidation_length + 1:i + 1])
        
        # Consolidation logic (using persistent variables)
        pp_changed = i > 0 and pp[i] != pp[i - 1] and pp[i] is not None and pp[i - 1] is not None
        
        if pp_changed:
            # Check for breakout
            if conscnt > config.min_consolidation_length:
                if condhigh_val is not None and pp[i] > condhigh_val:
                    breakout_up[i] = True
                if condlow_val is not None and pp[i] < condlow_val:
                    breakout_down[i] = True
            
            # Check if new pivot is within previous consolidation
            if (conscnt > 0 and 
                condhigh_val is not None and condlow_val is not None and
                pp[i] <= condhigh_val and pp[i] >= condlow_val):
                conscnt = conscnt + 1
            else:
                conscnt = 0
                condhigh_val = None
                condlow_val = None
        else:
            conscnt = conscnt + 1
        
        # Update consolidation zone if we have enough bars
        if conscnt >= config.min_consolidation_length:
            if conscnt == config.min_consolidation_length:
                # Initialize consolidation zone
                if H_ is not None and L_ is not None:
                    condhigh_val = H_
                    condlow_val = L_
            else:
                # Extend consolidation zone
                if condhigh_val is not None and condlow_val is not None:
                    condhigh_val = max(condhigh_val, highs[i])
                    condlow_val = min(condlow_val, lows[i])
        
        # Store current values in arrays
        condhigh[i] = condhigh_val
        condlow[i] = condlow_val
    
    timestamps = chart_data.get("x", [])

    # Collect consolidation zones
    zones = []
    current_zone = None
    
    for i in range(n):
        if condhigh[i] is not None and condlow[i] is not None:
            if current_zone is None:
                # Start new zone
                current_zone = {
                    "startIndex": i,
                    "endIndex": i,
                    "high": condhigh[i],
                    "low": condlow[i],
                    "direction": dir_,
                    "breakoutUp": breakout_up[i],
                    "breakoutDown": breakout_down[i],
                    "timestamp": timestamps[i] if i < len(timestamps) else None
                }
            else:
                # Extend current zone
                current_zone["endIndex"] = i
                current_zone["high"] = max(current_zone["high"], condhigh[i])
                current_zone["low"] = min(current_zone["low"], condlow[i])
                if breakout_up[i]:
                    current_zone["breakoutUp"] = True
                if breakout_down[i]:
                    current_zone["breakoutDown"] = True
        else:
            # End current zone
            if current_zone is not None:
                # Ensure zone has a timestamp (use startIndex if available)
                if "timestamp" not in current_zone or current_zone["timestamp"] is None:
                    si = current_zone.get("startIndex", 0)
                    current_zone["timestamp"] = timestamps[si] if si < len(timestamps) else None

                zones.append(current_zone)
                current_zone = None
    
    # Add final zone if exists
    if current_zone is not None:
        if "timestamp" not in current_zone or current_zone["timestamp"] is None:
            si = current_zone.get("startIndex", 0)
            current_zone["timestamp"] = timestamps[si] if si < len(timestamps) else None
        zones.append(current_zone)
    
    return {
        "zones": zones,
        "config": {
            "loopback_period": config.loopback_period,
            "min_consolidation_length": config.min_consolidation_length,
            "max_bars_back": config.max_bars_back
        }
    }

