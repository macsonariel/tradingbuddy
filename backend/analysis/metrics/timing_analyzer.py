"""
Timing Analyzer

Analyzes when trades are placed and their performance by time of day,
day of week, and trading session.
"""

from typing import List, Dict, Optional
from datetime import datetime, timedelta
from collections import defaultdict

from backend.integrations.ctrader_models import CTraderDeal, TradeType
from backend.analysis.models import TimingMetrics, TradingSession


class TimingAnalyzer:
    """Analyzes trading timing patterns"""
    
    # Trading session hours (UTC)
    SESSION_HOURS = {
        TradingSession.ASIAN: (0, 8),      # 00:00-08:00 UTC
        TradingSession.LONDON: (8, 16),    # 08:00-16:00 UTC
        TradingSession.NEW_YORK: (13, 21), # 13:00-21:00 UTC
    }
    
    DAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    
    def analyze(self, deals: List[CTraderDeal]) -> TimingMetrics:
        """
        Analyze timing patterns from trade history.
        
        Args:
            deals: List of closed deals from cTrader
            
        Returns:
            TimingMetrics with analysis results
        """
        if not deals:
            return TimingMetrics()
        
        # Initialize counters
        trades_by_hour: Dict[int, int] = defaultdict(int)
        trades_by_day: Dict[str, int] = defaultdict(int)
        wins_by_hour: Dict[int, int] = defaultdict(int)
        losses_by_hour: Dict[int, int] = defaultdict(int)
        pnl_by_hour: Dict[int, float] = defaultdict(float)
        pnl_by_day: Dict[str, float] = defaultdict(float)
        wins_by_day: Dict[str, int] = defaultdict(int)
        losses_by_day: Dict[str, int] = defaultdict(int)
        session_trades: Dict[str, int] = defaultdict(int)
        
        # Process each deal
        for deal in deals:
            if not deal.close_position:
                # Skip entry deals, only analyze exits
                continue
            
            hour = deal.execution_timestamp.hour
            day_name = self.DAY_NAMES[deal.execution_timestamp.weekday()]
            
            # Count trades by hour and day
            trades_by_hour[hour] += 1
            trades_by_day[day_name] += 1
            
            # Track PnL
            pnl = deal.realized_pnl or 0.0
            pnl_by_hour[hour] += pnl
            pnl_by_day[day_name] += pnl
            
            # Track wins/losses
            if pnl > 0:
                wins_by_hour[hour] += 1
                wins_by_day[day_name] += 1
            elif pnl < 0:
                losses_by_hour[hour] += 1
                losses_by_day[day_name] += 1
            
            # Classify by session
            for session, (start, end) in self.SESSION_HOURS.items():
                if start <= hour < end:
                    session_trades[session.value] += 1
        
        # Calculate win rates by hour
        win_rate_by_hour: Dict[int, float] = {}
        for hour in range(24):
            total = trades_by_hour.get(hour, 0)
            if total > 0:
                win_rate_by_hour[hour] = wins_by_hour.get(hour, 0) / total
        
        # Find best/worst performing hours
        best_hour = None
        worst_hour = None
        if win_rate_by_hour:
            # Only consider hours with at least 5 trades for statistical significance
            significant_hours = {h: r for h, r in win_rate_by_hour.items() 
                               if trades_by_hour.get(h, 0) >= 5}
            if significant_hours:
                best_hour = max(significant_hours, key=significant_hours.get)
                worst_hour = min(significant_hours, key=significant_hours.get)
        
        # Calculate win rates by day
        win_rate_by_day: Dict[str, float] = {}
        for day in self.DAY_NAMES:
            total = trades_by_day.get(day, 0)
            if total > 0:
                win_rate_by_day[day] = wins_by_day.get(day, 0) / total
        
        # Find best/worst days
        best_day = None
        worst_day = None
        if win_rate_by_day:
            significant_days = {d: r for d, r in win_rate_by_day.items()
                               if trades_by_day.get(d, 0) >= 3}
            if significant_days:
                best_day = max(significant_days, key=significant_days.get)
                worst_day = min(significant_days, key=significant_days.get)
        
        # Calculate session distribution
        total_session_trades = sum(session_trades.values())
        session_distribution = {}
        if total_session_trades > 0:
            for session in TradingSession:
                count = session_trades.get(session.value, 0)
                session_distribution[session.value] = count / total_session_trades
        
        return TimingMetrics(
            session_distribution=session_distribution,
            best_performing_hour=best_hour,
            worst_performing_hour=worst_hour,
            trades_by_hour=dict(trades_by_hour),
            trades_by_day_of_week=dict(trades_by_day),
            win_rate_by_hour=win_rate_by_hour,
            pnl_by_hour=dict(pnl_by_hour),
            best_performing_day=best_day,
            worst_performing_day=worst_day,
        )
    
    def get_session_for_hour(self, hour: int) -> Optional[TradingSession]:
        """Get the trading session for a given hour (UTC)."""
        for session, (start, end) in self.SESSION_HOURS.items():
            if start <= hour < end:
                return session
        return None
