"""
FVG Scanner
===========

Standalone Fair Value Gap (FVG) detector, based on the FVG section of the
TradingView indicator "SMC Structures and FVG" by LudoGH68.

Original header (for reference only):
// This source code is subject to the terms of the Mozilla Public License 2.0
// at https://mozilla.org/MPL/2.0/
// © LudoGH68

This module has **no project‑internal dependencies**. It only uses Python's
standard library and works on plain OHLC lists.
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Any, Dict, List, Literal


FVGType = Literal["bullish", "bearish"]


@dataclass
class FVGZone:
    """
    Single Fair Value Gap zone.

    Indices are candle indices in the provided OHLC arrays.
    All prices are in the same units as the underlying chart.
    """

    type: FVGType
    left_index: int
    right_index: int
    top: float
    bottom: float
    is_mitigated: bool = False
    fully_mitigated: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def _validate_ohlc_arrays(high: List[float], low: List[float]) -> bool:
    if not isinstance(high, list) or not isinstance(low, list):
        return False
    if len(high) == 0 or len(high) != len(low):
        return False
    return True


def detect_fvg_zones_from_ohlc(
    high: List[float],
    low: List[float],
    fvg_history_nbr: int = 5,
    reduce_mitigated: bool = False,
) -> List[Dict[str, Any]]:
    """
    Detect Fair Value Gaps (FVGs) from high/low arrays using the same logic as
    in the TradingView code:

    - Bullish FVG when: high[3] < low[1]
    - Bearish FVG when: low[3] > high[1]
    - New gaps are created two bars before the current bar and extend forwards
      in time until they are fully mitigated.
    - Mitigation rules mirror the FVGDraw() procedure:
        * Full mitigation removes the gap entirely
        * Partial mitigation optionally shrinks the box if `reduce_mitigated`
          is True.
    """
    if not _validate_ohlc_arrays(high, low):
        return []

    n = len(high)
    zones: List[FVGZone] = []

    for i in range(n):
        # --------------------------------------------------------------
        # 1) Detect new gaps at this bar (equivalent to Pine logic):
        #    isBullishFVG = high[3] < low[1]
        #    isBearishFVG = low[3] > high[1]
        # --------------------------------------------------------------
        if i >= 3:
            # Bullish FVG
            if high[i - 3] < low[i - 1]:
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

            # History limit: mirror `if array.size(fvgBoxes) > fvgHistoryNbr + 1`
            if len(zones) > fvg_history_nbr + 1:
                zones.pop(0)

        if not zones:
            continue

        # --------------------------------------------------------------
        # 2) Apply mitigation & extension (FVGDraw equivalent)
        # --------------------------------------------------------------
        low_i = low[i]
        high_i = high[i]

        updated: List[FVGZone] = []

        for z in zones:
            if z.fully_mitigated:
                continue

            if z.type == "bullish":
                # Full mitigation: price trades through the entire gap
                if low_i <= z.bottom:
                    z.is_mitigated = True
                    z.fully_mitigated = True
                    continue

                # Partial mitigation: price tags inside the gap
                if low_i < z.top:
                    z.is_mitigated = True
                    if reduce_mitigated:
                        # Shrink from top towards the mitigating low
                        z.top = low_i

                z.right_index = i

            else:  # bearish
                # Full mitigation: price trades through the entire gap
                if high_i >= z.top:
                    z.is_mitigated = True
                    z.fully_mitigated = True
                    continue

                # Partial mitigation: price tags inside the gap
                if high_i > z.bottom:
                    z.is_mitigated = True
                    if reduce_mitigated:
                        # Shrink from bottom towards the mitigating high
                        z.bottom = high_i

                z.right_index = i

            updated.append(z)

        zones = updated

    return [z.to_dict() for z in zones]


def detect_fvg_zones(
    chart_data: Dict[str, Any],
    fvg_history_nbr: int = 5,
    reduce_mitigated: bool = False,
) -> List[Dict[str, Any]]:
    """
    Convenience wrapper that accepts a chart_data dict with at least
    "high" and "low" arrays, matching the structure used by other scanners.
    """
    if not isinstance(chart_data, dict):
        return []

    high = chart_data.get("high") or []
    low = chart_data.get("low") or []
    timestamps = chart_data.get("x", [])

    if not isinstance(high, list) or not isinstance(low, list):
        return []

    zones = detect_fvg_zones_from_ohlc(
        high=high,
        low=low,
        fvg_history_nbr=fvg_history_nbr,
        reduce_mitigated=reduce_mitigated,
    )

    # Add a representative timestamp to each zone (use left_index)
    for z in zones:
        left = z.get("left_index") or z.get("leftIndex") or z.get("left_index")
        try:
            li = int(left) if left is not None else None
        except Exception:
            li = None
        z["timestamp"] = timestamps[li] if (li is not None and li < len(timestamps)) else None

    return zones


__all__ = ["FVGZone", "detect_fvg_zones", "detect_fvg_zones_from_ohlc"]







