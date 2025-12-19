"""
Supply / Demand Concept (Order Blocks)
======================================

Standalone Python port of the *core logic* behind:

    "Volumized Order Blocks | Flux Charts" (TradingView, Pine v5) by fluxchart

Original header (for reference only):
// This Pine Script™ code is subject to the terms of the Mozilla Public License 2.0
// at https://mozilla.org/MPL/2.0/
// © fluxchart

This module is deliberately **self‑contained**:

- It does NOT import any other project modules.
- It works on plain OHLC arrays (plus optional timestamps).
- It exposes a single high‑level function:

    detect_supply_demand_zones(chart_data, ...)

that returns everything you need to draw supply / demand (order block) zones:

- `zones`: list of zones with price bounds, indices and breaker status.
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Any, Dict, List, Literal, Optional, Tuple


ZoneKind = Literal["demand", "supply"]
ZoneDirection = Literal["bullish", "bearish"]
ObEndMethod = Literal["wick", "close"]


@dataclass
class SupplyDemandZone:
    """
    Simplified but faithful representation of a Flux-style order block:

    - Demand zones (bullish OB) sit BELOW price after an upside break.
    - Supply zones (bearish OB) sit ABOVE price after a downside break.
    """

    kind: ZoneKind                      # "demand" or "supply"
    direction: ZoneDirection            # "bullish" or "bearish"
    start_index: int                    # index of the candle where the zone starts
    end_index: int                      # last index the zone extends to (updated as we iterate)
    top: float                          # price upper bound
    bottom: float                       # price lower bound
    ob_volume: float                    # approximate volume associated with the OB

    breaker: bool = False               # has price invalidated / broken through the zone?
    break_index: Optional[int] = None   # index where breaker happened

    is_active: bool = True              # active (not invalidated & not deleted)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class _SwingPoint:
    """Internal representation of a swing high/low used to seed OB zones."""

    index: int
    price: float
    volume: float
    crossed: bool = False


# ======================================================================
# Helpers
# ======================================================================


def _normalize_chart_data(chart_data: Dict[str, Any]) -> Dict[str, List[Any]]:
    """
    Normalize chart_data into consistent lists and truncate to common length.
    Expected keys: x, open, high, low, close, volume (volume optional).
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


def _compute_atr(
    high: List[float],
    low: List[float],
    close: List[float],
    period: int = 10,
) -> List[float]:
    """
    Simple ATR implementation (classic Wilder smoothing approximation).
    Used only as a *size filter* to avoid huge zones.
    """
    n = len(high)
    if n == 0 or len(low) != n or len(close) != n:
        return []

    trs: List[float] = [0.0] * n
    for i in range(1, n):
        hl = high[i] - low[i]
        hc = abs(high[i] - close[i - 1])
        lc = abs(low[i] - close[i - 1])
        trs[i] = max(hl, hc, lc)

    atr: List[float] = [0.0] * n
    if n == 0:
        return atr

    # Seed
    initial = min(period, n - 1)
    if initial <= 0:
        return atr
    atr_sum = sum(trs[1 : initial + 1])
    atr[initial] = atr_sum / initial

    # Wilder style smoothing
    for i in range(initial + 1, n):
        atr[i] = (atr[i - 1] * (period - 1) + trs[i]) / float(period)

    # Fill the first values
    for i in range(initial):
        atr[i] = atr[initial]

    return atr


def _update_swings_for_bar(
    i: int,
    high: List[float],
    low: List[float],
    volume: List[float],
    swing_length: int,
    state: Dict[str, Any],
) -> Tuple[Optional[_SwingPoint], Optional[_SwingPoint]]:
    """
    Approximate port of Flux's `findOBSwings` logic:

    - Looks for pivot highs/lows using a rolling `swing_length` window.
    - When a new pivot appears it creates a _SwingPoint at the **pivot bar**.
    """
    n = len(high)
    if i < swing_length or i >= n:
        return state.get("top"), state.get("bottom")

    # Pivot candidate index (len bars back, like high[len] / low[len] in Pine)
    pivot_idx = i - swing_length
    if pivot_idx < 0:
        return state.get("top"), state.get("bottom")

    # Highest/lowest AFTER the pivot, in the last `swing_length` bars
    window_start = max(pivot_idx + 1, 0)
    window_end = i
    if window_end <= window_start:
        return state.get("top"), state.get("bottom")

    upper = max(high[window_start : window_end + 1])
    lower = min(low[window_start : window_end + 1])

    swing_type = state.get("swing_type")  # 0 = top, 1 = bottom, None = undefined
    new_type = swing_type

    # If the pivot high sticks out above subsequent highs → potential swing top
    if high[pivot_idx] > upper:
        new_type = 0
    # If the pivot low sticks out below subsequent lows → potential swing bottom
    elif low[pivot_idx] < lower:
        new_type = 1

    top: Optional[_SwingPoint] = state.get("top")
    bottom: Optional[_SwingPoint] = state.get("bottom")

    # Detect transitions (only create new swing when type flips)
    if new_type == 0 and swing_type != 0:
        top = _SwingPoint(
            index=pivot_idx,
            price=high[pivot_idx],
            volume=volume[pivot_idx],
            crossed=False,
        )
    elif new_type == 1 and swing_type != 1:
        bottom = _SwingPoint(
            index=pivot_idx,
            price=low[pivot_idx],
            volume=volume[pivot_idx],
            crossed=False,
        )

    state["swing_type"] = new_type
    state["top"] = top
    state["bottom"] = bottom

    return top, bottom


# ======================================================================
# Core order block detection
# ======================================================================


def _detect_supply_demand_zones(
    high: List[float],
    low: List[float],
    close: List[float],
    volume: List[float],
    swing_length: int,
    max_atr_mult: float,
    max_zones: int,
    end_method: ObEndMethod,
) -> List[SupplyDemandZone]:
    """
    Internal engine – simplified port of Flux OB logic:

    - Tracks top/bottom swings (using `_update_swings_for_bar`).
    - When price **closes above** last swing top → create *demand zone* (bullish OB).
    - When price **closes below** last swing bottom → create *supply zone* (bearish OB).
    - Zones are constrained by ATR (height <= ATR * max_atr_mult).
    - Zones get invalidated (breaker) when price fully pierces them.
    """
    n = len(high)
    if n == 0 or len(low) != n or len(close) != n or len(volume) != n:
        return []

    atr = _compute_atr(high, low, close, period=10)
    zones: List[SupplyDemandZone] = []

    state: Dict[str, Any] = {"swing_type": None, "top": None, "bottom": None}

    def _invalidate_zone(z: SupplyDemandZone, i: int) -> None:
        z.breaker = True
        z.break_index = i
        z.is_active = False
        z.end_index = i

    for i in range(n):
        hi = high[i]
        lo = low[i]
        cl = close[i]
        vol = volume[i]

        # Track swings (similar to Flux findOBSwings)
        top, bottom = _update_swings_for_bar(
            i=i,
            high=high,
            low=low,
            volume=volume,
            swing_length=swing_length,
            state=state,
        )

        # ------------------------------------------------------------------
        # 1) Update existing zones (extension + breaker invalidation)
        # ------------------------------------------------------------------
        for z in zones:
            if not z.is_active:
                continue

            # Always extend to current bar while active
            z.end_index = i

            if end_method == "wick":
                # Price wick piercing through the far edge invalidates the zone
                if z.kind == "demand" and lo < z.bottom:
                    _invalidate_zone(z, i)
                elif z.kind == "supply" and hi > z.top:
                    _invalidate_zone(z, i)
            else:  # "close"
                body_low = min(cl, close[i - 1] if i > 0 else cl)
                body_high = max(cl, close[i - 1] if i > 0 else cl)
                if z.kind == "demand" and body_low < z.bottom:
                    _invalidate_zone(z, i)
                elif z.kind == "supply" and body_high > z.top:
                    _invalidate_zone(z, i)

        # Optional: prune very old / disabled zones (keep memory small)
        if len(zones) > max_zones * 3:
            zones = [z for z in zones if z.is_active or (i - z.end_index) < 2 * swing_length]

        # Need swings to seed zones
        if top is None and bottom is None:
            continue

        # ------------------------------------------------------------------
        # 2) Create NEW bullish demand zone when price closes above last top
        # ------------------------------------------------------------------
        if top is not None and not top.crossed and cl > top.price:
            top.crossed = True

            # Construct box between the last few down candles *before* the break,
            # walking back from previous bar to the swing top.
            if i < 1:
                continue

            # Start from candle just before the break
            j_start = i - 1
            box_bottom = high[j_start]
            box_top = low[j_start]
            start_idx = j_start

            for j in range(j_start, max(top.index + 1, 0), -1):
                if low[j] < box_bottom:
                    # New extreme low – extend box downward and reset top to that candle's high.
                    box_bottom = low[j]
                    box_top = high[j]
                    start_idx = j

            if box_top <= box_bottom:
                # Degenerate box – skip
                continue

            # Size filter using ATR
            atr_i = atr[i] if i < len(atr) else 0.0
            if atr_i <= 0.0:
                atr_i = (max(high[max(i - 20, 0) : i + 1]) - min(low[max(i - 20, 0) : i + 1])) / 20.0 or 1e-6

            zone_height = abs(box_top - box_bottom)
            if zone_height > atr_i * max_atr_mult:
                continue

            ob_vol = vol
            if i >= 2:
                ob_vol = vol + volume[i - 1] + volume[i - 2]

            z = SupplyDemandZone(
                kind="demand",
                direction="bullish",
                start_index=start_idx,
                end_index=i,
                top=box_top,
                bottom=box_bottom,
                ob_volume=float(ob_vol),
            )
            zones.insert(0, z)

            # Cap history
            if len(zones) > max_zones:
                zones.pop()

        # ------------------------------------------------------------------
        # 3) Create NEW bearish supply zone when price closes below last bottom
        # ------------------------------------------------------------------
        if bottom is not None and not bottom.crossed and cl < bottom.price:
            bottom.crossed = True

            if i < 1:
                continue

            j_start = i - 1
            box_bottom = low[j_start]
            box_top = high[j_start]
            start_idx = j_start

            for j in range(j_start, max(bottom.index + 1, 0), -1):
                if high[j] > box_top:
                    # New extreme high – extend box upward and reset bottom to that candle's low.
                    box_top = high[j]
                    box_bottom = low[j]
                    start_idx = j

            if box_top <= box_bottom:
                continue

            atr_i = atr[i] if i < len(atr) else 0.0
            if atr_i <= 0.0:
                atr_i = (max(high[max(i - 20, 0) : i + 1]) - min(low[max(i - 20, 0) : i + 1])) / 20.0 or 1e-6

            zone_height = abs(box_top - box_bottom)
            if zone_height > atr_i * max_atr_mult:
                continue

            ob_vol = vol
            if i >= 2:
                ob_vol = vol + volume[i - 1] + volume[i - 2]

            z = SupplyDemandZone(
                kind="supply",
                direction="bearish",
                start_index=start_idx,
                end_index=i,
                top=box_top,
                bottom=box_bottom,
                ob_volume=float(ob_vol),
            )
            zones.insert(0, z)

            if len(zones) > max_zones:
                zones.pop()

    return zones


# ======================================================================
# Public API
# ======================================================================


def detect_supply_demand_zones(
    chart_data: Dict[str, Any],
    timeframe: str = "1h",
    swing_length: int = 10,
    max_atr_mult: float = 3.5,
    max_zones: int = 30,
    end_method: str = "Wick",
) -> Dict[str, Any]:
    """
    High‑level Supply/Demand (Order Block) analysis entry point.

    Parameters loosely mirror the Flux script defaults:

    - swing_length: how far back to look for OB swings (default: 10).
    - max_atr_mult: maximum OB height in multiples of ATR(10).
    - max_zones: maximum number of zones to keep in history.
    - end_method: "Wick" or "Close" – how to invalidate zones.

    Returns:
        {
            "timeframe": timeframe_string,
            "zones": [ { ... }, ... ]
        }
    """
    _ = timeframe  # Currently unused but kept for API similarity / future extension.

    normalized = _normalize_chart_data(chart_data)
    high = normalized["high"]
    low = normalized["low"]
    close = normalized["close"]
    volume = normalized["volume"]

    if not high or len(low) != len(high) or len(close) != len(high):
        return {"timeframe": timeframe, "zones": []}

    method: ObEndMethod = "wick" if (end_method or "").lower().startswith("w") else "close"

    zones = _detect_supply_demand_zones(
        high=high,
        low=low,
        close=close,
        volume=volume,
        swing_length=int(max(3, swing_length)),
        max_atr_mult=float(max_atr_mult),
        max_zones=int(max(1, max_zones)),
        end_method=method,
    )

    return {
        "timeframe": timeframe,
        "zones": [z.to_dict() for z in zones],
    }


__all__ = ["SupplyDemandZone", "detect_supply_demand_zones"]





