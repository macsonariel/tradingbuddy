"""
Performance Analyzer

Analyzes overall trading performance including win rate, profit factor,
PnL breakdown by symbol and direction, and trading streaks.
"""

from typing import List, Dict, Optional, Tuple
from collections import defaultdict
from statistics import mean

from backend.integrations.ctrader_models import CTraderDeal, TradeType
from backend.analysis.models import PerformanceMetrics


class PerformanceAnalyzer:
    """Analyzes overall trading performance"""
    
    def analyze(self, deals: List[CTraderDeal]) -> PerformanceMetrics:
        """
        Analyze trading performance from deal history.
        
        Args:
            deals: List of closed deals from cTrader
            
        Returns:
            PerformanceMetrics with analysis results
        """
        if not deals:
            return PerformanceMetrics()
        
        # Filter to closing deals with PnL
        closing_deals = [
            d for d in deals 
            if d.close_position and d.realized_pnl is not None
        ]
        
        if not closing_deals:
            return PerformanceMetrics(total_trades=len(deals))
        
        # Basic counts
        wins = [d for d in closing_deals if d.realized_pnl > 0]
        losses = [d for d in closing_deals if d.realized_pnl < 0]
        breakeven = [d for d in closing_deals if d.realized_pnl == 0]
        
        total_trades = len(closing_deals)
        winning_trades = len(wins)
        losing_trades = len(losses)
        breakeven_trades = len(breakeven)
        
        win_rate = winning_trades / total_trades if total_trades > 0 else 0.0
        
        # PnL calculations
        win_pnls = [d.realized_pnl for d in wins]
        loss_pnls = [d.realized_pnl for d in losses]
        
        total_profit = sum(win_pnls) if win_pnls else 0.0
        total_loss = sum(loss_pnls) if loss_pnls else 0.0
        total_pnl = total_profit + total_loss
        
        avg_win = mean(win_pnls) if win_pnls else 0.0
        avg_loss = mean(loss_pnls) if loss_pnls else 0.0
        largest_win = max(win_pnls) if win_pnls else 0.0
        largest_loss = min(loss_pnls) if loss_pnls else 0.0
        
        # Profit factor
        profit_factor = None
        if total_loss < 0:
            profit_factor = total_profit / abs(total_loss)
        
        # Expectancy (expected value per trade)
        expectancy = total_pnl / total_trades if total_trades > 0 else 0.0
        
        # Performance by symbol
        pnl_by_symbol, win_rate_by_symbol, trades_by_symbol = self._analyze_by_symbol(
            closing_deals
        )
        
        # Find best/worst symbols
        best_symbol = None
        worst_symbol = None
        most_traded = None
        
        if pnl_by_symbol:
            best_symbol = max(pnl_by_symbol, key=pnl_by_symbol.get)
            worst_symbol = min(pnl_by_symbol, key=pnl_by_symbol.get)
        if trades_by_symbol:
            most_traded = max(trades_by_symbol, key=trades_by_symbol.get)
        
        # Performance by direction
        pnl_by_direction, wr_by_direction = self._analyze_by_direction(closing_deals)
        
        # Streaks
        current_streak, longest_win, longest_loss = self._analyze_streaks(closing_deals)
        
        return PerformanceMetrics(
            total_trades=total_trades,
            winning_trades=winning_trades,
            losing_trades=losing_trades,
            breakeven_trades=breakeven_trades,
            win_rate=win_rate,
            total_pnl=total_pnl,
            total_profit=total_profit,
            total_loss=total_loss,
            avg_win=avg_win,
            avg_loss=avg_loss,
            largest_win=largest_win,
            largest_loss=largest_loss,
            profit_factor=profit_factor,
            expectancy=expectancy,
            pnl_by_symbol=pnl_by_symbol,
            win_rate_by_symbol=win_rate_by_symbol,
            trades_by_symbol=trades_by_symbol,
            best_symbol=best_symbol,
            worst_symbol=worst_symbol,
            most_traded_symbol=most_traded,
            pnl_by_direction=pnl_by_direction,
            win_rate_by_direction=wr_by_direction,
            current_streak=current_streak,
            longest_win_streak=longest_win,
            longest_loss_streak=longest_loss,
        )
    
    def _analyze_by_symbol(
        self, deals: List[CTraderDeal]
    ) -> Tuple[Dict[str, float], Dict[str, float], Dict[str, int]]:
        """
        Analyze performance breakdown by symbol.
        
        Returns:
            Tuple of (pnl_by_symbol, win_rate_by_symbol, trades_by_symbol)
        """
        pnl: Dict[str, float] = defaultdict(float)
        wins: Dict[str, int] = defaultdict(int)
        total: Dict[str, int] = defaultdict(int)
        
        for deal in deals:
            symbol = deal.symbol_name or f"Symbol_{deal.symbol_id}"
            pnl[symbol] += deal.realized_pnl or 0.0
            total[symbol] += 1
            if deal.realized_pnl and deal.realized_pnl > 0:
                wins[symbol] += 1
        
        win_rate = {
            s: wins.get(s, 0) / total[s] 
            for s in total.keys()
        }
        
        return dict(pnl), win_rate, dict(total)
    
    def _analyze_by_direction(
        self, deals: List[CTraderDeal]
    ) -> Tuple[Dict[str, float], Dict[str, float]]:
        """
        Analyze performance breakdown by trade direction (BUY/SELL).
        
        Returns:
            Tuple of (pnl_by_direction, win_rate_by_direction)
        """
        pnl: Dict[str, float] = {"BUY": 0.0, "SELL": 0.0}
        wins: Dict[str, int] = {"BUY": 0, "SELL": 0}
        total: Dict[str, int] = {"BUY": 0, "SELL": 0}
        
        for deal in deals:
            direction = deal.trade_side.value
            pnl[direction] += deal.realized_pnl or 0.0
            total[direction] += 1
            if deal.realized_pnl and deal.realized_pnl > 0:
                wins[direction] += 1
        
        win_rate = {}
        for direction in ["BUY", "SELL"]:
            if total[direction] > 0:
                win_rate[direction] = wins[direction] / total[direction]
        
        return pnl, win_rate
    
    def _analyze_streaks(
        self, deals: List[CTraderDeal]
    ) -> Tuple[int, int, int]:
        """
        Analyze win/loss streaks.
        
        Returns:
            Tuple of (current_streak, longest_win_streak, longest_loss_streak)
            current_streak is positive for wins, negative for losses
        """
        if not deals:
            return 0, 0, 0
        
        # Sort by execution time
        sorted_deals = sorted(deals, key=lambda d: d.execution_timestamp)
        
        current_streak = 0
        longest_win = 0
        longest_loss = 0
        
        temp_streak = 0
        last_was_win: Optional[bool] = None
        
        for deal in sorted_deals:
            is_win = deal.realized_pnl and deal.realized_pnl > 0
            
            if last_was_win is None:
                temp_streak = 1 if is_win else -1
            elif is_win == last_was_win:
                temp_streak = temp_streak + 1 if is_win else temp_streak - 1
            else:
                # Streak broken
                temp_streak = 1 if is_win else -1
            
            if temp_streak > 0:
                longest_win = max(longest_win, temp_streak)
            else:
                longest_loss = max(longest_loss, abs(temp_streak))
            
            last_was_win = is_win
            current_streak = temp_streak
        
        return current_streak, longest_win, longest_loss
