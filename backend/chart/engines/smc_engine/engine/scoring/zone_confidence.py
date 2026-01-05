"""Zone Confidence Scorer - comprehensive confidence scoring for SMC zones.

Calculates a 0-100% confidence score based on multiple factors:
- Impulse Strength (25%): How strong was the move after zone formation
- Volume (20%): Volume at zone formation vs average
- Freshness (20%): Fresh zones score higher
- Rejections (15%): Number of times price respected the zone
- HTF Alignment (10%): Zone visible on higher timeframes
- Size (10%): Zone size relative to ATR
"""
from dataclasses import dataclass
from typing import List, Optional
from backend.chart.engines.price_action_engine.engine.schemas import Candle
from backend.chart.engines.smc_engine.engine.schemas import OrderBlock


@dataclass
class ConfidenceWeights:
    """Weights for confidence factors."""
    impulse: float = 0.25
    volume: float = 0.20
    freshness: float = 0.20
    rejections: float = 0.15
    htf_alignment: float = 0.10
    size: float = 0.10


@dataclass
class ConfidenceBreakdown:
    """Detailed breakdown of confidence score."""
    total: float  # 0-100
    impulse_score: float
    volume_score: float
    freshness_score: float
    rejection_score: float
    htf_score: float
    size_score: float
    rating: str  # 'high', 'medium', 'low'


class ZoneConfidenceScorer:
    """Calculate comprehensive confidence scores for zones."""
    
    def __init__(self, weights: Optional[ConfidenceWeights] = None):
        self.weights = weights or ConfidenceWeights()
    
    def score_order_block(
        self,
        ob: OrderBlock,
        candles: List[Candle],
        current_index: int,
        atr: float,
        avg_volume: float
    ) -> ConfidenceBreakdown:
        """Score an Order Block's confidence.
        
        Args:
            ob: The Order Block to score
            candles: Full candle list
            current_index: Current candle index
            atr: Average True Range
            avg_volume: Average volume
            
        Returns:
            ConfidenceBreakdown with detailed scores
        """
        # Calculate individual factor scores (0-100 each)
        impulse_score = self._score_impulse(ob, candles, atr)
        volume_score = self._score_volume(ob, candles, avg_volume)
        freshness_score = self._score_freshness(ob, current_index)
        rejection_score = self._score_rejections(ob)
        htf_score = self._score_htf_alignment(ob)
        size_score = self._score_size(ob, atr)
        
        # Calculate weighted total
        total = (
            impulse_score * self.weights.impulse +
            volume_score * self.weights.volume +
            freshness_score * self.weights.freshness +
            rejection_score * self.weights.rejections +
            htf_score * self.weights.htf_alignment +
            size_score * self.weights.size
        )
        
        # Determine rating
        if total >= 70:
            rating = 'high'
        elif total >= 40:
            rating = 'medium'
        else:
            rating = 'low'
        
        return ConfidenceBreakdown(
            total=round(total, 1),
            impulse_score=round(impulse_score, 1),
            volume_score=round(volume_score, 1),
            freshness_score=round(freshness_score, 1),
            rejection_score=round(rejection_score, 1),
            htf_score=round(htf_score, 1),
            size_score=round(size_score, 1),
            rating=rating
        )
    
    def _score_impulse(
        self,
        ob: OrderBlock,
        candles: List[Candle],
        atr: float
    ) -> float:
        """Score based on impulse move strength after OB formation."""
        if ob.index >= len(candles) - 3:
            return 50.0  # Not enough data, neutral score
        
        # Look at next 3-5 candles after OB
        look_ahead = min(5, len(candles) - ob.index - 1)
        
        if ob.direction == 'bullish':
            # Expect price to move up after demand OB
            move = max(candles[ob.index + i].high for i in range(1, look_ahead + 1)) - ob.high
        else:
            # Expect price to move down after supply OB
            move = ob.low - min(candles[ob.index + i].low for i in range(1, look_ahead + 1))
        
        # Score based on move relative to ATR
        if atr == 0:
            return 50.0
        
        ratio = move / atr
        # Score: 1 ATR = 60%, 2 ATR = 80%, 3+ ATR = 100%
        score = min(100, 40 + (ratio * 20))
        return max(0, score)
    
    def _score_volume(
        self,
        ob: OrderBlock,
        candles: List[Candle],
        avg_volume: float
    ) -> float:
        """Score based on volume at OB formation."""
        if avg_volume == 0 or ob.index >= len(candles):
            return 50.0
        
        ob_volume = candles[ob.index].volume
        ratio = ob_volume / avg_volume
        
        # Score: 1x avg = 50%, 1.5x = 75%, 2x+ = 100%
        if ratio >= 2.0:
            return 100.0
        elif ratio >= 1.5:
            return 75 + (ratio - 1.5) * 50
        elif ratio >= 1.0:
            return 50 + (ratio - 1.0) * 50
        else:
            return max(20, ratio * 50)
    
    def _score_freshness(self, ob: OrderBlock, current_index: int) -> float:
        """Score based on how fresh the OB is."""
        if ob.status == 'broken':
            return 0.0
        if ob.status == 'mitigated':
            return max(0, 30 - ob.mitigated_percent * 0.3)
        
        # Fresh OB - score based on age
        age = current_index - ob.index
        
        if age <= 5:
            return 100.0  # Very fresh
        elif age <= 20:
            return 100 - (age - 5) * 2  # Gradual decay
        elif age <= 50:
            return 70 - (age - 20) * 1.5
        else:
            return max(20, 25 - (age - 50) * 0.1)
    
    def _score_rejections(self, ob: OrderBlock) -> float:
        """Score based on number of rejections/touches."""
        touches = ob.touches
        
        if touches == 0:
            return 80.0  # Untested, high potential
        elif touches == 1:
            return 100.0  # First touch is best
        elif touches == 2:
            return 70.0  # Still good
        elif touches == 3:
            return 50.0  # Getting weak
        else:
            return max(10, 50 - (touches - 3) * 15)  # Multiple touches = weak
    
    def _score_htf_alignment(self, ob: OrderBlock) -> float:
        """Score based on HTF alignment (placeholder - needs HTF data)."""
        # TODO: Implement actual HTF check
        # For now, return moderate score
        return 60.0
    
    def _score_size(self, ob: OrderBlock, atr: float) -> float:
        """Score based on OB size relative to ATR."""
        if atr == 0:
            return 50.0
        
        ob_size = ob.high - ob.low
        ratio = ob_size / atr
        
        # Ideal size is 0.3-0.8 ATR
        if 0.3 <= ratio <= 0.8:
            return 100.0
        elif ratio < 0.3:
            # Too small
            return max(30, ratio / 0.3 * 70 + 30)
        else:
            # Too large
            return max(30, 100 - (ratio - 0.8) * 35)


def score_zone_confidence(
    ob: OrderBlock,
    candles: List[Candle],
    current_index: int = None
) -> ConfidenceBreakdown:
    """Functional API for zone confidence scoring."""
    if current_index is None:
        current_index = len(candles) - 1
    
    # Calculate ATR and average volume
    if len(candles) < 14:
        atr = sum(c.spread for c in candles) / len(candles)
        avg_volume = sum(c.volume for c in candles) / len(candles)
    else:
        recent = candles[-14:]
        atr = sum(c.spread for c in recent) / 14
        avg_volume = sum(c.volume for c in recent) / 14
    
    scorer = ZoneConfidenceScorer()
    return scorer.score_order_block(ob, candles, current_index, atr, avg_volume)
