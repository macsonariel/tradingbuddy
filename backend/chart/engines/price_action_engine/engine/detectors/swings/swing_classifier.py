"""Swing Classifier - classify swings as HH/HL/LH/LL

DETECTOR CONTRACT:
- FACT DETECTION ONLY
- NO interpretation
- NO phase decisions
"""
from typing import List, Optional

from backend.chart.engines.price_action_engine.engine.schemas import SwingPoint


class SwingClassifier:
    """Classify swings based on price relationships.
    
    CONTRACT: DETECT ONLY
    - Input: SwingPoints
    - Output: SwingPoints with labels
    - NO interpretation of trend
    
    Ensures proper alternation: H → L → H → L
    AND external swing alternation: ext_H → ext_L → ext_H → ext_L
    
    Compares:
    - Highs to previous highs: HH (higher high) or LH (lower high)
    - Lows to previous lows: HL (higher low) or LL (lower low)
    """
    
    def classify(self, swings: List[SwingPoint]) -> List[SwingPoint]:
        """Classify swings as HH/HL/LH/LL with proper alternation."""
        if len(swings) < 2:
            return swings
        
        # Sort by index
        sorted_swings = sorted(swings, key=lambda s: s.index)
        
        # First pass: ensure HIGH/LOW alternation (keep most extreme)
        alternating_swings = self._enforce_kind_alternation(sorted_swings)
        
        # Second pass: ensure EXTERNAL alternation (one external per leg)
        alternating_swings = self._enforce_external_alternation(alternating_swings)
        
        # Third pass: classify with labels (HH/HL/LH/LL)
        classified = self._classify_labels(alternating_swings)
        
        return classified
    
    def _enforce_kind_alternation(self, swings: List[SwingPoint]) -> List[SwingPoint]:
        """Ensure swings alternate between high and low.
        
        When consecutive same-kind swings occur, keep the most extreme.
        """
        alternating: List[SwingPoint] = []
        last_kind: Optional[str] = None
        
        for swing in swings:
            if last_kind is None or swing.kind != last_kind:
                alternating.append(swing)
                last_kind = swing.kind
            else:
                # Same kind as last - keep the more extreme one
                if len(alternating) > 0:
                    prev = alternating[-1]
                    if swing.kind == "high":
                        # Keep the higher of the two highs
                        if swing.price > prev.price:
                            alternating[-1] = swing
                    else:
                        # Keep the lower of the two lows
                        if swing.price < prev.price:
                            alternating[-1] = swing
        
        return alternating
    
    def _enforce_external_alternation(self, swings: List[SwingPoint]) -> List[SwingPoint]:
        """Ensure external swings alternate (only one external per leg).
        
        A "leg" is the movement from one swing kind to another.
        If multiple external swings exist in the same leg direction,
        keep only the most extreme one.
        """
        if len(swings) < 3:
            return swings
        
        result: List[SwingPoint] = []
        last_external_high: Optional[SwingPoint] = None
        last_external_low: Optional[SwingPoint] = None
        last_external_high_idx: int = -1
        last_external_low_idx: int = -1
        
        for i, swing in enumerate(swings):
            # For non-external swings, just add them
            if swing.degree != "external":
                result.append(swing)
                continue
            
            # For external swings, enforce alternation
            if swing.kind == "high":
                if last_external_high is not None and last_external_high_idx > last_external_low_idx:
                    # Already have an external high since last external low
                    # Keep the higher one, replace in result
                    if swing.price > last_external_high.price:
                        # Replace the previous external high with internal
                        for j, s in enumerate(result):
                            if s.id == last_external_high.id:
                                result[j] = SwingPoint(
                                    id=s.id, index=s.index, timestamp=s.timestamp,
                                    price=s.price, kind=s.kind, degree="internal",
                                    strength=s.strength, label=s.label,
                                    valid=s.valid, timeframe=s.timeframe
                                )
                                break
                        result.append(swing)
                        last_external_high = swing
                        last_external_high_idx = i
                    else:
                        # Current is lower, demote to internal
                        result.append(SwingPoint(
                            id=swing.id, index=swing.index, timestamp=swing.timestamp,
                            price=swing.price, kind=swing.kind, degree="internal",
                            strength=swing.strength, label=swing.label,
                            valid=swing.valid, timeframe=swing.timeframe
                        ))
                else:
                    result.append(swing)
                    last_external_high = swing
                    last_external_high_idx = i
                    
            elif swing.kind == "low":
                if last_external_low is not None and last_external_low_idx > last_external_high_idx:
                    # Already have an external low since last external high
                    # Keep the lower one
                    if swing.price < last_external_low.price:
                        # Replace the previous external low with internal
                        for j, s in enumerate(result):
                            if s.id == last_external_low.id:
                                result[j] = SwingPoint(
                                    id=s.id, index=s.index, timestamp=s.timestamp,
                                    price=s.price, kind=s.kind, degree="internal",
                                    strength=s.strength, label=s.label,
                                    valid=s.valid, timeframe=s.timeframe
                                )
                                break
                        result.append(swing)
                        last_external_low = swing
                        last_external_low_idx = i
                    else:
                        # Current is higher, demote to internal
                        result.append(SwingPoint(
                            id=swing.id, index=swing.index, timestamp=swing.timestamp,
                            price=swing.price, kind=swing.kind, degree="internal",
                            strength=swing.strength, label=swing.label,
                            valid=swing.valid, timeframe=swing.timeframe
                        ))
                else:
                    result.append(swing)
                    last_external_low = swing
                    last_external_low_idx = i
        
        return result
    
    def _classify_labels(self, swings: List[SwingPoint]) -> List[SwingPoint]:
        """Add HH/HL/LH/LL labels based on price comparison."""
        last_high: Optional[SwingPoint] = None
        last_low: Optional[SwingPoint] = None
        
        classified: List[SwingPoint] = []
        
        for swing in swings:
            label = None
            
            if swing.kind == "high":
                if last_high is not None:
                    if swing.price > last_high.price:
                        label = "HH"  # Higher High
                    else:
                        label = "LH"  # Lower High
                last_high = swing
                
            elif swing.kind == "low":
                if last_low is not None:
                    if swing.price > last_low.price:
                        label = "HL"  # Higher Low
                    else:
                        label = "LL"  # Lower Low
                last_low = swing
            
            # Create new swing with label
            classified.append(SwingPoint(
                id=swing.id,
                index=swing.index,
                timestamp=swing.timestamp,
                price=swing.price,
                kind=swing.kind,
                degree=swing.degree,
                strength=swing.strength,
                label=label,
                valid=swing.valid,
                timeframe=swing.timeframe
            ))
        
        return classified


def classify_swings(swings: List[SwingPoint]) -> List[SwingPoint]:
    """Functional API for swing classification."""
    classifier = SwingClassifier()
    return classifier.classify(swings)
