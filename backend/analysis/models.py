"""
Trader Behavior Analysis Models

Pydantic models for all analysis data structures.
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict
from datetime import datetime
from enum import Enum


# =============================================================================
# ENUMS
# =============================================================================

class TraderArchetype(str, Enum):
    """Classification of trader based on behavior patterns"""
    SCALPER = "scalper"
    DAY_TRADER = "day_trader"
    SWING_TRADER = "swing_trader"
    POSITION_TRADER = "position_trader"
    MIXED = "mixed"


class WeaknessSeverity(str, Enum):
    """Severity level of identified weakness"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class TradingSession(str, Enum):
    """Major trading sessions"""
    ASIAN = "asian"       # 00:00-08:00 UTC
    LONDON = "london"     # 08:00-16:00 UTC
    NEW_YORK = "new_york" # 13:00-21:00 UTC
    OVERLAP = "overlap"   # 13:00-16:00 UTC (London/NY overlap)


# =============================================================================
# METRIC MODELS
# =============================================================================

class TimingMetrics(BaseModel):
    """Analysis of when trades are placed and their performance by time"""
    
    # Session distribution (% of trades in each session)
    session_distribution: Dict[str, float] = Field(
        default_factory=dict,
        description="Percentage of trades in each session (asian/london/new_york)"
    )
    
    # Performance by time
    best_performing_hour: Optional[int] = Field(
        None, ge=0, le=23,
        description="Hour (UTC) with highest win rate"
    )
    worst_performing_hour: Optional[int] = Field(
        None, ge=0, le=23,
        description="Hour (UTC) with lowest win rate"
    )
    
    # Trade distribution
    trades_by_hour: Dict[int, int] = Field(
        default_factory=dict,
        description="Number of trades placed in each hour (0-23)"
    )
    trades_by_day_of_week: Dict[str, int] = Field(
        default_factory=dict,
        description="Number of trades by day (Monday-Sunday)"
    )
    
    # Win rate by time
    win_rate_by_hour: Dict[int, float] = Field(
        default_factory=dict,
        description="Win rate for each hour (0-23)"
    )
    pnl_by_hour: Dict[int, float] = Field(
        default_factory=dict,
        description="Total PnL for each hour (0-23)"
    )
    
    # Best/worst days
    best_performing_day: Optional[str] = None
    worst_performing_day: Optional[str] = None
    
    # Session performance
    win_rate_by_session: Dict[str, float] = Field(
        default_factory=dict,
        description="Win rate for each trading session"
    )


class RiskMetrics(BaseModel):
    """Analysis of risk management practices"""
    
    # Stop Loss / Take Profit usage
    sl_usage_rate: float = Field(
        0.0, ge=0, le=1,
        description="Percentage of trades with stop loss (0-1)"
    )
    tp_usage_rate: float = Field(
        0.0, ge=0, le=1,
        description="Percentage of trades with take profit (0-1)"
    )
    
    # Risk-Reward analysis
    avg_risk_reward: Optional[float] = Field(
        None,
        description="Average risk-reward ratio (TP distance / SL distance)"
    )
    realized_risk_reward: Optional[float] = Field(
        None,
        description="Realized R:R (avg win / avg loss)"
    )
    
    # Position sizing
    avg_position_size: float = Field(
        0.0, ge=0,
        description="Average position size in lots"
    )
    position_size_std_dev: float = Field(
        0.0, ge=0,
        description="Standard deviation of position sizes"
    )
    position_size_consistency: float = Field(
        0.0, ge=0, le=1,
        description="Consistency score (1 = always same size, 0 = highly varied)"
    )
    
    # Drawdown
    max_drawdown_percent: float = Field(
        0.0, ge=0,
        description="Maximum drawdown as percentage"
    )
    avg_drawdown_percent: float = Field(
        0.0, ge=0,
        description="Average drawdown as percentage"
    )
    
    # Risk score (composite)
    risk_management_score: float = Field(
        0.0, ge=0, le=100,
        description="Overall risk management score (0-100)"
    )


class FrequencyMetrics(BaseModel):
    """Analysis of trading frequency and patterns"""
    
    # Trade counts
    total_trades: int = Field(0, ge=0)
    avg_trades_per_day: float = Field(0.0, ge=0)
    avg_trades_per_week: float = Field(0.0, ge=0)
    max_trades_in_day: int = Field(0, ge=0)
    
    # Hold duration
    avg_hold_duration_minutes: float = Field(
        0.0, ge=0,
        description="Average time a position is held"
    )
    min_hold_duration_minutes: float = Field(0.0, ge=0)
    max_hold_duration_minutes: float = Field(0.0, ge=0)
    
    # Overtrading detection
    overtrading_score: float = Field(
        0.0, ge=0, le=1,
        description="Score indicating likelihood of overtrading (0-1)"
    )
    overtrading_days: int = Field(
        0, ge=0,
        description="Number of days with excessive trades"
    )
    
    # Revenge trading
    revenge_trading_instances: int = Field(
        0, ge=0,
        description="Number of rapid trades after losses"
    )
    revenge_trading_score: float = Field(
        0.0, ge=0, le=1,
        description="Score indicating revenge trading tendency (0-1)"
    )
    
    # Trading gaps
    avg_days_between_trades: float = Field(0.0, ge=0)
    longest_break_days: int = Field(0, ge=0)
    
    # Computed property for overtrading detection
    @property
    def overtrading_detected(self) -> bool:
        """Returns True if overtrading score exceeds threshold."""
        return self.overtrading_score > 0.6


class PerformanceMetrics(BaseModel):
    """Analysis of overall trading performance"""
    
    # Win/Loss stats
    total_trades: int = Field(0, ge=0)
    winning_trades: int = Field(0, ge=0)
    losing_trades: int = Field(0, ge=0)
    breakeven_trades: int = Field(0, ge=0)
    win_rate: float = Field(0.0, ge=0, le=1)
    
    # PnL stats
    total_pnl: float = 0.0
    total_profit: float = Field(0.0, ge=0)
    total_loss: float = Field(0.0, le=0)
    avg_win: float = Field(0.0, ge=0)
    avg_loss: float = Field(0.0, le=0)
    largest_win: float = Field(0.0, ge=0)
    largest_loss: float = Field(0.0, le=0)
    
    # Ratios
    profit_factor: Optional[float] = Field(
        None, ge=0,
        description="Total profit / Total loss (absolute)"
    )
    expectancy: float = Field(
        0.0,
        description="Expected value per trade"
    )
    
    # Performance by symbol
    pnl_by_symbol: Dict[str, float] = Field(
        default_factory=dict,
        description="Total PnL for each traded symbol"
    )
    win_rate_by_symbol: Dict[str, float] = Field(
        default_factory=dict,
        description="Win rate for each traded symbol"
    )
    trades_by_symbol: Dict[str, int] = Field(
        default_factory=dict,
        description="Number of trades per symbol"
    )
    
    # Best/worst symbols
    best_symbol: Optional[str] = None
    worst_symbol: Optional[str] = None
    most_traded_symbol: Optional[str] = None
    
    # Performance by direction
    pnl_by_direction: Dict[str, float] = Field(
        default_factory=dict,
        description="PnL for BUY vs SELL trades"
    )
    win_rate_by_direction: Dict[str, float] = Field(
        default_factory=dict,
        description="Win rate for BUY vs SELL trades"
    )
    
    # Streaks
    current_streak: int = Field(0, description="Current win/loss streak (positive=wins)")
    longest_win_streak: int = Field(0, ge=0)
    longest_loss_streak: int = Field(0, ge=0)


# =============================================================================
# RECOMMENDATION MODELS
# =============================================================================

class Weakness(BaseModel):
    """An identified weakness in trader behavior"""
    
    id: str = Field(..., description="Unique identifier for the weakness")
    name: str = Field(..., description="Human-readable name")
    severity: WeaknessSeverity = Field(WeaknessSeverity.MEDIUM)
    description: str = Field(..., description="Explanation of the weakness")
    recommendation: str = Field(..., description="Suggested improvement action")
    metric_value: Optional[float] = Field(
        None,
        description="The actual metric value that triggered this weakness"
    )
    threshold: Optional[float] = Field(
        None,
        description="The threshold that was crossed"
    )
    related_course_ids: List[str] = Field(
        default_factory=list,
        description="Course IDs from Learning Hub that address this weakness"
    )


class CourseRecommendation(BaseModel):
    """A recommended course from the Learning Hub"""
    
    course_id: str = Field(..., description="Course ID (placeholder until courses populated)")
    course_title: str = Field(..., description="Display title")
    reason: str = Field(..., description="Why this course is recommended")
    priority: int = Field(1, ge=1, le=5, description="Priority (1=highest)")
    related_weaknesses: List[str] = Field(
        default_factory=list,
        description="Weakness IDs this course addresses"
    )
    estimated_duration_minutes: Optional[int] = None
    url: Optional[str] = Field(
        None,
        description="URL to the course (when available)"
    )


class ImprovementGoal(BaseModel):
    """A suggested improvement goal for the trader"""
    
    id: str
    title: str
    description: str
    target_metric: str
    current_value: float
    target_value: float
    timeframe_days: int = Field(30, description="Suggested timeframe to achieve goal")


# =============================================================================
# MAIN REPORT MODEL
# =============================================================================

class BehaviorReport(BaseModel):
    """Complete trader behavior analysis report"""
    
    # Metadata
    account_id: int
    generated_at: datetime = Field(default_factory=datetime.utcnow)
    period_start: datetime
    period_end: datetime
    
    # Trade summary
    total_trades: int = 0
    total_pnl: float = 0.0
    
    # Metrics
    timing: TimingMetrics = Field(default_factory=TimingMetrics)
    risk: RiskMetrics = Field(default_factory=RiskMetrics)
    frequency: FrequencyMetrics = Field(default_factory=FrequencyMetrics)
    performance: PerformanceMetrics = Field(default_factory=PerformanceMetrics)
    
    # Classification
    archetype: TraderArchetype = TraderArchetype.MIXED
    archetype_confidence: float = Field(0.0, ge=0, le=1)
    archetype_description: str = ""
    
    # Recommendations
    weaknesses: List[Weakness] = Field(default_factory=list)
    recommended_courses: List[CourseRecommendation] = Field(default_factory=list)
    improvement_goals: List[ImprovementGoal] = Field(default_factory=list)
    
    # Scores
    overall_score: float = Field(
        0.0, ge=0, le=100,
        description="Overall trader score (0-100)"
    )
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class BehaviorReportSummary(BaseModel):
    """Condensed summary for quick overview"""
    
    account_id: int
    generated_at: datetime
    total_trades: int
    win_rate: float
    total_pnl: float
    risk_score: float
    archetype: TraderArchetype
    top_weakness: Optional[str] = None
    top_recommendation: Optional[str] = None
