"""
Risk Analyzer

Analyzes risk management practices including stop loss usage,
take profit usage, position sizing, and risk-reward ratios.
"""

from typing import List, Dict, Optional
from statistics import mean, stdev
from collections import defaultdict

from backend.integrations.ctrader_models import CTraderDeal, CTraderPosition
from backend.analysis.models import RiskMetrics


class RiskAnalyzer:
    """Analyzes risk management practices"""
    
    def analyze(
        self,
        deals: List[CTraderDeal],
        positions: Optional[List[CTraderPosition]] = None
    ) -> RiskMetrics:
        """
        Analyze risk management from trade history.
        
        Args:
            deals: List of closed deals from cTrader
            positions: Optional list of current/historical positions with SL/TP info
            
        Returns:
            RiskMetrics with analysis results
        """
        if not deals:
            return RiskMetrics()
        
        # Position sizing analysis
        volumes = [d.volume for d in deals if d.volume > 0]
        avg_size = mean(volumes) if volumes else 0.0
        size_std = stdev(volumes) if len(volumes) > 1 else 0.0
        
        # Calculate consistency (1 = all same size, 0 = highly varied)
        # Using coefficient of variation (CV) inverted
        consistency = 0.0
        if avg_size > 0:
            cv = size_std / avg_size if avg_size > 0 else 0
            consistency = max(0, min(1, 1 - cv))
        
        # SL/TP usage (from positions if available)
        sl_count = 0
        tp_count = 0
        total_checked = 0
        
        if positions:
            for pos in positions:
                total_checked += 1
                if pos.stop_loss is not None:
                    sl_count += 1
                if pos.take_profit is not None:
                    tp_count += 1
        
        sl_usage = sl_count / total_checked if total_checked > 0 else 0.0
        tp_usage = tp_count / total_checked if total_checked > 0 else 0.0
        
        # Calculate realized risk-reward (avg win / avg loss)
        wins = [d.realized_pnl for d in deals if d.realized_pnl and d.realized_pnl > 0]
        losses = [abs(d.realized_pnl) for d in deals if d.realized_pnl and d.realized_pnl < 0]
        
        avg_win = mean(wins) if wins else 0.0
        avg_loss = mean(losses) if losses else 0.0
        realized_rr = avg_win / avg_loss if avg_loss > 0 else None
        
        # Calculate drawdown from equity curve simulation
        max_dd, avg_dd = self._calculate_drawdowns(deals)
        
        # Calculate overall risk management score (0-100)
        risk_score = self._calculate_risk_score(
            sl_usage=sl_usage,
            tp_usage=tp_usage,
            consistency=consistency,
            realized_rr=realized_rr,
            max_dd=max_dd
        )
        
        return RiskMetrics(
            sl_usage_rate=sl_usage,
            tp_usage_rate=tp_usage,
            avg_risk_reward=None,  # Would need SL/TP distances
            realized_risk_reward=realized_rr,
            avg_position_size=avg_size,
            position_size_std_dev=size_std,
            position_size_consistency=consistency,
            max_drawdown_percent=max_dd,
            avg_drawdown_percent=avg_dd,
            risk_management_score=risk_score,
        )
    
    def _calculate_drawdowns(self, deals: List[CTraderDeal]) -> tuple[float, float]:
        """
        Calculate max and average drawdown from trade history.
        
        Returns:
            Tuple of (max_drawdown_percent, avg_drawdown_percent)
        """
        if not deals:
            return 0.0, 0.0
        
        # Sort deals by execution time
        sorted_deals = sorted(
            [d for d in deals if d.close_position and d.realized_pnl is not None],
            key=lambda d: d.execution_timestamp
        )
        
        if not sorted_deals:
            return 0.0, 0.0
        
        # Build cumulative PnL curve
        cumulative_pnl = 0.0
        peak = 0.0
        drawdowns = []
        
        for deal in sorted_deals:
            cumulative_pnl += deal.realized_pnl or 0.0
            
            if cumulative_pnl > peak:
                peak = cumulative_pnl
            
            if peak > 0:
                current_dd = (peak - cumulative_pnl) / peak * 100
                if current_dd > 0:
                    drawdowns.append(current_dd)
        
        max_dd = max(drawdowns) if drawdowns else 0.0
        avg_dd = mean(drawdowns) if drawdowns else 0.0
        
        return max_dd, avg_dd
    
    def _calculate_risk_score(
        self,
        sl_usage: float,
        tp_usage: float,
        consistency: float,
        realized_rr: Optional[float],
        max_dd: float
    ) -> float:
        """
        Calculate overall risk management score (0-100).
        
        Weights:
        - SL usage: 30%
        - TP usage: 15%
        - Position sizing consistency: 20%
        - Risk-reward: 20%
        - Max drawdown (inverted): 15%
        """
        score = 0.0
        
        # SL usage (30 points max)
        score += sl_usage * 30
        
        # TP usage (15 points max)
        score += tp_usage * 15
        
        # Position sizing consistency (20 points max)
        score += consistency * 20
        
        # Risk-reward (20 points max)
        # 2:1 or better = full points, scales down
        if realized_rr is not None:
            rr_score = min(1.0, realized_rr / 2.0)
            score += rr_score * 20
        
        # Max drawdown (15 points max)
        # <10% DD = full points, >50% = 0 points
        if max_dd < 10:
            dd_score = 1.0
        elif max_dd > 50:
            dd_score = 0.0
        else:
            dd_score = 1.0 - ((max_dd - 10) / 40)
        score += dd_score * 15
        
        return min(100, max(0, score))
