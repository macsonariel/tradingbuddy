"""Swing Strength - quality scoring and degree classification for swings

DETECTOR CONTRACT:
- FACT DETECTION ONLY
- NO interpretation
- NO phase decisions

External/Internal Classification:
External swings define the current structural "box" - the boundaries.
Internal swings form inside that box.
Structure changes when price breaks the box.
"""
from typing import List, Optional, Tuple
from dataclasses import dataclass

from backend.chart.engines.price_action_engine.engine.schemas import Candle, SwingPoint


@dataclass
class StructuralBox:
    """Represents the current structural range (box)."""
    external_high: Optional[SwingPoint] = None
    external_low: Optional[SwingPoint] = None


class SwingStrengthScorer:
    """Score swing quality/strength and determine degree.
    
    External/Internal Logic:
    - External High = highest unbroken swing high (box ceiling)
    - External Low = lowest unbroken swing low (box floor)
    - When price breaks the box, new external is established
    - Everything inside the box is internal
    """
    
    def score(
        self,
        candles: List[Candle],
        swings: List[SwingPoint]
    ) -> List[SwingPoint]:
        """Score swing strength and determine degree (external/internal)."""
        if not swings or not candles:
            return swings
        
        # Sort swings by index
        sorted_swings = sorted(swings, key=lambda s: s.index)
        
        # Calculate price range for strength normalization
        price_range = max(c.high for c in candles) - min(c.low for c in candles)
        if price_range == 0:
            price_range = 1
        
        # Determine degrees using structural box logic
        degrees = self._determine_degrees_with_box(sorted_swings, candles)
        
        # Calculate strengths and build result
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
    
    def _determine_degrees_with_box(
        self,
        swings: List[SwingPoint],
        candles: List[Candle]
    ) -> dict:
        """Determine external/internal using structural box logic.
        
        The "box" is defined by:
        - External High: the highest unbroken swing high
        - External Low: the lowest unbroken swing low
        
        When price breaks above/below the box, a new external is established.
        All swings inside the current box are internal.
        """
        if not swings:
            return {}
        
        degrees = {s.id: "internal" for s in swings}
        
        # Initialize box with first significant swings
        box = StructuralBox()
        
        # Track current external swing IDs
        current_external_high_id: Optional[str] = None
        current_external_low_id: Optional[str] = None
        
        for swing in swings:
            if swing.kind == "high":
                if box.external_high is None:
                    # First high becomes external
                    box.external_high = swing
                    current_external_high_id = swing.id
                    degrees[swing.id] = "external"
                elif swing.price > box.external_high.price:
                    # Breaks above the box ceiling → new external high
                    # Old external high becomes internal
                    if current_external_high_id:
                        degrees[current_external_high_id] = "internal"
                    
                    box.external_high = swing
                    current_external_high_id = swing.id
                    degrees[swing.id] = "external"
                else:
                    # Inside the box → internal
                    degrees[swing.id] = "internal"
                    
            elif swing.kind == "low":
                if box.external_low is None:
                    # First low becomes external
                    box.external_low = swing
                    current_external_low_id = swing.id
                    degrees[swing.id] = "external"
                elif swing.price < box.external_low.price:
                    # Breaks below the box floor → new external low
                    # Old external low becomes internal
                    if current_external_low_id:
                        degrees[current_external_low_id] = "internal"
                    
                    box.external_low = swing
                    current_external_low_id = swing.id
                    degrees[swing.id] = "external"
                else:
                    # Inside the box → internal
                    degrees[swing.id] = "internal"
        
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
                candles[swing.index - i].high 
                for i in range(1, lookback + 1)
            ] + [
                candles[swing.index + i].high 
                for i in range(1, lookahead + 1)
            ]
            if neighbors:
                prominence = swing.price - max(neighbors)
            else:
                prominence = 0
        else:
            neighbors = [
                candles[swing.index - i].low 
                for i in range(1, lookback + 1)
            ] + [
                candles[swing.index + i].low 
                for i in range(1, lookahead + 1)
            ]
            if neighbors:
                prominence = min(neighbors) - swing.price
            else:
                prominence = 0
        
        # Normalize to 0-1
        strength = min(1.0, max(0.0, prominence / price_range * 10))
        return round(strength, 3)


def score_swings(
    candles: List[Candle],
    swings: List[SwingPoint]
) -> List[SwingPoint]:
    """Functional API for swing scoring."""
    scorer = SwingStrengthScorer()
    return scorer.score(candles, swings)
