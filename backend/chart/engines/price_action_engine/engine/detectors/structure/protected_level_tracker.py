"""Protected Level Tracker - track protected highs/lows

DETECTOR CONTRACT:
- FACT DETECTION ONLY
- NO interpretation
- NO phase decisions

A protected level remains valid ONLY until price breaks it.
Once broken, it is no longer a protected level.
"""
from typing import List, Optional

from backend.chart.engines.price_action_engine.engine.schemas import (
    SwingPoint, StructureBreak, ProtectedLevel, Candle
)
from backend.chart.engines.price_action_engine.engine.utils import generate_id


class ProtectedLevelTracker:
    """Track protected highs and lows.
    
    CONTRACT: DETECT ONLY
    - Input: SwingPoints + StructureBreaks + Candles
    - Output: ProtectedLevel list
    - NO interpretation of what levels mean
    
    A protected high is invalidated when price closes ABOVE it.
    A protected low is invalidated when price closes BELOW it.
    """
    
    def __init__(self, price_tolerance_pct: float = 0.001):
        """
        Args:
            price_tolerance_pct: Tolerance for price comparison (default 0.1%)
        """
        self.price_tolerance_pct = price_tolerance_pct
    
    def track(
        self,
        swings: List[SwingPoint],
        structure_breaks: List[StructureBreak],
        candles: List[Candle],
        timeframe: str
    ) -> List[ProtectedLevel]:
        """Track protected levels.
        
        A level is broken when:
        - For protected lows: a candle closes below the level
        - For protected highs: a candle closes above the level
        """
        levels: List[ProtectedLevel] = []
        
        # Build a map of break prices with tolerance
        break_info = self._build_break_map(structure_breaks)
        
        for swing in swings:
            if not swing.valid:
                continue
            
            # Check if broken by any structure break (with tolerance)
            is_struct_broken, break_ts = self._check_structure_break(
                swing, break_info
            )
            
            # Check if broken by price action (candle close)
            is_price_broken, price_break_ts, break_candle_idx = self._check_price_break(
                swing, candles
            )
            
            # Level is broken if either condition is true
            is_broken = is_struct_broken or is_price_broken
            final_break_ts = break_ts if is_struct_broken else price_break_ts
            
            levels.append(ProtectedLevel(
                id=generate_id("pl"),
                price=swing.price,
                kind=swing.kind,
                swing_id=swing.id,
                index=swing.index,
                timestamp=swing.timestamp,
                timeframe=timeframe,
                broken=is_broken,
                break_timestamp=final_break_ts
            ))
        
        return levels
    
    def _build_break_map(
        self,
        structure_breaks: List[StructureBreak]
    ) -> List[dict]:
        """Build a list of break info with prices and timestamps."""
        return [
            {
                'level': sb.level,
                'break_price': sb.break_price,
                'timestamp': sb.break_timestamp,
                'direction': sb.direction
            }
            for sb in structure_breaks
        ]
    
    def _check_structure_break(
        self,
        swing: SwingPoint,
        break_info: List[dict]
    ) -> tuple:
        """Check if swing is broken by a structure break.
        
        Returns:
            (is_broken, break_timestamp)
        """
        tolerance = swing.price * self.price_tolerance_pct
        
        for info in break_info:
            # Check if the structure break level matches this swing
            if abs(info['level'] - swing.price) <= tolerance:
                return (True, info['timestamp'])
        
        return (False, None)
    
    def _check_price_break(
        self,
        swing: SwingPoint,
        candles: List[Candle]
    ) -> tuple:
        """Check if swing is broken by price closing beyond it.
        
        For protected lows: broken when candle closes BELOW
        For protected highs: broken when candle closes ABOVE
        
        Returns:
            (is_broken, break_timestamp, break_candle_index)
        """
        # Only check candles AFTER the swing formed
        for i, candle in enumerate(candles):
            if candle.timestamp <= swing.timestamp:
                continue
            
            if swing.kind == "low":
                # Protected low is broken when price closes below it
                if candle.close < swing.price:
                    return (True, candle.timestamp, i)
            elif swing.kind == "high":
                # Protected high is broken when price closes above it
                if candle.close > swing.price:
                    return (True, candle.timestamp, i)
        
        return (False, None, None)


def track_protected_levels(
    swings: List[SwingPoint],
    structure_breaks: List[StructureBreak],
    candles: List[Candle],
    timeframe: str,
    price_tolerance_pct: float = 0.001
) -> List[ProtectedLevel]:
    """Functional API for protected level tracking.
    
    Args:
        swings: Detected swing points
        structure_breaks: Detected structure breaks
        candles: Candle data for price break checking
        timeframe: Chart timeframe
        price_tolerance_pct: Tolerance for price comparison
    
    Returns:
        List of protected levels with broken status
    """
    tracker = ProtectedLevelTracker(price_tolerance_pct)
    return tracker.track(swings, structure_breaks, candles, timeframe)
