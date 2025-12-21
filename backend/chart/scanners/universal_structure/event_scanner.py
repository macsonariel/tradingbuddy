"""backend.chart.scanners.universal_structure.event_scanner

Stateful event scanner that derives market-structure events from swing points.

This module is intentionally built "layer by layer".

Current implementation:
- BOS (Break of Structure)
- CHoCH (Change of Character)

Planned (future):
- SWP (Liquidity Sweep)
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import datetime
import logging
from typing import Any, Dict, List, Optional, Set, Tuple

logger = logging.getLogger(__name__)


def _to_unix_seconds(ts: Any, fallback: Optional[int] = None) -> int:
    if ts is None:
        return int(fallback or 0)
    if isinstance(ts, datetime):
        return int(ts.timestamp())
    if isinstance(ts, (int, float)):
        val = int(ts)
        # Heuristic: if ms epoch, convert to seconds
        return val // 1000 if val > 1_000_000_000_000 else val
    if isinstance(ts, str):
        try:
            dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
            return int(dt.timestamp())
        except Exception:
            try:
                val = int(ts)
                return val // 1000 if val > 1_000_000_000_000 else val
            except Exception:
                return int(fallback or 0)
    return int(fallback or 0)


def _swing_id(swing: Dict[str, Any]) -> Optional[str]:
    sid = swing.get("id")
    return str(sid) if sid else None


def _swing_type(swing: Dict[str, Any]) -> Optional[str]:
    st = swing.get("type")
    return st if st in ("high", "low") else None


def _swing_price(swing: Dict[str, Any]) -> Optional[float]:
    p = swing.get("price")
    try:
        return float(p) if p is not None else None
    except Exception:
        return None


def _swing_ts(swing: Dict[str, Any], fallback: int) -> int:
    return _to_unix_seconds(swing.get("timestamp"), fallback=fallback)


def _swing_structure(swing: Dict[str, Any]) -> Optional[str]:
    s = swing.get("structure")
    return str(s) if s is not None else None


def _build_close_lookup(chart_data: Dict[str, Any]) -> Dict[int, float]:
    """Build a timestamp(second)->close lookup from chart data."""
    lookup: Dict[int, float] = {}
    if not isinstance(chart_data, dict):
        return lookup

    xs = chart_data.get("x")
    closes = chart_data.get("close")
    if not isinstance(xs, list) or not isinstance(closes, list):
        return lookup

    n = min(len(xs), len(closes))
    for i in range(n):
        ts = _to_unix_seconds(xs[i])
        try:
            lookup[ts] = float(closes[i])
        except Exception:
            continue
    return lookup


def _get_trigger_close(
    swing: Dict[str, Any],
    *,
    close_lookup: Optional[Dict[int, float]] = None,
    fallback_ts: Optional[int] = None,
) -> Optional[float]:
    ts = _to_unix_seconds(swing.get("timestamp"), fallback=fallback_ts)
    if close_lookup is None:
        return None
    val = close_lookup.get(ts)
    try:
        return float(val) if val is not None else None
    except Exception:
        return None


@dataclass(frozen=True)
class StructureEvent:
    """A single structural event derived from swings."""

    event_type: str  # "BOS" (for now)
    tf: str
    direction: str  # "bullish" or "bearish"
    timestamp: int

    # Level that was broken and the swing that broke it
    broken_swing_id: str
    broken_price: float
    trigger_swing_id: str
    trigger_price: float

    # Human-readable label for chart rendering
    label: str

    event_id: str

    # Backward-compatible aliases for older pipeline/analyzer code
    @property
    def type(self) -> str:  # noqa: A003 - kept for backward compat
        return self.event_type

    @property
    def new_price(self) -> float:
        # Historically the pipeline used `new_price` for the price at trigger.
        return self.trigger_price

    @property
    def price(self) -> float:
        return self.trigger_price

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class EventScannerConfig:
    # Enabled detectors
    detect_bos: bool = True
    detect_choch: bool = True
    detect_mss: bool = False
    detect_swp: bool = False

    # BOS rules (simple, conservative)
    bos_require_structure_label: bool = True  # requires "HH" or "LL" on trigger swing

    # Confirmation
    require_close_confirmation: bool = True  # candle must close beyond broken level

    # Storage & output
    max_events_stored: int = 2000
    deduplicate_events: bool = True
    verbose: bool = False


def detect_bos_events(
    swings: List[Dict[str, Any]],
    timeframe: str,
    *,
    require_structure_label: bool = True,
) -> List[StructureEvent]:
    """Detect BOS events from a full ordered swing list.

    Definition used here (swing-only approximation):
    - Bullish BOS when a new swing HIGH makes a Higher High (structure == "HH")
      relative to the previous swing high.
    - Bearish BOS when a new swing LOW makes a Lower Low (structure == "LL")
      relative to the previous swing low.

    This is intentionally minimal to validate the pipeline end-to-end.
    """

    events: List[StructureEvent] = []
    prev_high: Optional[Tuple[str, float, int, Optional[str]]] = None  # (id, price, ts, structure)
    prev_low: Optional[Tuple[str, float, int, Optional[str]]] = None

    now_fallback = int(datetime.now().timestamp())

    for swing in swings:
        sid = _swing_id(swing)
        stype = _swing_type(swing)
        price = _swing_price(swing)
        if sid is None or stype is None or price is None:
            continue
        ts = _swing_ts(swing, fallback=now_fallback)
        struct = _swing_structure(swing)

        if stype == "high":
            if prev_high is not None:
                prev_id, prev_price, _prev_ts, _prev_struct = prev_high
                if price > prev_price:
                    if (not require_structure_label) or (struct == "HH"):
                        label = "BOS↑"
                        event_id = f"{timeframe}_BOS_bull_{ts}_{sid}"
                        events.append(
                            StructureEvent(
                                event_type="BOS",
                                tf=timeframe,
                                direction="bullish",
                                timestamp=ts,
                                broken_swing_id=prev_id,
                                broken_price=prev_price,
                                trigger_swing_id=sid,
                                trigger_price=price,
                                label=label,
                                event_id=event_id,
                            )
                        )
            prev_high = (sid, price, ts, struct)

        elif stype == "low":
            if prev_low is not None:
                prev_id, prev_price, _prev_ts, _prev_struct = prev_low
                if price < prev_price:
                    if (not require_structure_label) or (struct == "LL"):
                        label = "BOS↓"
                        event_id = f"{timeframe}_BOS_bear_{ts}_{sid}"
                        events.append(
                            StructureEvent(
                                event_type="BOS",
                                tf=timeframe,
                                direction="bearish",
                                timestamp=ts,
                                broken_swing_id=prev_id,
                                broken_price=prev_price,
                                trigger_swing_id=sid,
                                trigger_price=price,
                                label=label,
                                event_id=event_id,
                            )
                        )
            prev_low = (sid, price, ts, struct)

    return events


def detect_structure_events(
    swings: List[Dict[str, Any]],
    timeframe: str,
    *,
    detect_bos: bool = True,
    detect_choch: bool = True,
    require_structure_label: bool = True,
    close_lookup: Optional[Dict[int, float]] = None,
    require_close_confirmation: bool = False,
) -> List[StructureEvent]:
    """Detect BOS + CHoCH from an ordered swing list.

        "Protected swing" approach (matches common ICT/SMC CHoCH rules):
        - In a bullish structure, a swing LOW becomes "protected" once it leads to a Higher High (HH).
            Breaking that *protected low* later is a bearish CHoCH.
            Breaking other (unprotected) lows is bearish BOS.
        - In a bearish structure, a swing HIGH becomes "protected" once it leads to a Lower Low (LL).
            Breaking that *protected high* later is a bullish CHoCH.
            Additionally, if a Higher Low (HL) forms (early reversal signal) and a subsequent Higher High (HH)
            breaks the most recent Lower High (LH), that break is also treated as bullish CHoCH.
            Breaking other highs is bullish BOS.

    Break definitions (swing-only approximation):
    - Bullish break: swing HIGH > previous swing HIGH (optionally requires structure == "HH")
    - Bearish break: swing LOW < previous swing LOW (optionally requires structure == "LL")
    """

    events: List[StructureEvent] = []
    prev_high: Optional[Tuple[str, float, int, Optional[str]]] = None  # (id, price, ts, structure)
    prev_low: Optional[Tuple[str, float, int, Optional[str]]] = None

    # Track last seen swings and "protected" levels
    last_low: Optional[Tuple[str, float, int, Optional[str]]] = None
    last_high: Optional[Tuple[str, float, int, Optional[str]]] = None

    protected_low: Optional[Tuple[str, float]] = None  # (id, price) set when an HH forms
    protected_high: Optional[Tuple[str, float]] = None  # (id, price) set when an LL forms

    now_fallback = int(datetime.now().timestamp())

    for swing in swings:
        sid = _swing_id(swing)
        stype = _swing_type(swing)
        price = _swing_price(swing)
        if sid is None or stype is None or price is None:
            continue

        ts = _swing_ts(swing, fallback=now_fallback)
        struct = _swing_structure(swing)

        trigger_close = _get_trigger_close(swing, close_lookup=close_lookup, fallback_ts=ts)

        if stype == "high":
            # If this high is labeled HH, the most recent low becomes the protected low.
            if struct == "HH" and last_low is not None:
                low_id, low_price, _low_ts, _low_struct = last_low
                protected_low = (low_id, low_price)

            if prev_high is not None:
                prev_id, prev_price, _prev_ts, _prev_struct = prev_high
                if price > prev_price:
                    if (not require_structure_label) or (struct == "HH"):
                        direction = "bullish"

                        # Confirmation: close must be above the broken level
                        if require_close_confirmation:
                            if trigger_close is None:
                                # Can't confirm without close
                                continue
                            if trigger_close <= prev_price:
                                continue

                        # CHoCH overrides BOS when either:
                        # 1) we break the protected high (classic), OR
                        # 2) a HL has formed and we break the most recent LH (early reversal confirmation).
                        is_breaking_protected = (
                            protected_high is not None and prev_id == protected_high[0]
                        )

                        last_low_struct = last_low[3] if last_low is not None else None
                        is_breaking_recent_lh_after_hl = (
                            _prev_struct == "LH" and last_low_struct == "HL"
                        )

                        event_type: Optional[str]
                        if (is_breaking_protected or is_breaking_recent_lh_after_hl) and detect_choch:
                            event_type = "CHoCH"
                            label = "CHoCH↑"
                        elif (not is_breaking_protected) and detect_bos:
                            event_type = "BOS"
                            label = "BOS↑"
                        else:
                            event_type = None

                        if event_type is not None:
                            event_id = f"{timeframe}_{event_type}_bull_{ts}_{sid}"
                            events.append(
                                StructureEvent(
                                    event_type=event_type,
                                    tf=timeframe,
                                    direction=direction,
                                    timestamp=ts,
                                    broken_swing_id=prev_id,
                                    broken_price=prev_price,
                                    trigger_swing_id=sid,
                                    trigger_price=price,
                                    label=label,
                                    event_id=event_id,
                                )
                            )

            prev_high = (sid, price, ts, struct)
            last_high = (sid, price, ts, struct)

        elif stype == "low":
            # If this low is labeled LL, the most recent high becomes the protected high.
            if struct == "LL" and last_high is not None:
                high_id, high_price, _high_ts, _high_struct = last_high
                protected_high = (high_id, high_price)

            if prev_low is not None:
                prev_id, prev_price, _prev_ts, _prev_struct = prev_low
                if price < prev_price:
                    if (not require_structure_label) or (struct == "LL"):
                        direction = "bearish"

                        # Confirmation: close must be below the broken level
                        if require_close_confirmation:
                            if trigger_close is None:
                                continue
                            if trigger_close >= prev_price:
                                continue

                        # CHoCH overrides BOS ONLY when breaking the protected low.
                        is_breaking_protected = (
                            protected_low is not None and prev_id == protected_low[0]
                        )

                        event_type: Optional[str]
                        if is_breaking_protected and detect_choch:
                            event_type = "CHoCH"
                            label = "CHoCH↓"
                        elif (not is_breaking_protected) and detect_bos:
                            event_type = "BOS"
                            label = "BOS↓"
                        else:
                            event_type = None

                        if event_type is not None:
                            event_id = f"{timeframe}_{event_type}_bear_{ts}_{sid}"
                            events.append(
                                StructureEvent(
                                    event_type=event_type,
                                    tf=timeframe,
                                    direction=direction,
                                    timestamp=ts,
                                    broken_swing_id=prev_id,
                                    broken_price=prev_price,
                                    trigger_swing_id=sid,
                                    trigger_price=price,
                                    label=label,
                                    event_id=event_id,
                                )
                            )

            prev_low = (sid, price, ts, struct)
            last_low = (sid, price, ts, struct)

    return events


class EventScanner:
    """Stateful scanner: compare current swings to previous swings and emit new events."""

    def __init__(self, config: Optional[EventScannerConfig] = None):
        self.config = config or EventScannerConfig()
        self.previous_state: Dict[str, List[Dict[str, Any]]] = {}
        self.all_events: List[StructureEvent] = []
        self._emitted_ids: Set[str] = set()

    def process_scan(
        self,
        swings_by_tf: Dict[str, List[Dict[str, Any]]],
        timestamp: Optional[int] = None,
        chart_data_by_tf: Optional[Dict[str, Dict[str, Any]]] = None,
    ) -> List[StructureEvent]:
        """Process a scan and return only *newly emitted* events.

        We consider an event "new" when its trigger swing is newly observed
        compared to the previous scan for that timeframe.
        """

        scan_ts = int(timestamp) if isinstance(timestamp, (int, float)) else int(datetime.now().timestamp())
        emitted: List[StructureEvent] = []

        for tf, current_swings in (swings_by_tf or {}).items():
            if not current_swings:
                self.previous_state[tf] = []
                continue

            prev_swings = self.previous_state.get(tf, [])
            prev_ids = {s.get("id") for s in prev_swings if s.get("id")}
            new_trigger_ids = {
                s.get("id")
                for s in current_swings
                if s.get("id") and s.get("id") not in prev_ids
            }

            tf_events: List[StructureEvent] = []
            close_lookup = None
            if chart_data_by_tf and isinstance(chart_data_by_tf, dict):
                tf_chart = chart_data_by_tf.get(tf)
                if isinstance(tf_chart, dict):
                    close_lookup = _build_close_lookup(tf_chart)

            tf_events.extend(
                detect_structure_events(
                    current_swings,
                    tf,
                    detect_bos=self.config.detect_bos,
                    detect_choch=self.config.detect_choch,
                    require_structure_label=self.config.bos_require_structure_label,
                    close_lookup=close_lookup,
                    require_close_confirmation=self.config.require_close_confirmation,
                )
            )

            # Emit only events that were triggered by newly observed swings
            for ev in tf_events:
                if ev.trigger_swing_id not in new_trigger_ids:
                    continue
                if self.config.deduplicate_events and ev.event_id in self._emitted_ids:
                    continue

                self._emitted_ids.add(ev.event_id)
                emitted.append(ev)
                self.all_events.append(ev)

            # Update state for tf
            self.previous_state[tf] = current_swings

        # Cap memory
        if len(self.all_events) > self.config.max_events_stored:
            overflow = len(self.all_events) - self.config.max_events_stored
            self.all_events = self.all_events[overflow:]

            if self.config.deduplicate_events:
                self._emitted_ids = {e.event_id for e in self.all_events}

        if self.config.verbose:
            logger.info(
                "EventScanner scan emitted %s event(s) across %s TF(s)",
                len(emitted),
                len(swings_by_tf or {}),
            )

        return emitted

    def get_events(
        self,
        tf: Optional[str] = None,
        event_type: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> List[StructureEvent]:
        events = self.all_events
        if tf:
            events = [e for e in events if e.tf == tf]
        if event_type:
            events = [e for e in events if e.event_type == event_type]
        if limit:
            events = events[-int(limit) :]
        return events

    def get_latest_event(self, tf: Optional[str] = None) -> Optional[StructureEvent]:
        events = self.get_events(tf=tf, limit=1)
        return events[0] if events else None

    def clear_state(self, tf: Optional[str] = None) -> None:
        if tf:
            self.previous_state.pop(tf, None)
        else:
            self.previous_state.clear()

    def clear_events(self) -> None:
        self.all_events.clear()
        self._emitted_ids.clear()


def process_scanner_output(
    scanner_output: Dict[str, List[Dict[str, Any]]],
    resolver: Optional[EventScanner] = None,
    timestamp: Optional[int] = None,
    chart_data_by_tf: Optional[Dict[str, Dict[str, Any]]] = None,
) -> List[StructureEvent]:
    if resolver is None:
        resolver = EventScanner()
    return resolver.process_scan(scanner_output, timestamp, chart_data_by_tf=chart_data_by_tf)


__all__ = [
    "StructureEvent",
    "EventScannerConfig",
    "EventScanner",
    "detect_bos_events",
    "detect_structure_events",
    "process_scanner_output",
]
