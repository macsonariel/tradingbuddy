"""Leg Analyzer - Detect and classify price legs.

Identifies legs between swing points and classifies them by type:
- Impulse: Strong directional move
- Corrective: Counter-trend pullback
- Consolidation: Sideways movement
- Compression: Tightening range
- Post-sweep: Reaction after liquidity sweep
"""
from typing import List, Optional, TYPE_CHECKING
from dataclasses import dataclass
import uuid

from backend.chart.engines.core.schemas.leg import Leg, LegType

if TYPE_CHECKING:
    from backend.chart.engines.core.schemas import SwingPoint, StructureBreak


class LegAnalyzer:
    """Analyzes and classifies price legs."""
    
    def __init__(self, timeframe: str = ""):
        self.timeframe = timeframe
        self._legs: List[Leg] = []
    
    def analyze(
        self,
        swings: List['SwingPoint'],
        breaks: List['StructureBreak'],
        sweeps: Optional[List] = None,
        candles: Optional[List] = None
    ) -> List[Leg]:
        """Analyze swings and create classified legs.
        
        Args:
            swings: Detected swing points
            breaks: Structure breaks for internal analysis
            sweeps: Liquidity sweeps for post-sweep detection
            candles: Raw candle data for aggression calculation
        
        Returns:
            List of classified Leg objects
        """
        if len(swings) < 2:
            return []
        
        self._legs = []
        sorted_swings = sorted(swings, key=lambda s: s.index)
        
        for i in range(len(sorted_swings) - 1):
            start = sorted_swings[i]
            end = sorted_swings[i + 1]
            
            leg = self._create_leg(start, end, candles)
            
            # Classify leg type
            if i > 0:
                prev_leg = self._legs[-1] if self._legs else None
                leg.leg_type = self._classify_leg(leg, prev_leg, sweeps)
                leg.retracement_depth = self._calc_retracement(leg, prev_leg)
            
            # Count internal structure
            leg.internal_swings = self._count_internal_swings(swings, start.index, end.index)
            leg.internal_breaks = self._count_internal_breaks(breaks, start.index, end.index)
            
            # Calculate aggression
            if candles:
                leg.candle_aggression = self._calc_aggression(candles, start.index, end.index)
            
            self._legs.append(leg)
        
        # Calculate impulse/correction ratios
        self._calc_impulse_ratios()
        
        return self._legs
    
    def _create_leg(
        self, 
        start: 'SwingPoint', 
        end: 'SwingPoint',
        candles: Optional[List] = None
    ) -> Leg:
        """Create a basic leg from two swing points."""
        direction = "bullish" if end.price > start.price else "bearish"
        
        # Get timestamps
        start_ts = getattr(start, 'timestamp', 0)
        end_ts = getattr(end, 'timestamp', 0)
        
        return Leg(
            id=f"leg_{uuid.uuid4().hex[:8]}",
            start_swing_id=start.id,
            end_swing_id=end.id,
            start_price=start.price,
            end_price=end.price,
            start_index=start.index,
            end_index=end.index,
            start_timestamp=start_ts,
            end_timestamp=end_ts,
            direction=direction,
            timeframe=self.timeframe
        )
    
    def _classify_leg(
        self, 
        leg: Leg, 
        prev_leg: Optional[Leg],
        sweeps: Optional[List] = None
    ) -> str:
        """Classify the leg type based on characteristics."""
        
        # Check for post-sweep reaction
        if sweeps:
            for sweep in sweeps:
                sweep_idx = getattr(sweep, 'index', 0)
                if leg.start_index - 3 <= sweep_idx <= leg.start_index:
                    return LegType.POST_SWEEP.value
        
        if not prev_leg:
            return LegType.IMPULSE.value
        
        # Compare to previous leg
        size_ratio = leg.size / prev_leg.size if prev_leg.size > 0 else 1.0
        
        # Consolidation: Very small movement
        if size_ratio < 0.3:
            return "consolidation"
        
        # Compression: Range tightening
        if prev_leg.candle_count > 0 and leg.candle_count > prev_leg.candle_count * 1.5:
            if size_ratio < 0.5:
                return "compression"
        
        # Corrective: Counter-direction or weak same-direction
        if leg.direction != prev_leg.direction:
            return LegType.CORRECTIVE.value
        
        # Impulse: Strong continuation
        if size_ratio >= 0.8 and leg.momentum >= prev_leg.momentum * 0.7:
            return LegType.IMPULSE.value
        
        # Default to corrective for weaker continuation
        return LegType.CORRECTIVE.value
    
    def _calc_retracement(self, leg: Leg, prev_leg: Optional[Leg]) -> float:
        """Calculate retracement depth relative to previous leg."""
        if not prev_leg or prev_leg.size == 0:
            return 0.0
        
        # Retracement only makes sense for opposing directions
        if leg.direction == prev_leg.direction:
            return 0.0
        
        retracement = leg.size / prev_leg.size
        return min(1.0, retracement)  # Cap at 100%
    
    def _count_internal_swings(
        self, 
        swings: List['SwingPoint'], 
        start_idx: int, 
        end_idx: int
    ) -> int:
        """Count swing points within the leg."""
        count = 0
        for swing in swings:
            if start_idx < swing.index < end_idx:
                count += 1
        return count
    
    def _count_internal_breaks(
        self, 
        breaks: List['StructureBreak'], 
        start_idx: int, 
        end_idx: int
    ) -> int:
        """Count structure breaks within the leg."""
        count = 0
        for brk in breaks:
            break_idx = getattr(brk, 'break_index', 0)
            if start_idx < break_idx < end_idx:
                count += 1
        return count
    
    def _calc_aggression(
        self, 
        candles: List, 
        start_idx: int, 
        end_idx: int
    ) -> float:
        """Calculate average candle aggression (body/range ratio)."""
        total = 0.0
        count = 0
        
        for i in range(start_idx, min(end_idx + 1, len(candles))):
            candle = candles[i]
            high = getattr(candle, 'high', 0)
            low = getattr(candle, 'low', 0)
            open_p = getattr(candle, 'open', 0)
            close = getattr(candle, 'close', 0)
            
            total_range = high - low
            if total_range > 0:
                body = abs(close - open_p)
                total += body / total_range
                count += 1
        
        return total / count if count > 0 else 0.0
    
    def _calc_impulse_ratios(self):
        """Calculate impulse/correction ratio for each leg."""
        if len(self._legs) < 3:
            return
        
        for i in range(1, len(self._legs) - 1):
            leg = self._legs[i]
            prev = self._legs[i - 1]
            next_leg = self._legs[i + 1]
            
            # Count impulse moves around this leg
            impulse_count = sum(1 for l in [prev, next_leg] if l.is_impulse)
            total = 2
            
            leg.impulse_correction_ratio = impulse_count / total


def analyze_legs(
    swings: List['SwingPoint'],
    breaks: List['StructureBreak'],
    sweeps: Optional[List] = None,
    candles: Optional[List] = None,
    timeframe: str = ""
) -> List[Leg]:
    """Functional API for leg analysis."""
    analyzer = LegAnalyzer(timeframe=timeframe)
    return analyzer.analyze(swings, breaks, sweeps, candles)
