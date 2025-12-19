"""
SMC Drawings - Exact TradingView Port
======================================

Precise Python port of "SMC Structures and FVG" by LudoGH68 (TradingView, Pine v5)
This implementation matches the exact logic flow and structure detection from the Pine script.

Key differences from original:
- Implements the get_structure_highest_bar and get_structure_lowest_bar logic
- Uses the exact same structure break conditions with 3-bar lookback
- Maintains the same state transitions (structureDirection: 0, 1, 2)
- Matches the Pine script's BOS/CHoCH determination logic
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Any, Dict, List, Literal, Tuple, Optional


StructureKind = Literal["BOS", "CHoCH"]
StructureDirection = Literal["bullish", "bearish"]


@dataclass
class StructureLine:
    """
    Represents a single BOS / CHoCH line between a structure anchor and
    the bar that broke it.
    """
    kind: StructureKind
    direction: StructureDirection
    start_index: int
    end_index: int
    level: float
    structure_direction_before: int  # 0, 1, or 2 (matches Pine)
    structure_direction_after: int   # 0, 1, or 2 (matches Pine)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class FVGZone:
    """
    Fair Value Gap zone - exact replica of Pine FVG logic
    """
    type: Literal["bullish", "bearish"]
    left_index: int
    right_index: int
    top: float
    bottom: float
    is_mitigated: bool = False
    fully_mitigated: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


# ======================================================================
# Helpers
# ======================================================================


def _normalize_chart_data(chart_data: Dict[str, Any]) -> Dict[str, List[Any]]:
    """
    Normalize chart_data into consistent lists and truncate to common length.
    """
    if not isinstance(chart_data, dict):
        return {
            "x": [],
            "open": [],
            "high": [],
            "low": [],
            "close": [],
            "volume": [],
        }

    def _as_list(key: str) -> List[Any]:
        v = chart_data.get(key, [])
        return v if isinstance(v, list) else []

    x = _as_list("x")
    o = _as_list("open")
    h = _as_list("high")
    l = _as_list("low")
    c = _as_list("close")
    v = _as_list("volume")

    n = min(len(x), len(o), len(h), len(l), len(c))
    if n == 0:
        return {
            "x": [],
            "open": [],
            "high": [],
            "low": [],
            "close": [],
            "volume": [],
        }

    if len(v) < n:
        v = v + [0.0] * (n - len(v))

    return {
        "x": x[:n],
        "open": o[:n],
        "high": h[:n],
        "low": l[:n],
        "close": c[:n],
        "volume": v[:n],
    }


# ======================================================================
# Pine Script Port: get_structure_highest_bar
# ======================================================================


def get_structure_highest_bar(high: List[float], bar_index: int, lookback: int) -> int:
    """
    Port of Pine's get_structure_highest_bar function.
    Returns the bar offset (negative) of the structure high within lookback period.
    
    Logic:
    1. Find the highest bar using ta.highestbars
    2. Look for a bar that forms a peak: high[i+1] > high[i+2] and high[i] <= high[i+1]
    3. The peak must be at or after the highest bar
    4. Returns negative offset from current bar
    """
    if bar_index < lookback:
        actual_lookback = bar_index + 1
    else:
        actual_lookback = lookback
    
    if actual_lookback < 1:
        return 0
    
    # Find highest bar in lookback period
    max_bar_offset = 0
    max_val = high[bar_index]
    
    for i in range(1, actual_lookback):
        if bar_index - i < 0:
            break
        if high[bar_index - i] >= max_val:
            max_val = high[bar_index - i]
            max_bar_offset = -i
    
    # Look for structure peak
    idx = 0
    for i in range(actual_lookback - 1):
        look_i = bar_index - i
        look_i_plus_1 = bar_index - (i + 1)
        look_i_plus_2 = bar_index - (i + 2)
        
        if look_i < 0 or look_i_plus_1 < 0 or look_i_plus_2 < 0:
            continue
        if look_i >= len(high) or look_i_plus_1 >= len(high) or look_i_plus_2 >= len(high):
            continue
            
        # Check for peak: high[i+1] > high[i+2] and high[i] <= high[i+1]
        if (high[look_i_plus_1] > high[look_i_plus_2] and 
            high[look_i] <= high[look_i_plus_1] and 
            -(i + 1) >= max_bar_offset):
            idx = -(i + 1)
    
    return idx if idx != 0 else max_bar_offset


# ======================================================================
# Pine Script Port: get_structure_lowest_bar
# ======================================================================


def get_structure_lowest_bar(low: List[float], bar_index: int, lookback: int) -> int:
    """
    Port of Pine's get_structure_lowest_bar function.
    Returns the bar offset (negative) of the structure low within lookback period.
    
    Logic:
    1. Find the lowest bar using ta.lowestbars
    2. Look for a bar that forms a trough: low[i+1] < low[i+2] and low[i] >= low[i+1]
    3. The trough must be at or after the lowest bar
    4. Returns negative offset from current bar
    """
    if bar_index < lookback:
        actual_lookback = bar_index + 1
    else:
        actual_lookback = lookback
    
    if actual_lookback < 1:
        return 0
    
    # Find lowest bar in lookback period
    min_bar_offset = 0
    min_val = low[bar_index]
    
    for i in range(1, actual_lookback):
        if bar_index - i < 0:
            break
        if low[bar_index - i] <= min_val:
            min_val = low[bar_index - i]
            min_bar_offset = -i
    
    # Look for structure trough
    idx = 0
    for i in range(actual_lookback - 1):
        look_i = bar_index - i
        look_i_plus_1 = bar_index - (i + 1)
        look_i_plus_2 = bar_index - (i + 2)
        
        if look_i < 0 or look_i_plus_1 < 0 or look_i_plus_2 < 0:
            continue
        if look_i >= len(low) or look_i_plus_1 >= len(low) or look_i_plus_2 >= len(low):
            continue
            
        # Check for trough: low[i+1] < low[i+2] and low[i] >= low[i+1]
        if (low[look_i_plus_1] < low[look_i_plus_2] and 
            low[look_i] >= low[look_i_plus_1] and 
            -(i + 1) >= min_bar_offset):
            idx = -(i + 1)
    
    return idx if idx != 0 else min_bar_offset


# ======================================================================
# Fair Value Gaps - Exact Pine Logic
# ======================================================================


def _detect_fvg_zones(
    high: List[float],
    low: List[float],
    fvg_history_nbr: int,
    reduce_mitigated: bool,
) -> List[FVGZone]:
    """
    Exact port of Pine FVG detection logic.
    
    Bullish FVG: high[3] < low[1] (gap between bar 3 bars ago and 1 bar ago)
    Bearish FVG: low[3] > high[1]
    """
    n = len(high)
    if n == 0 or len(low) != n:
        return []

    zones: List[FVGZone] = []

    for i in range(n):
        # Pine: isBullishFVG = high[3] < low[1]
        # In our indexing: bar_index = i, so [3] = i-3, [1] = i-1
        if i >= 3:
            # Bullish FVG
            if high[i - 3] < low[i - 1]:
                # Pine: box.new(left=bar_index - 2, top=low[1], right=bar_index[1], bottom=high[3])
                left_idx = i - 2
                right_idx = i - 1
                top = low[i - 1]
                bottom = high[i - 3]
                zones.append(
                    FVGZone(
                        type="bullish",
                        left_index=left_idx,
                        right_index=right_idx,
                        top=top,
                        bottom=bottom,
                    )
                )

            # Bearish FVG
            if low[i - 3] > high[i - 1]:
                # Pine: box.new(left=bar_index - 2, top=low[3], right=bar_index[1], bottom=high[1])
                left_idx = i - 2
                right_idx = i - 1
                top = low[i - 3]
                bottom = high[i - 1]
                zones.append(
                    FVGZone(
                        type="bearish",
                        left_index=left_idx,
                        right_index=right_idx,
                        top=top,
                        bottom=bottom,
                    )
                )

            # History cap
            if len(zones) > fvg_history_nbr + 1:
                zones.pop(0)

        if not zones:
            continue

        low_i = low[i]
        high_i = high[i]

        # Update existing zones (mitigation check)
        updated: List[FVGZone] = []
        for z in zones:
            if z.fully_mitigated:
                continue

            if z.type == "bullish":
                # Check if totally mitigated
                if low_i <= z.bottom:
                    z.is_mitigated = True
                    z.fully_mitigated = True
                    continue

                # Check if partially mitigated
                if low_i < z.top:
                    z.is_mitigated = True
                    if reduce_mitigated:
                        z.top = low_i

                z.right_index = i

            else:  # bearish
                # Check if totally mitigated
                if high_i >= z.top:
                    z.is_mitigated = True
                    z.fully_mitigated = True
                    continue

                # Check if partially mitigated
                if high_i > z.bottom:
                    z.is_mitigated = True
                    if reduce_mitigated:
                        z.bottom = high_i

                z.right_index = i

            updated.append(z)

        zones = updated

    return zones


# ======================================================================
# Structure Detection - Exact Pine Logic
# ======================================================================


def _detect_structures(
    high: List[float],
    low: List[float],
    close: List[float],
    lookback: int,
    struct_history_nbr: int,
    use_body_break: bool,
) -> List[StructureLine]:
    """
    Exact port of Pine structure detection logic.
    
    Pine uses structureDirection:
    - 0 = initial/undefined
    - 1 = bearish (last break was downward)
    - 2 = bullish (last break was upward)
    
    BOS = Break of Structure (continues direction: 1->1 or 2->2)
    CHoCH = Change of Character (reverses direction: 1->2 or 2->1)
    """
    n = len(high)
    if n == 0 or len(low) != n or len(close) != n:
        return []

    structures: List[StructureLine] = []

    # Initialize at bar 0 (Pine: if(bar_index == 0))
    structure_high = high[0]
    structure_low = low[0]
    structure_high_start_index = 0
    structure_low_start_index = 0
    structure_direction = 0  # 0 = undefined, 1 = bearish, 2 = bullish

    for bar_index in range(1, n):
        # Calculate structure extremes using Pine functions
        structure_max_bar = bar_index + get_structure_highest_bar(high, bar_index, lookback)
        structure_min_bar = bar_index + get_structure_lowest_bar(low, bar_index, lookback)
        
        # Break price (body vs wick)
        low_struct_break_price = close[bar_index] if use_body_break else low[bar_index]
        high_struct_break_price = close[bar_index] if use_body_break else high[bar_index]
        
        # Pine break conditions with 3-bar lookback
        is_structure_low_broken = False
        is_structure_high_broken = False
        
        # Low break check
        if bar_index >= 3:
            cond1 = low_struct_break_price < structure_low
            cond2 = low_struct_break_price >= structure_low
            cond3 = (bar_index - 1 > structure_low_start_index and
                    bar_index - 2 > structure_low_start_index and
                    bar_index - 3 > structure_low_start_index)
            
            # Check [1], [2], [3] were all >= structure_low
            prev_check = (low[bar_index - 1] if not use_body_break else close[bar_index - 1]) >= structure_low
            prev_check = prev_check and ((low[bar_index - 2] if not use_body_break else close[bar_index - 2]) >= structure_low)
            prev_check = prev_check and ((low[bar_index - 3] if not use_body_break else close[bar_index - 3]) >= structure_low)
            
            is_structure_low_broken = (cond1 and prev_check and cond3) or (structure_direction == 2 and cond1)
        elif structure_direction == 2 and low_struct_break_price < structure_low:
            is_structure_low_broken = True
        
        # High break check
        if bar_index >= 3:
            cond1 = high_struct_break_price > structure_high
            cond3 = (bar_index - 1 > structure_high_start_index and
                    bar_index - 2 > structure_high_start_index and
                    bar_index - 3 > structure_high_start_index)
            
            # Check [1], [2], [3] were all <= structure_high
            prev_check = (high[bar_index - 1] if not use_body_break else close[bar_index - 1]) <= structure_high
            prev_check = prev_check and ((high[bar_index - 2] if not use_body_break else close[bar_index - 2]) <= structure_high)
            prev_check = prev_check and ((high[bar_index - 3] if not use_body_break else close[bar_index - 3]) <= structure_high)
            
            is_structure_high_broken = (cond1 and prev_check and cond3) or (structure_direction == 1 and cond1)
        elif structure_direction == 1 and high_struct_break_price > structure_high:
            is_structure_high_broken = True

        # Process low break (bearish)
        if is_structure_low_broken:
            # Determine BOS vs CHoCH
            before = structure_direction
            if structure_direction == 1:
                kind = "BOS"  # Bearish BOS (continuing bearish)
            else:
                kind = "CHoCH"  # CHoCH (changing to bearish)
            
            structures.append(
                StructureLine(
                    kind=kind,
                    direction="bearish",
                    start_index=structure_low_start_index,
                    end_index=bar_index,
                    level=structure_low,
                    structure_direction_before=before,
                    structure_direction_after=1,
                )
            )
            
            if len(structures) > struct_history_nbr:
                structures.pop(0)
            
            # Update structure state
            structure_direction = 1
            structure_high_start_index = structure_max_bar
            structure_low_start_index = bar_index
            structure_high = high[structure_high_start_index]
            structure_low = low[bar_index]
            
            continue

        # Process high break (bullish)
        if is_structure_high_broken:
            # Determine BOS vs CHoCH
            before = structure_direction
            if structure_direction == 2:
                kind = "BOS"  # Bullish BOS (continuing bullish)
            else:
                kind = "CHoCH"  # CHoCH (changing to bullish)
            
            structures.append(
                StructureLine(
                    kind=kind,
                    direction="bullish",
                    start_index=structure_high_start_index,
                    end_index=bar_index,
                    level=structure_high,
                    structure_direction_before=before,
                    structure_direction_after=2,
                )
            )
            
            if len(structures) > struct_history_nbr:
                structures.pop(0)
            
            # Update structure state
            structure_direction = 2
            structure_high_start_index = bar_index
            structure_low_start_index = structure_min_bar
            structure_high = high[bar_index]
            structure_low = low[structure_low_start_index]
            
            continue

        # No break - update running extremes
        # Pine: else block with condition checks
        if high[bar_index] > structure_high and (structure_direction == 0 or structure_direction == 2):
            # Additional Pine condition check
            if not use_body_break or not (bar_index - 1 > structure_high_start_index and 
                                         bar_index - 2 > structure_high_start_index and 
                                         bar_index - 3 > structure_high_start_index):
                structure_high = high[bar_index]
                structure_high_start_index = bar_index
        elif low[bar_index] < structure_low and (structure_direction == 0 or structure_direction == 1):
            # Additional Pine condition check
            if not use_body_break or not (bar_index - 1 > structure_low_start_index and 
                                         bar_index - 2 > structure_low_start_index and 
                                         bar_index - 3 > structure_low_start_index):
                structure_low = low[bar_index]
                structure_low_start_index = bar_index

    return structures


# ======================================================================
# Public API
# ======================================================================


def detect_smc_structures(
    chart_data: Dict[str, Any],
    timeframe: str = "1h",
    sensitivity_factor: float = 1.0,
    fvg_history_nbr: int = 5,
    reduce_mitigated: bool = False,
    struct_history_nbr: int = 10,
    structure_lookback: int = 10,
    use_body_break: bool = True,
) -> Dict[str, Any]:
    """
    High-level SMC analysis entry point.
    Matches TradingView "SMC Structures and FVG" indicator behavior.
    
    Args:
        chart_data: Dict with keys: x, open, high, low, close, volume
        timeframe: Not used (kept for compatibility)
        sensitivity_factor: Not used (kept for compatibility)
        fvg_history_nbr: Number of FVG zones to keep (Pine: fvgHistoryNbr)
        reduce_mitigated: Whether to reduce mitigated FVG boxes (Pine: isMitigatedFvgToReduce)
        struct_history_nbr: Number of structure breaks to keep (Pine: structHistoryNbr)
        structure_lookback: Lookback period for structure detection (Pine: 10)
        use_body_break: Use candle body vs wick for breaks (Pine: isStructBodyCandleBreak)
    
    Returns:
        Dict with keys:
            - structures: List of StructureLine dicts (BOS/CHoCH)
            - fvg_zones: List of FVGZone dicts
    """
    _ = timeframe
    _ = sensitivity_factor

    normalized = _normalize_chart_data(chart_data)
    high = normalized["high"]
    low = normalized["low"]
    close = normalized["close"]

    if not high or len(low) != len(high) or len(close) != len(high):
        return {"structures": [], "fvg_zones": []}

    structures = _detect_structures(
        high=high,
        low=low,
        close=close,
        lookback=structure_lookback,
        struct_history_nbr=struct_history_nbr,
        use_body_break=use_body_break,
    )

    fvg_zones = _detect_fvg_zones(
        high=high,
        low=low,
        fvg_history_nbr=fvg_history_nbr,
        reduce_mitigated=reduce_mitigated,
    )

    return {
        "structures": [s.to_dict() for s in structures],
        "fvg_zones": [z.to_dict() for z in fvg_zones],
    }


__all__ = ["StructureLine", "FVGZone", "detect_smc_structures"]
