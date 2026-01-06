"""Swing Strength - Quality scoring and External/Internal classification.

CONTRACT:
- FACT DETECTION ONLY  
- NO interpretation

External/Internal Classification:
- External swings define the structural "box" (boundaries)
- Internal swings form inside that box
- Structure changes when price breaks the box
"""
from typing import List, Optional
from dataclasses import dataclass

from backend.chart.engines.core.schemas import Candle, SwingPoint


@dataclass
class StructuralBox:
    """Current structural range (box)."""
    external_high: Optional[SwingPoint] = None
    external_low: Optional[SwingPoint] = None


class SwingStrengthScorer:
    """Score swing quality and determine External/Internal degree.
    
    External = Swing that defines structural boundary
    Internal = Swing inside the structural box
    
    When price breaks the box, new external is established.
    """
    
    def score(
        self,
        candles: List[Candle],
        swings: List[SwingPoint]
    ) -> List[SwingPoint]:
        """Score swing strength and determine degree."""
        if not swings or not candles:
            return swings
        
        sorted_swings = sorted(swings, key=lambda s: s.index)
        
        price_range = max(c.high for c in candles) - min(c.low for c in candles)
        if price_range == 0:
            price_range = 1
        
        degrees = self._determine_degrees_with_box(sorted_swings)
        
        scored: List[SwingPoint] = []
        
        for swing in sorted_swings:
            strength = self._calculate_strength(candles, swing, price_range)
            degree = degrees.get(swing.id, "internal")
            
            scored.append(SwingPoint(
                id=swing.id,
                index=swing.index,
                timestamp=swing.timestamp,
                price=swing.price,
                kind=swing.kind,
                degree=degree,
                strength=strength,
                label=swing.label,
                valid=swing.valid,
                timeframe=swing.timeframe
            ))
        
        return scored
    
    def _determine_degrees_with_box(self, swings: List[SwingPoint]) -> dict:
        """Determine external/internal using structural box logic."""
        if not swings:
            return {}
        
        degrees = {s.id: "internal" for s in swings}
        box = StructuralBox()
        current_ext_high_id: Optional[str] = None
        current_ext_low_id: Optional[str] = None
        
        for swing in swings:
            if swing.kind == "high":
                if box.external_high is None:
                    box.external_high = swing
                    current_ext_high_id = swing.id
                    degrees[swing.id] = "external"
                elif swing.price > box.external_high.price:
                    # Breaks box - new external, old becomes internal
                    if current_ext_high_id:
                        degrees[current_ext_high_id] = "internal"
                    box.external_high = swing
                    current_ext_high_id = swing.id
                    degrees[swing.id] = "external"
                    
            elif swing.kind == "low":
                if box.external_low is None:
                    box.external_low = swing
                    current_ext_low_id = swing.id
                    degrees[swing.id] = "external"
                elif swing.price < box.external_low.price:
                    if current_ext_low_id:
                        degrees[current_ext_low_id] = "internal"
                    box.external_low = swing
                    current_ext_low_id = swing.id
                    degrees[swing.id] = "external"
        
        return degrees
    
    def _calculate_strength(
        self,
        candles: List[Candle],
        swing: SwingPoint,
        price_range: float
    ) -> float:
        """Calculate swing strength based on prominence."""
        lookback = min(5, swing.index)
        lookahead = min(5, len(candles) - swing.index - 1)
        
        if swing.kind == "high":
            neighbors = [
                candles[swing.index - i].high for i in range(1, lookback + 1)
            ] + [
                candles[swing.index + i].high for i in range(1, lookahead + 1)
            ]
            prominence = swing.price - max(neighbors) if neighbors else 0
        else:
            neighbors = [
                candles[swing.index - i].low for i in range(1, lookback + 1)
            ] + [
                candles[swing.index + i].low for i in range(1, lookahead + 1)
            ]
            prominence = min(neighbors) - swing.price if neighbors else 0
        
        strength = min(1.0, max(0.0, prominence / price_range * 10))
        return round(strength, 3)


def score_swings(
    candles: List[Candle],
    swings: List[SwingPoint]
) -> List[SwingPoint]:
    """Functional API for swing scoring."""
    scorer = SwingStrengthScorer()
    return scorer.score(candles, swings)
