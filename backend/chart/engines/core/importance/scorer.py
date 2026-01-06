"""Importance Scorer - Scores elements by contextual relevance.

The scorer evaluates each element on 5 dimensions and applies
context-based modifiers from market state and confluence.
"""
from typing import List, Dict, Any, Optional

from backend.chart.engines.core.schemas import (
    SwingPoint, ProtectedLevel, FairValueGap, StructureBreak,
    CharacterChange, LiquidityPool, Candle
)
from backend.chart.engines.core.pipeline.skeleton import StructureSkeleton
from backend.chart.engines.core.pipeline.sections import StructuralSection
from backend.chart.engines.core.universal_interpreter.state_machine import MarketState, MarketBias
from backend.chart.engines.core.importance import (
    ImportanceScore, LifecycleState,
    STRUCTURAL_SCORES, RECENCY_SCORES, VALIDATION_SCORES,
    CONFLUENCE_MULTIPLIERS, proximity_score
)


class ImportanceScorer:
    """Scores elements by contextual importance.
    
    Importance is NOT absolute - it depends on:
    - Current structure (skeleton)
    - Current section
    - Current market state
    - Distance from price
    - Element validation history
    """
    
    def __init__(self, atr: float = 0.0):
        """Initialize scorer.
        
        Args:
            atr: Average True Range for proximity calculations
        """
        self.atr = atr or 100  # Default fallback
    
    def score_all(
        self,
        elements: List[Any],
        skeleton: StructureSkeleton,
        current_section: StructuralSection,
        market_state: MarketState,
        market_bias: MarketBias,
        current_price: float,
        current_leg_index: int = 0
    ) -> List[ImportanceScore]:
        """Score all elements and return sorted by importance."""
        scored = []
        
        for element in elements:
            score = self.score_element(
                element,
                skeleton,
                current_section,
                market_state,
                market_bias,
                current_price,
                current_leg_index
            )
            if score and score.final_score > 0:
                scored.append(score)
        
        # Sort by final score descending
        scored.sort(key=lambda x: x.final_score, reverse=True)
        
        return scored
    
    def score_element(
        self,
        element: Any,
        skeleton: StructureSkeleton,
        current_section: StructuralSection,
        market_state: MarketState,
        market_bias: MarketBias,
        current_price: float,
        current_leg_index: int = 0
    ) -> Optional[ImportanceScore]:
        """Score a single element."""
        
        # Determine element type and get appropriate scorer
        element_type = self._get_element_type(element)
        element_id = self._get_element_id(element)
        
        # Create score object
        score = ImportanceScore(
            element_id=element_id,
            element_type=element_type
        )
        
        # Score each dimension
        score.structural_relevance = self._score_structural_relevance(
            element, element_type, skeleton
        )
        
        score.recency = self._score_recency(
            element, current_leg_index
        )
        
        score.validation_quality = self._score_validation(
            element, element_type
        )
        
        score.proximity = self._score_proximity(
            element, current_price
        )
        
        # Apply confluence multiplier
        score.confluence_multiplier = self._get_confluence_multiplier(
            element, element_type, skeleton
        )
        
        # Apply state-based modifier
        score.state_modifier = self._get_state_modifier(
            element, element_type, market_state, market_bias
        )
        
        # Set lifecycle state
        score.lifecycle_state = self._get_lifecycle_state(element, element_type)
        
        # Apply FRESHNESS BONUS for elements in current/last leg
        # Elements in current leg get 1.5x boost, last leg gets 1.2x
        # This compensates for lack of validation (they're too new to be tested)
        freshness_bonus = self._get_freshness_bonus(element, current_leg_index)
        score.state_modifier *= freshness_bonus
        
        # Compute final score
        score.compute_final_score()
        
        # Generate one-sentence explanation (if can't explain, hide it)
        score.one_sentence = self._generate_explanation(
            element, element_type, skeleton, market_state, score.final_score
        )
        
        # Extract element data for rendering (position info needed by frontend)
        score.element_data = self._extract_element_data(element, element_type)
        
        return score
    
    def _extract_element_data(self, element: Any, element_type: str) -> dict:
        """Extract rendering data from element (price, timestamp, index, etc.)."""
        data = {}
        
        # Common fields
        if hasattr(element, 'price'):
            data['price'] = element.price
        if hasattr(element, 'timestamp'):
            data['timestamp'] = element.timestamp
        if hasattr(element, 'index'):
            data['index'] = element.index
        if hasattr(element, 'id'):
            data['id'] = element.id
            
        # Swing-specific
        if hasattr(element, 'kind'):
            data['kind'] = element.kind
        if hasattr(element, 'degree'):
            data['degree'] = element.degree
        if hasattr(element, 'label'):
            data['label'] = element.label
            
        # Structure break specific
        if hasattr(element, 'break_index'):
            data['index'] = element.break_index
        if hasattr(element, 'break_price'):
            data['price'] = element.break_price
        if hasattr(element, 'break_timestamp'):
            data['timestamp'] = element.break_timestamp
        if hasattr(element, 'direction'):
            data['direction'] = element.direction
            
        # FVG specific
        if hasattr(element, 'high') and hasattr(element, 'low'):
            data['high'] = element.high
            data['low'] = element.low
            data['price'] = (element.high + element.low) / 2
        if hasattr(element, 'start_index'):
            data['start_index'] = element.start_index
        if hasattr(element, 'end_index'):
            data['end_index'] = element.end_index
        if hasattr(element, 'start_timestamp'):
            data['start_timestamp'] = element.start_timestamp
            data['timestamp'] = element.start_timestamp
            
        # Protected level specific
        if hasattr(element, 'origin_index'):
            data['index'] = element.origin_index
        if hasattr(element, 'origin_timestamp'):
            data['timestamp'] = element.origin_timestamp
            
        return data
    
    def _get_element_type(self, element: Any) -> str:
        """Determine element type from object with direction."""
        if isinstance(element, SwingPoint):
            return f"{element.degree}_{element.kind}"
        elif isinstance(element, ProtectedLevel):
            return f"protected_{element.kind}"
        elif isinstance(element, FairValueGap):
            return f"fvg_{element.direction}"
        elif isinstance(element, StructureBreak):
            # Include direction: structure_break_bullish or structure_break_bearish
            direction = "bullish" if element.direction == "up" else "bearish"
            return f"structure_break_{direction}"
        elif isinstance(element, CharacterChange):
            # Include direction: choch_bullish or choch_bearish
            direction = "bullish" if element.direction == "up" else "bearish"
            return f"choch_{direction}"
        elif isinstance(element, LiquidityPool):
            return "liquidity_pool"
        else:
            return "unknown"
    
    def _get_element_id(self, element: Any) -> str:
        """Generate unique ID for element."""
        if hasattr(element, 'index'):
            return f"{type(element).__name__}_{element.index}"
        elif hasattr(element, 'break_index'):
            return f"{type(element).__name__}_{element.break_index}"
        else:
            return f"{type(element).__name__}_{id(element)}"
    
    def _score_structural_relevance(
        self,
        element: Any,
        element_type: str,
        skeleton: StructureSkeleton
    ) -> float:
        """Score based on structural role."""
        
        # External elements get highest scores
        if "external" in element_type:
            if element_type in ["external_high", "external_low"]:
                return STRUCTURAL_SCORES["external_high"]
            return STRUCTURAL_SCORES.get("external_bos", 35)
        
        # Character change is always significant
        if "choch" in element_type:
            return STRUCTURAL_SCORES["external_choch"]
        
        # Structure break
        if "structure_break" in element_type:
            if hasattr(element, 'level') and element.level == "external":
                return STRUCTURAL_SCORES["external_bos"]
            return STRUCTURAL_SCORES["internal_bos"]
        
        # Protected levels
        if "protected" in element_type:
            # Check if it's the defining low/high
            if isinstance(element, ProtectedLevel):
                if skeleton.external_low and element.price == skeleton.external_low.price:
                    return STRUCTURAL_SCORES["external_low"]
                if skeleton.external_high and element.price == skeleton.external_high.price:
                    return STRUCTURAL_SCORES["external_high"]
            return STRUCTURAL_SCORES["internal_swing"]
        
        # Internal swings
        if "internal" in element_type:
            return STRUCTURAL_SCORES["internal_swing"]
        
        # Default noise
        return STRUCTURAL_SCORES["noise"]
    
    def _score_recency(self, element: Any, current_leg_index: int) -> float:
        """Score based on how recent the element is."""
        if hasattr(element, 'leg_index'):
            legs_ago = current_leg_index - element.leg_index
        else:
            legs_ago = 3  # Default to medium age
        
        # Clamp to available scores
        legs_ago = max(0, min(legs_ago, 5))
        return RECENCY_SCORES.get(legs_ago, 5)
    
    def _score_validation(self, element: Any, element_type: str) -> float:
        """Score based on validation/reaction quality."""
        
        # Protected levels - check if tested
        if hasattr(element, 'test_count'):
            if element.test_count >= 3:
                return VALIDATION_SCORES["multiple_reactions"]
            elif element.test_count >= 1:
                return VALIDATION_SCORES["single_reaction"]
        
        # Broken elements
        if hasattr(element, 'broken') and element.broken:
            return VALIDATION_SCORES["chopped_through"]
        
        # FVGs - check filled status
        if hasattr(element, 'filled'):
            if element.filled:
                return VALIDATION_SCORES["weak_bounce"]
            return VALIDATION_SCORES["untested"]
        
        # Default for new elements
        return VALIDATION_SCORES["untested"]
    
    def _score_proximity(self, element: Any, current_price: float) -> float:
        """Score based on distance from current price."""
        if not current_price:
            return 0
        
        # Get element price
        element_price = 0
        if hasattr(element, 'price'):
            element_price = element.price
        elif hasattr(element, 'high') and hasattr(element, 'low'):
            element_price = (element.high + element.low) / 2
        elif hasattr(element, 'break_price'):
            element_price = element.break_price
        
        if not element_price:
            return 0
        
        # Calculate distance in ATR
        distance = abs(element_price - current_price)
        distance_atr = distance / self.atr if self.atr else 0
        
        return proximity_score(distance_atr)
    
    def _get_confluence_multiplier(
        self,
        element: Any,
        element_type: str,
        skeleton: StructureSkeleton
    ) -> float:
        """Calculate confluence multiplier."""
        multiplier = 1.0
        
        # Check for structure + FVG confluence
        if "fvg" in element_type or "protected" in element_type:
            # Could check if FVG overlaps with protected level...
            # For now, return base multiplier
            pass
        
        return multiplier
    
    def _get_state_modifier(
        self,
        element: Any,
        element_type: str,
        market_state: MarketState,
        market_bias: MarketBias
    ) -> float:
        """Apply state-based importance modifier.
        
        In certain states, certain elements become more or less important.
        """
        modifier = 1.0
        
        # In pullback: demand/support zones get boost
        if market_state == MarketState.PULLBACK:
            if market_bias == MarketBias.BULLISH:
                if "protected_low" in element_type or "fvg_bullish" in element_type:
                    modifier = 1.5
                if "protected_high" in element_type or "fvg_bearish" in element_type:
                    modifier = 0.5
            elif market_bias == MarketBias.BEARISH:
                if "protected_high" in element_type or "fvg_bearish" in element_type:
                    modifier = 1.5
                if "protected_low" in element_type or "fvg_bullish" in element_type:
                    modifier = 0.5
        
        # In transition: CHoCH levels are critical
        if market_state == MarketState.STRUCTURE_SHIFT:
            if "choch" in element_type:
                modifier = 2.0
            if "structure_break" in element_type:
                modifier = 1.5
        
        # In continuation: structure breaks matter
        if market_state == MarketState.CONTINUATION:
            if "structure_break" in element_type:
                modifier = 1.3
        
        return modifier
    
    def _get_freshness_bonus(self, element: Any, current_leg_index: int) -> float:
        """Apply freshness bonus for elements in current/last leg.
        
        New elements haven't had time to be validated or tested, so they
        score low on validation. This bonus compensates for that.
        
        Returns:
            Multiplier: 1.5 for current leg, 1.3 for last leg, 1.0 otherwise
        """
        element_leg_index = 0
        
        if hasattr(element, 'leg_index'):
            element_leg_index = element.leg_index
        elif hasattr(element, 'index'):
            # Approximate leg based on index position
            # Elements in last 20% of data are "current leg"
            element_leg_index = current_leg_index
        
        legs_ago = current_leg_index - element_leg_index
        
        if legs_ago <= 0:
            # Current leg - maximum freshness bonus
            return 1.5
        elif legs_ago == 1:
            # Last leg - moderate freshness bonus
            return 1.3
        elif legs_ago == 2:
            # 2 legs ago - small bonus
            return 1.1
        else:
            # Older elements - no bonus
            return 1.0
    
    def _get_lifecycle_state(self, element: Any, element_type: str) -> LifecycleState:
        """Determine lifecycle state of element."""
        
        # Check for broken elements
        if hasattr(element, 'broken') and element.broken:
            return LifecycleState.BROKEN
        
        # Check for mitigated (FVGs)
        if hasattr(element, 'filled') and element.filled:
            return LifecycleState.MITIGATED
        
        # Check for mitigated (order blocks)
        if hasattr(element, 'mitigated') and element.mitigated:
            return LifecycleState.MITIGATED
        
        # Check for tested
        if hasattr(element, 'test_count') and element.test_count > 0:
            return LifecycleState.TESTED
        
        # Default to valid
        return LifecycleState.VALID
    
    def _generate_explanation(
        self,
        element: Any,
        element_type: str,
        skeleton: StructureSkeleton,
        market_state: MarketState,
        score: float
    ) -> str:
        """Generate one-sentence explanation.
        
        If we can't explain it in one sentence, don't show it.
        """
        # Get element price for the explanation
        price = 0
        if hasattr(element, 'price'):
            price = element.price
        elif hasattr(element, 'high') and hasattr(element, 'low'):
            price = (element.high + element.low) / 2
        elif hasattr(element, 'break_price'):
            price = element.break_price
        
        # Generate based on type and context
        templates = {
            # Swings
            "external_high": "🔴 EXTERNAL HIGH at {price:.2f} - major resistance, defines bearish structure boundary",
            "external_low": "🟢 EXTERNAL LOW at {price:.2f} - major support, defines bullish structure anchor",
            "internal_high": "Internal high at {price:.2f} - minor resistance within structure",
            "internal_low": "Internal low at {price:.2f} - minor support within structure",
            
            # Protected levels
            "protected_high": "🔴 Protected High at {price:.2f} - break confirms bullish BOS",
            "protected_low": "🟢 Protected Low at {price:.2f} - break invalidates bullish structure",
            
            # FVGs
            "fvg_bullish": "🟢 Bullish FVG at {price:.2f} - demand zone, potential long entry",
            "fvg_bearish": "🔴 Bearish FVG at {price:.2f} - supply zone, potential short entry",
            
            # Structure breaks - with direction
            "structure_break_bullish": "🟢 BULLISH BOS at {price:.2f} - confirms upward structure",
            "structure_break_bearish": "🔴 BEARISH BOS at {price:.2f} - confirms downward structure",
            
            # Character changes - with direction
            "choch_bullish": "🟢⚡ BULLISH CHoCH at {price:.2f} - trend reversal to BULLISH!",
            "choch_bearish": "🔴⚡ BEARISH CHoCH at {price:.2f} - trend reversal to BEARISH!",
            
            # Liquidity
            "liquidity_pool": "💰 Liquidity pool at {price:.2f} - stop hunt target",
        }
        
        # Low-scoring elements don't get explanations (will be hidden)
        if score < 20:
            return ""
        
        template = templates.get(element_type)
        if template:
            return template.format(price=price)
        
        # Generic fallback for medium scores
        if score >= 40:
            return f"Market level at {price:.2f}"
        
        return ""
