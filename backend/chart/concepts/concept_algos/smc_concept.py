"""
SMC Drawings
============

Standalone Python port of the *drawing logic* behind:

    "SMC Structures and FVG" by LudoGH68 (TradingView, Pine v5)

Original header (for reference only):
// This source code is subject to the terms of the Mozilla Public License 2.0
// at https://mozilla.org/MPL/2.0/
// © LudoGH68

This module is deliberately **self‑contained**:

- It does NOT import any other project modules (no swing_scanner, no UMA, etc.)
- It works on plain OHLC arrays (plus optional timestamps).
- It exposes a single high‑level function:

    detect_smc_structures(chart_data, ...)

that returns everything you need to draw an SMC overlay:

- `structures`: BOS / CHoCH structure lines
- `fvg_zones`: Fair Value Gap boxes
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Any, Dict, List, Literal


StructureKind = Literal["BOS", "CHoCH"]
StructureDirection = Literal["bullish", "bearish"]


@dataclass
class StructureLine:
    """
    Represents a single BOS / CHoCH line between a structure anchor and
    the bar that broke it.
    """

    kind: StructureKind            # "BOS" or "CHoCH"
    direction: StructureDirection  # "bullish" (up‑break) or "bearish" (down‑break)
    start_index: int               # anchor bar index
    end_index: int                 # break confirmation bar index
    level: float                   # price level of the structure (high or low)
    structure_direction_before: int  # -1, 0, +1 (internal numeric state)
    structure_direction_after: int   # -1, 0, +1

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class FVGZone:
    """
    Single Fair Value Gap zone – same structure as in fvg_scanner, but
    kept local so this module stays fully standalone.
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
# Helper Functions
# ======================================================================


def _normalize_chart_data(chart_data: Dict[str, Any]) -> Dict[str, List[float]]:
    """
    Normalize chart_data to ensure all OHLC arrays are present and valid.

    Args:
        chart_data: Dict with keys like 'high', 'low', 'close', 'open', 'volume'

    Returns:
        Dict with normalized arrays
    """
    high = chart_data.get("high", [])
    low = chart_data.get("low", [])
    close = chart_data.get("close", [])
    open_prices = chart_data.get("open", [])

    # Convert to list if needed
    if not isinstance(high, list):
        high = list(high) if hasattr(high, '__iter__') else []
    if not isinstance(low, list):
        low = list(low) if hasattr(low, '__iter__') else []
    if not isinstance(close, list):
        close = list(close) if hasattr(close, '__iter__') else []
    if not isinstance(open_prices, list):
        open_prices = list(open_prices) if hasattr(open_prices, '__iter__') else []

    return {
        "high": high,
        "low": low,
        "close": close,
        "open": open_prices,
    }


def get_structure_highest_bar(high: List[float], bar_index: int, lookback: int) -> int:
    """
    Returns the bar offset (negative) of the structure high within lookback period.

    Logic:
    1. Find the highest bar using ta.highestbars
    2. Look for a bar that forms a peak: high[i+1] < high[i+2] and high[i] >= high[i+1]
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

        # Check for peak: high[i+1] < high[i+2] and high[i] >= high[i+1]
        if (high[look_i_plus_1] < high[look_i_plus_2] and
            high[look_i] >= high[look_i_plus_1] and
            -(i + 1) >= max_bar_offset):
            idx = -(i + 1)

    return idx if idx != 0 else max_bar_offset


def get_structure_lowest_bar(low: List[float], bar_index: int, lookback: int) -> int:
    """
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
# Structure Detection - Market Structure Logic (FIXED)
# ======================================================================


def _detect_swing_points(
    high: List[float],
    low: List[float],
    lookback: int,
) -> tuple[List[Dict], List[Dict]]:
    """
    Detect swing highs and lows.

    Returns:
        (swing_highs, swing_lows) - Each swing has: index, price, timestamp_index
    """
    n = len(high)
    swing_highs = []
    swing_lows = []

    # Detect swing highs (local peaks)
    for i in range(lookback, n - lookback):
        is_high = True
        for j in range(1, lookback + 1):
            if high[i] <= high[i - j] or high[i] <= high[i + j]:
                is_high = False
                break
        if is_high:
            swing_highs.append({
                'index': i,
                'price': high[i],
                'timestamp_index': i
            })

    # Detect swing lows (local troughs)
    for i in range(lookback, n - lookback):
        is_low = True
        for j in range(1, lookback + 1):
            if low[i] >= low[i - j] or low[i] >= low[i + j]:
                is_low = False
                break
        if is_low:
            swing_lows.append({
                'index': i,
                'price': low[i],
                'timestamp_index': i
            })

    return swing_highs, swing_lows


def _label_swing_structure(swing_highs: List[Dict], swing_lows: List[Dict]) -> None:
    """
    Label swings with HH, HL, LH, LL structure.
    Modifies swings in-place.
    """
    # Label highs
    for i in range(len(swing_highs)):
        if i == 0:
            swing_highs[i]['structure'] = None
        else:
            prev_high = swing_highs[i - 1]['price']
            curr_high = swing_highs[i]['price']
            swing_highs[i]['structure'] = 'HH' if curr_high > prev_high else 'LH'

    # Label lows
    for i in range(len(swing_lows)):
        if i == 0:
            swing_lows[i]['structure'] = None
        else:
            prev_low = swing_lows[i - 1]['price']
            curr_low = swing_lows[i]['price']
            swing_lows[i]['structure'] = 'HL' if curr_low > prev_low else 'LL'


def _detect_bos_choch(swing_highs: List[Dict], swing_lows: List[Dict]) -> List[StructureLine]:
    """
    Detect BOS and CHoCH based on market structure.

    BOS (Break of Structure) = Continuation
    - HH breaks previous HH in uptrend
    - LL breaks previous LL in downtrend

    CHoCH (Change of Character) = Reversal
    - LL that breaks the HL which preceded and enabled a HH
    - HH that breaks the LH which preceded and enabled a LL
    """
    structures: List[StructureLine] = []

    # Add index tracking
    for idx, swing in enumerate(swing_highs):
        swing['_idx'] = idx
    for idx, swing in enumerate(swing_lows):
        swing['_idx'] = idx

    # ========================================
    # STEP 1: DETECT BOS (Continuation)
    # ========================================

    # Bullish BOS: HH breaks previous HH
    for i in range(1, len(swing_highs)):
        if swing_highs[i].get('structure') == 'HH':
            structures.append(StructureLine(
                kind='BOS',
                direction='bullish',
                start_index=swing_highs[i-1]['timestamp_index'],
                end_index=swing_highs[i]['timestamp_index'],
                level=swing_highs[i-1]['price'],
                structure_direction_before=2,
                structure_direction_after=2,
            ))
            swing_highs[i]['_is_bos'] = True
            swing_highs[i]['_broken_idx'] = swing_highs[i-1]['_idx']

    # Bearish BOS: LL breaks previous LL
    for i in range(1, len(swing_lows)):
        if swing_lows[i].get('structure') == 'LL':
            structures.append(StructureLine(
                kind='BOS',
                direction='bearish',
                start_index=swing_lows[i-1]['timestamp_index'],
                end_index=swing_lows[i]['timestamp_index'],
                level=swing_lows[i-1]['price'],
                structure_direction_before=1,
                structure_direction_after=1,
            ))
            swing_lows[i]['_is_bos'] = True
            swing_lows[i]['_broken_idx'] = swing_lows[i-1]['_idx']

    # ========================================
    # STEP 2: DETECT CHOCH (Reversal)
    # CHoCH overrides BOS
    # ========================================

    # BEARISH CHoCH: LL that breaks HL which created a HH
    for i in range(len(swing_lows)):
        current_low = swing_lows[i]

        if current_low.get('structure') != 'LL':
            continue

        # Look backwards for HLs that this LL might be breaking
        for j in range(i-1, -1, -1):
            prev_low = swing_lows[j]

            if prev_low.get('structure') != 'HL':
                continue

            # Does this LL break below this HL?
            if current_low['price'] >= prev_low['price']:
                continue

            # KEY CHECK: Was this HL followed by at least one HH?
            highs_between = [
                h for h in swing_highs
                if h['timestamp_index'] > prev_low['timestamp_index']
                and h['timestamp_index'] < current_low['timestamp_index']
            ]

            has_hh_after = any(h.get('structure') == 'HH' for h in highs_between)

            if has_hh_after:
                # Remove the BOS structure if it exists
                if current_low.get('_is_bos'):
                    structures = [s for s in structures if not (
                        s.direction == 'bearish' and
                        s.end_index == current_low['timestamp_index']
                    )]

                # Add CHoCH structure
                structures.append(StructureLine(
                    kind='CHoCH',
                    direction='bearish',
                    start_index=prev_low['timestamp_index'],
                    end_index=current_low['timestamp_index'],
                    level=prev_low['price'],
                    structure_direction_before=2,
                    structure_direction_after=1,
                ))
                current_low['_is_choch'] = True
                current_low['_is_bos'] = False
                break

    # BULLISH CHoCH: HH that breaks LH which created a LL
    for i in range(len(swing_highs)):
        current_high = swing_highs[i]

        if current_high.get('structure') != 'HH':
            continue

        # Look backwards for LHs that this HH might be breaking
        for j in range(i-1, -1, -1):
            prev_high = swing_highs[j]

            if prev_high.get('structure') != 'LH':
                continue

            # Does this HH break above this LH?
            if current_high['price'] <= prev_high['price']:
                continue

            # KEY CHECK: Was this LH followed by at least one LL?
            lows_between = [
                l for l in swing_lows
                if l['timestamp_index'] > prev_high['timestamp_index']
                and l['timestamp_index'] < current_high['timestamp_index']
            ]

            has_ll_after = any(l.get('structure') == 'LL' for l in lows_between)

            if has_ll_after:
                # Remove the BOS structure if it exists
                if current_high.get('_is_bos'):
                    structures = [s for s in structures if not (
                        s.direction == 'bullish' and
                        s.end_index == current_high['timestamp_index']
                    )]

                # Add CHoCH structure
                structures.append(StructureLine(
                    kind='CHoCH',
                    direction='bullish',
                    start_index=prev_high['timestamp_index'],
                    end_index=current_high['timestamp_index'],
                    level=prev_high['price'],
                    structure_direction_before=1,
                    structure_direction_after=2,
                ))
                current_high['_is_choch'] = True
                current_high['_is_bos'] = False
                break

    # Sort structures by end_index (chronological order)
    structures.sort(key=lambda s: s.end_index)

    return structures


def _detect_structures(
    high: List[float],
    low: List[float],
    close: List[float],
    lookback: int,
    struct_history_nbr: int,
    use_body_break: bool,
) -> List[StructureLine]:
    """
    Pine Script state-based structure detection (original logic).

    Uses state tracking (0, 1, 2) to identify BOS and CHoCH:
    - 0 = undefined/initial
    - 1 = bearish (last break was downward)
    - 2 = bullish (last break was upward)
    """
    # Use the original Pine Script logic
    return _detect_structures_pine_legacy(
        high, low, close, lookback, struct_history_nbr, use_body_break
    )


# Legacy function kept for backward compatibility with old Pine logic approach
def _detect_structures_pine_legacy(
    high: List[float],
    low: List[float],
    close: List[float],
    lookback: int,
    struct_history_nbr: int,
    use_body_break: bool,
) -> List[StructureLine]:
    """
    DEPRECATED: Pine Script state-based logic (kept for reference).

    This approach tracks price level breaks but fails to identify proper
    market structure reversals. Use _detect_structures() instead.
    """
    n = len(high)
    if n == 0 or len(low) != n or len(close) != n:
        return []

    structures: List[StructureLine] = []

    # Initialize at bar 0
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


