"""
Frequency Analyzer

Analyzes trading frequency patterns including trades per day,
overtrading detection, and revenge trading identification.
"""

from typing import List, Dict, Tuple
from datetime import datetime, timedelta
from collections import defaultdict
from statistics import mean

from backend.integrations.ctrader_models import CTraderDeal
from backend.analysis.models import FrequencyMetrics


class FrequencyAnalyzer:
    """Analyzes trading frequency and patterns"""
    
    # Thresholds for overtrading detection
    OVERTRADING_THRESHOLD = 10  # Trades per day considered overtrading
    REVENGE_TRADE_WINDOW_MINUTES = 15  # Window to detect revenge trades
    REVENGE_TRADE_LOSS_THRESHOLD = 0  # Minimum loss to trigger revenge detection
    
    def analyze(self, deals: List[CTraderDeal]) -> FrequencyMetrics:
        """
        Analyze trading frequency patterns.
        
        Args:
            deals: List of deals from cTrader
            
        Returns:
            FrequencyMetrics with analysis results
        """
        if not deals:
            return FrequencyMetrics()
        
        # Filter to closing deals only
        closing_deals = [d for d in deals if d.close_position]
        
        if not closing_deals:
            return FrequencyMetrics(total_trades=len(deals))
        
        # Sort by execution time
        sorted_deals = sorted(closing_deals, key=lambda d: d.execution_timestamp)
        
        # Calculate trades per day
        trades_by_date = self._count_trades_by_date(sorted_deals)
        
        # Calculate trading days span
        first_trade = sorted_deals[0].execution_timestamp
        last_trade = sorted_deals[-1].execution_timestamp
        date_span = (last_trade - first_trade).days + 1
        trading_days = len(trades_by_date)
        
        # Trades per day metrics
        trade_counts = list(trades_by_date.values())
        avg_trades_per_day = mean(trade_counts) if trade_counts else 0.0
        max_trades_in_day = max(trade_counts) if trade_counts else 0
        avg_trades_per_week = avg_trades_per_day * 5  # Assuming 5 trading days
        
        # Hold duration analysis
        avg_hold, min_hold, max_hold = self._analyze_hold_duration(deals)
        
        # Overtrading detection
        overtrading_score, overtrading_days = self._detect_overtrading(trades_by_date)
        
        # Revenge trading detection
        revenge_instances, revenge_score = self._detect_revenge_trading(sorted_deals)
        
        # Trading gaps analysis
        avg_gap, longest_gap = self._analyze_trading_gaps(trades_by_date, date_span)
        
        return FrequencyMetrics(
            total_trades=len(closing_deals),
            avg_trades_per_day=avg_trades_per_day,
            avg_trades_per_week=avg_trades_per_week,
            max_trades_in_day=max_trades_in_day,
            avg_hold_duration_minutes=avg_hold,
            min_hold_duration_minutes=min_hold,
            max_hold_duration_minutes=max_hold,
            overtrading_score=overtrading_score,
            overtrading_days=overtrading_days,
            revenge_trading_instances=revenge_instances,
            revenge_trading_score=revenge_score,
            avg_days_between_trades=avg_gap,
            longest_break_days=longest_gap,
        )
    
    def _count_trades_by_date(self, deals: List[CTraderDeal]) -> Dict[str, int]:
        """Count trades per calendar date."""
        trades_by_date: Dict[str, int] = defaultdict(int)
        for deal in deals:
            date_key = deal.execution_timestamp.strftime("%Y-%m-%d")
            trades_by_date[date_key] += 1
        return dict(trades_by_date)
    
    def _analyze_hold_duration(
        self, deals: List[CTraderDeal]
    ) -> Tuple[float, float, float]:
        """
        Analyze position hold durations.
        
        Note: This requires matching entry and exit deals by position_id.
        
        Returns:
            Tuple of (avg_minutes, min_minutes, max_minutes)
        """
        # Group deals by position_id
        positions: Dict[int, List[CTraderDeal]] = defaultdict(list)
        for deal in deals:
            positions[deal.position_id].append(deal)
        
        durations = []
        for pos_id, pos_deals in positions.items():
            if len(pos_deals) >= 2:
                # Sort by timestamp
                pos_deals.sort(key=lambda d: d.execution_timestamp)
                entry = pos_deals[0]
                exit_deal = pos_deals[-1]
                
                duration = (exit_deal.execution_timestamp - entry.execution_timestamp)
                duration_minutes = duration.total_seconds() / 60
                durations.append(duration_minutes)
        
        if not durations:
            return 0.0, 0.0, 0.0
        
        return mean(durations), min(durations), max(durations)
    
    def _detect_overtrading(
        self, trades_by_date: Dict[str, int]
    ) -> Tuple[float, int]:
        """
        Detect overtrading patterns.
        
        Returns:
            Tuple of (overtrading_score 0-1, number_of_overtrading_days)
        """
        if not trades_by_date:
            return 0.0, 0
        
        overtrading_days = sum(
            1 for count in trades_by_date.values() 
            if count >= self.OVERTRADING_THRESHOLD
        )
        
        total_days = len(trades_by_date)
        overtrading_score = overtrading_days / total_days if total_days > 0 else 0.0
        
        return overtrading_score, overtrading_days
    
    def _detect_revenge_trading(
        self, sorted_deals: List[CTraderDeal]
    ) -> Tuple[int, float]:
        """
        Detect revenge trading patterns.
        
        A revenge trade is detected when:
        1. A losing trade occurs
        2. Another trade is opened within REVENGE_TRADE_WINDOW_MINUTES
        
        Returns:
            Tuple of (number_of_instances, revenge_trading_score 0-1)
        """
        if len(sorted_deals) < 2:
            return 0, 0.0
        
        revenge_instances = 0
        potential_triggers = 0
        
        for i in range(len(sorted_deals) - 1):
            current_deal = sorted_deals[i]
            next_deal = sorted_deals[i + 1]
            
            # Check if current deal was a loss
            if (current_deal.realized_pnl is not None and 
                current_deal.realized_pnl < self.REVENGE_TRADE_LOSS_THRESHOLD):
                
                potential_triggers += 1
                
                # Check if next trade was within the revenge window
                time_diff = next_deal.execution_timestamp - current_deal.execution_timestamp
                if time_diff.total_seconds() / 60 <= self.REVENGE_TRADE_WINDOW_MINUTES:
                    revenge_instances += 1
        
        # Score is ratio of revenge trades to potential triggers
        revenge_score = (
            revenge_instances / potential_triggers 
            if potential_triggers > 0 else 0.0
        )
        
        return revenge_instances, revenge_score
    
    def _analyze_trading_gaps(
        self, trades_by_date: Dict[str, int], date_span: int
    ) -> Tuple[float, int]:
        """
        Analyze gaps between trading days.
        
        Returns:
            Tuple of (avg_days_between_trades, longest_break_days)
        """
        if len(trades_by_date) < 2:
            return 0.0, 0
        
        # Parse dates and sort
        dates = sorted([datetime.strptime(d, "%Y-%m-%d") for d in trades_by_date.keys()])
        
        gaps = []
        for i in range(1, len(dates)):
            gap = (dates[i] - dates[i-1]).days - 1  # -1 because consecutive days have gap 0
            if gap > 0:
                gaps.append(gap)
        
        avg_gap = mean(gaps) if gaps else 0.0
        longest_gap = max(gaps) if gaps else 0
        
        return avg_gap, longest_gap
