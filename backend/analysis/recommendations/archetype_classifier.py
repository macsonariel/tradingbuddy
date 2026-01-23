"""
Archetype Classifier

Classifies traders into archetypes based on their trading patterns:
- Scalper: Very short holds, high frequency
- Day Trader: Same-day closes, moderate frequency
- Swing Trader: Multi-day holds
- Position Trader: Long-term holds
"""

from typing import List, Tuple
from statistics import mean

from backend.analysis.models import (
    TraderArchetype,
    FrequencyMetrics,
    TimingMetrics,
)
from backend.integrations.ctrader_models import CTraderDeal


class ArchetypeClassifier:
    """Classifies trader into an archetype based on behavior patterns"""
    
    # Thresholds for classification
    SCALPER_MAX_HOLD_MINUTES = 15
    SCALPER_MIN_TRADES_PER_DAY = 10
    
    DAY_TRADER_MAX_HOLD_MINUTES = 60 * 8  # 8 hours (same day)
    DAY_TRADER_MIN_TRADES_PER_DAY = 2
    
    SWING_TRADER_MAX_HOLD_DAYS = 14
    
    # Archetype descriptions
    ARCHETYPE_DESCRIPTIONS = {
        TraderArchetype.SCALPER: (
            "You're a Scalper - trading frequently with very short hold times. "
            "You capitalize on small price movements and aim for many small wins. "
            "Key strengths: Quick decision-making, high activity. "
            "Watch out for: Overtrading, transaction costs eating into profits."
        ),
        TraderArchetype.DAY_TRADER: (
            "You're a Day Trader - closing all positions within the same trading day. "
            "You avoid overnight risk and capture intraday price movements. "
            "Key strengths: No overnight exposure, active market engagement. "
            "Watch out for: Screen fatigue, impulsive trading during choppy markets."
        ),
        TraderArchetype.SWING_TRADER: (
            "You're a Swing Trader - holding positions for days to weeks. "
            "You capture larger price swings and don't need to watch the market constantly. "
            "Key strengths: Larger profit per trade, less screen time. "
            "Watch out for: Overnight gaps, holding through volatility."
        ),
        TraderArchetype.POSITION_TRADER: (
            "You're a Position Trader - taking a long-term view of the markets. "
            "You focus on major trends and fundamental factors. "
            "Key strengths: Lower transaction costs, less noise. "
            "Watch out for: Large drawdowns, opportunity cost of capital."
        ),
        TraderArchetype.MIXED: (
            "You have a Mixed Trading Style - varying your approach based on conditions. "
            "You adapt to different market environments. "
            "Key strengths: Flexibility, diverse opportunities. "
            "Watch out for: Lack of specialization, inconsistent results."
        ),
    }
    
    def classify(
        self,
        frequency: FrequencyMetrics,
        deals: List[CTraderDeal] = None,
    ) -> Tuple[TraderArchetype, float, str]:
        """
        Classify trader into an archetype.
        
        Args:
            frequency: Frequency analysis results
            deals: Optional list of deals for more detailed analysis
            
        Returns:
            Tuple of (archetype, confidence_score, description)
        """
        avg_hold = frequency.avg_hold_duration_minutes
        trades_per_day = frequency.avg_trades_per_day
        
        # Score each archetype
        scores = {
            TraderArchetype.SCALPER: self._score_scalper(avg_hold, trades_per_day),
            TraderArchetype.DAY_TRADER: self._score_day_trader(avg_hold, trades_per_day),
            TraderArchetype.SWING_TRADER: self._score_swing_trader(avg_hold, trades_per_day),
            TraderArchetype.POSITION_TRADER: self._score_position_trader(avg_hold, trades_per_day),
        }
        
        # Get highest scoring archetype
        best_archetype = max(scores, key=scores.get)
        best_score = scores[best_archetype]
        
        # If no clear winner, classify as mixed
        second_best = sorted(scores.values(), reverse=True)[1]
        if best_score < 0.5 or (best_score - second_best) < 0.15:
            archetype = TraderArchetype.MIXED
            confidence = 0.5
        else:
            archetype = best_archetype
            confidence = best_score
        
        description = self.ARCHETYPE_DESCRIPTIONS.get(archetype, "")
        
        return archetype, confidence, description
    
    def _score_scalper(self, avg_hold: float, trades_per_day: float) -> float:
        """Score how well the trading pattern matches a scalper."""
        score = 0.0
        
        # Hold time scoring (max 0.6)
        if avg_hold <= self.SCALPER_MAX_HOLD_MINUTES:
            score += 0.6
        elif avg_hold <= self.SCALPER_MAX_HOLD_MINUTES * 2:
            # Partial credit
            ratio = 1 - (avg_hold - self.SCALPER_MAX_HOLD_MINUTES) / self.SCALPER_MAX_HOLD_MINUTES
            score += 0.6 * max(0, ratio)
        
        # Trade frequency scoring (max 0.4)
        if trades_per_day >= self.SCALPER_MIN_TRADES_PER_DAY:
            score += 0.4
        elif trades_per_day >= self.SCALPER_MIN_TRADES_PER_DAY / 2:
            # Partial credit
            ratio = trades_per_day / self.SCALPER_MIN_TRADES_PER_DAY
            score += 0.4 * ratio
        
        return score
    
    def _score_day_trader(self, avg_hold: float, trades_per_day: float) -> float:
        """Score how well the trading pattern matches a day trader."""
        score = 0.0
        
        # Hold time: should be between scalper and overnight
        if self.SCALPER_MAX_HOLD_MINUTES < avg_hold <= self.DAY_TRADER_MAX_HOLD_MINUTES:
            # Sweet spot for day trading
            if 30 <= avg_hold <= 240:  # 30 mins to 4 hours
                score += 0.6
            else:
                score += 0.4
        elif avg_hold <= self.SCALPER_MAX_HOLD_MINUTES:
            # Too short, more like scalping
            score += 0.2
        
        # Trade frequency
        if self.DAY_TRADER_MIN_TRADES_PER_DAY <= trades_per_day < self.SCALPER_MIN_TRADES_PER_DAY:
            score += 0.4
        elif trades_per_day >= 1:
            score += 0.2
        
        return score
    
    def _score_swing_trader(self, avg_hold: float, trades_per_day: float) -> float:
        """Score how well the trading pattern matches a swing trader."""
        score = 0.0
        
        avg_hold_days = avg_hold / (60 * 24)
        
        # Hold time: 1-14 days
        if 1 <= avg_hold_days <= self.SWING_TRADER_MAX_HOLD_DAYS:
            score += 0.6
        elif 0.5 <= avg_hold_days < 1:
            # Borderline day/swing
            score += 0.3
        elif self.SWING_TRADER_MAX_HOLD_DAYS < avg_hold_days <= 30:
            # Long swing
            score += 0.4
        
        # Trade frequency: typically 1-5 trades per week
        trades_per_week = trades_per_day * 5
        if 1 <= trades_per_week <= 10:
            score += 0.4
        elif trades_per_week < 1:
            score += 0.2
        
        return score
    
    def _score_position_trader(self, avg_hold: float, trades_per_day: float) -> float:
        """Score how well the trading pattern matches a position trader."""
        score = 0.0
        
        avg_hold_days = avg_hold / (60 * 24)
        
        # Hold time: >14 days
        if avg_hold_days > self.SWING_TRADER_MAX_HOLD_DAYS:
            score += 0.6
        elif avg_hold_days > 7:
            # Long swing, somewhat position-like
            score += 0.3
        
        # Trade frequency: very low
        trades_per_month = trades_per_day * 20  # ~20 trading days
        if trades_per_month <= 5:
            score += 0.4
        elif trades_per_month <= 10:
            score += 0.2
        
        return score
