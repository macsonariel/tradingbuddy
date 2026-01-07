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

from backend.chart.engines.core.schemas.candle import Candle
from backend.chart.engines.core.schemas.swing import SwingPoint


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
        """Determine external/internal using leg-based logic.
        
        ALGORITHM:
        - Each leg has exactly ONE external high and ONE external low
        - The extreme point of the leg is external (highest high / lowest low)
        - New leg starts when protected level is broken (BOS/CHoCH)
        - Keep the LAST 3 external highs and LAST 3 external lows
        - This provides enough data for HTF direction (4-6 external swings)
        """
        if not swings:
            return {}
        
        degrees = {s.id: "internal" for s in swings}
        
        # Track current leg state
        leg_direction: Optional[str] = None  # "bullish" or "bearish"
        
        # Track external swing IDs - keep last 3 of each type for HTF direction
        MAX_EXTERNALS_PER_TYPE = 3
        external_high_ids: list = []  # List of IDs, newest last
        external_low_ids: list = []   # List of IDs, newest last
        
        # Track extreme prices for the current leg
        leg_high_price: float = 0.0
        leg_low_price: float = float('inf')
        
        # Track current leg's external (can be replaced within same leg)
        current_leg_high_id: Optional[str] = None
        current_leg_low_id: Optional[str] = None
        
        # Protected levels for BOS detection
        protected_high: float = 0.0
        protected_low: float = float('inf')
        
        for swing in swings:
            # Check for leg flip (BOS/CHoCH)
            leg_flipped = False
            
            if leg_direction == "bullish" and swing.kind == "low":
                # In bullish leg, check if we broke protected low
                if swing.price < protected_low:
                    # BOS DOWN - leg flips to bearish
                    leg_direction = "bearish"
                    leg_flipped = True
                    # Commit current leg's high to permanent externals before resetting
                    if current_leg_high_id:
                        external_high_ids.append(current_leg_high_id)
                        # Keep only last MAX_EXTERNALS_PER_TYPE
                        if len(external_high_ids) > MAX_EXTERNALS_PER_TYPE:
                            old_id = external_high_ids.pop(0)
                            degrees[old_id] = "internal"
                    # Reset for new leg
                    current_leg_high_id = None
                    leg_low_price = swing.price
                    leg_high_price = 0.0
                    
            elif leg_direction == "bearish" and swing.kind == "high":
                # In bearish leg, check if we broke protected high
                if swing.price > protected_high:
                    # BOS UP - leg flips to bullish
                    leg_direction = "bullish"
                    leg_flipped = True
                    # Commit current leg's low to permanent externals before resetting
                    if current_leg_low_id:
                        external_low_ids.append(current_leg_low_id)
                        # Keep only last MAX_EXTERNALS_PER_TYPE
                        if len(external_low_ids) > MAX_EXTERNALS_PER_TYPE:
                            old_id = external_low_ids.pop(0)
                            degrees[old_id] = "internal"
                    # Reset for new leg
                    current_leg_low_id = None
                    leg_high_price = swing.price
                    leg_low_price = float('inf')
            
            # Handle first swings (establish initial leg)
            if leg_direction is None:
                if swing.kind == "high":
                    leg_direction = "bullish"
                    leg_high_price = swing.price
                    protected_high = swing.price
                elif swing.kind == "low":
                    leg_direction = "bearish"
                    leg_low_price = swing.price
                    protected_low = swing.price
            
            # Assign external/internal based on extremes
            if swing.kind == "high":
                if swing.price >= leg_high_price or leg_flipped:
                    # This is the new extreme high of the leg
                    # Demote previous leg high to internal (it's replaced within same leg)
                    if current_leg_high_id and current_leg_high_id != swing.id:
                        degrees[current_leg_high_id] = "internal"
                    
                    # Mark this as external
                    degrees[swing.id] = "external"
                    current_leg_high_id = swing.id
                    leg_high_price = swing.price
                    
                    # Update protected high (for bearish leg BOS detection)
                    protected_high = max(protected_high, swing.price)
                
            elif swing.kind == "low":
                if swing.price <= leg_low_price or leg_flipped:
                    # This is the new extreme low of the leg
                    # Demote previous leg low to internal (it's replaced within same leg)
                    if current_leg_low_id and current_leg_low_id != swing.id:
                        degrees[current_leg_low_id] = "internal"
                    
                    # Mark this as external
                    degrees[swing.id] = "external"
                    current_leg_low_id = swing.id
                    leg_low_price = swing.price
                    
                    # Update protected low (for bullish leg BOS detection)
                    protected_low = min(protected_low, swing.price)
        
        # After processing, also add current leg's externals to the list
        # (They haven't been committed yet since no leg flip occurred)
        if current_leg_high_id and current_leg_high_id not in external_high_ids:
            external_high_ids.append(current_leg_high_id)
        if current_leg_low_id and current_leg_low_id not in external_low_ids:
            external_low_ids.append(current_leg_low_id)
        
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
