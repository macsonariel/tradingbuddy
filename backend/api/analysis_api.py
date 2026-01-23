"""
Analysis API

FastAPI router for trader behavior analysis endpoints.
Provides access to analysis reports, summaries, and recommendations.
"""

from datetime import datetime, timedelta
from typing import Optional, List

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from backend.analysis.analyzer import TraderAnalyzer
from backend.analysis.models import BehaviorReport, BehaviorReportSummary, CourseRecommendation
from backend.analysis.badges import BadgeEvaluator, BadgeCheckResult, BadgeSummary, EarnedBadge
from backend.integrations.ctrader_service import get_ctrader_service, has_tokens


router = APIRouter(prefix="/api/analysis", tags=["Analysis"])

# Global analyzer instance
_analyzer: Optional[TraderAnalyzer] = None


def get_analyzer() -> TraderAnalyzer:
    """Get or create the analyzer instance."""
    global _analyzer
    if _analyzer is None:
        _analyzer = TraderAnalyzer()
    return _analyzer


# =============================================================================
# Response Models
# =============================================================================

class AnalysisStatusResponse(BaseModel):
    """Status check response"""
    available: bool
    has_ctrader_connection: bool
    message: str


class HeatmapData(BaseModel):
    """Data for trading hours heatmap"""
    trades_by_hour: dict
    win_rate_by_hour: dict
    pnl_by_hour: dict


# =============================================================================
# Endpoints
# =============================================================================

@router.get("/status")
async def get_analysis_status() -> AnalysisStatusResponse:
    """
    Check if analysis is available.
    
    Returns whether cTrader is connected and analysis can be performed.
    """
    ctrader_connected = has_tokens()
    
    if not ctrader_connected:
        return AnalysisStatusResponse(
            available=False,
            has_ctrader_connection=False,
            message="Connect your cTrader account to enable trading analysis",
        )
    
    return AnalysisStatusResponse(
        available=True,
        has_ctrader_connection=True,
        message="Analysis ready",
    )


@router.get("/report/{account_id}")
async def get_analysis_report(
    account_id: int,
    days: int = Query(365, ge=1, le=3650, description="Days of history to analyze"),
    max_deals: int = Query(1000, ge=10, le=10000, description="Maximum deals to fetch"),
) -> BehaviorReport:
    """
    Generate a full behavior analysis report.
    
    Analyzes trading history and returns comprehensive metrics,
    weaknesses, and recommendations.
    """
    try:
        # Get cTrader service
        service = get_ctrader_service()
        
        if not has_tokens():
            raise HTTPException(
                status_code=401,
                detail="cTrader not connected. Please connect your account first.",
            )
        
        # Ensure connected
        if not service._connected:
            await service.connect()
        
        # Fetch trade history
        from_date = datetime.utcnow() - timedelta(days=days)
        deals = await service.get_deal_history(
            account_id=account_id,
            from_timestamp=from_date,
            max_rows=max_deals,
        )
        
        # Fetch positions for SL/TP analysis
        try:
            pos_data = await service.get_positions_and_orders(account_id)
            positions = pos_data.get("positions", [])
        except Exception:
            positions = []
        
        # Run analysis
        analyzer = get_analyzer()
        report = analyzer.analyze(
            account_id=account_id,
            deals=deals,
            positions=positions,
        )
        
        return report
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Analysis failed: {str(e)}",
        )


@router.get("/summary/{account_id}")
async def get_analysis_summary(
    account_id: int,
    days: int = Query(30, ge=1, le=365, description="Days of history to analyze"),
) -> BehaviorReportSummary:
    """
    Get a quick summary of trading performance.
    
    Returns key metrics without full analysis details.
    """
    try:
        # Get full report and extract summary
        report = await get_analysis_report(account_id=account_id, days=days, max_deals=500)
        
        analyzer = get_analyzer()
        return analyzer.get_summary(report)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Summary generation failed: {str(e)}",
        )


@router.get("/recommendations/{account_id}")
async def get_recommendations(
    account_id: int,
    max_results: int = Query(5, ge=1, le=10),
) -> List[CourseRecommendation]:
    """
    Get course recommendations based on trading weaknesses.
    
    Returns prioritized list of courses to improve trading performance.
    """
    try:
        # Get full report and extract recommendations
        report = await get_analysis_report(account_id=account_id, days=90, max_deals=500)
        
        return report.recommended_courses[:max_results]
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Recommendation generation failed: {str(e)}",
        )


@router.get("/heatmap/{account_id}")
async def get_heatmap_data(
    account_id: int,
    days: int = Query(90, ge=1, le=365),
) -> HeatmapData:
    """
    Get data for trading hours heatmap visualization.
    
    Returns trade counts, win rates, and PnL by hour.
    """
    try:
        report = await get_analysis_report(account_id=account_id, days=days, max_deals=1000)
        
        return HeatmapData(
            trades_by_hour=report.timing.trades_by_hour,
            win_rate_by_hour=report.timing.win_rate_by_hour,
            pnl_by_hour=report.timing.pnl_by_hour,
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Heatmap data generation failed: {str(e)}",
        )


# =============================================================================
# Demo/Test Endpoint (for development without cTrader connection)
# =============================================================================

@router.get("/demo")
async def get_demo_report() -> BehaviorReport:
    """
    Get a demo analysis report with sample data.
    
    Useful for UI development when cTrader is not connected.
    """
    from backend.analysis.models import (
        TimingMetrics,
        RiskMetrics,
        FrequencyMetrics,
        PerformanceMetrics,
        TraderArchetype,
        Weakness,
        WeaknessSeverity,
        CourseRecommendation,
        ImprovementGoal,
    )
    
    return BehaviorReport(
        account_id=12345,
        generated_at=datetime.utcnow(),
        period_start=datetime.utcnow() - timedelta(days=90),
        period_end=datetime.utcnow(),
        total_trades=156,
        total_pnl=2450.75,
        timing=TimingMetrics(
            session_distribution={"asian": 0.15, "london": 0.45, "new_york": 0.40},
            best_performing_hour=14,
            worst_performing_hour=8,
            trades_by_hour={h: 5 + (h % 8) for h in range(24)},
            trades_by_day_of_week={
                "Monday": 28, "Tuesday": 32, "Wednesday": 35,
                "Thursday": 30, "Friday": 25, "Saturday": 3, "Sunday": 3
            },
            win_rate_by_hour={h: 0.4 + (0.02 * (h % 10)) for h in range(24)},
            pnl_by_hour={h: (50 - h * 2) + (h % 5) * 10 for h in range(24)},
            best_performing_day="Wednesday",
            worst_performing_day="Friday",
        ),
        risk=RiskMetrics(
            sl_usage_rate=0.65,
            tp_usage_rate=0.45,
            avg_risk_reward=1.5,
            realized_risk_reward=1.35,
            avg_position_size=0.1,
            position_size_std_dev=0.03,
            position_size_consistency=0.7,
            max_drawdown_percent=18.5,
            avg_drawdown_percent=8.2,
            risk_management_score=68.0,
        ),
        frequency=FrequencyMetrics(
            total_trades=156,
            avg_trades_per_day=2.5,
            avg_trades_per_week=12.5,
            max_trades_in_day=8,
            avg_hold_duration_minutes=185.0,
            min_hold_duration_minutes=5.0,
            max_hold_duration_minutes=1440.0,
            overtrading_score=0.15,
            overtrading_days=3,
            revenge_trading_instances=4,
            revenge_trading_score=0.08,
            avg_days_between_trades=0.4,
            longest_break_days=5,
        ),
        performance=PerformanceMetrics(
            total_trades=156,
            winning_trades=89,
            losing_trades=62,
            breakeven_trades=5,
            win_rate=0.57,
            total_pnl=2450.75,
            total_profit=5230.50,
            total_loss=-2779.75,
            avg_win=58.77,
            avg_loss=-44.83,
            largest_win=320.00,
            largest_loss=-185.00,
            profit_factor=1.88,
            expectancy=15.71,
            pnl_by_symbol={"EURUSD": 980.50, "GBPUSD": 720.25, "XAUUSD": 450.00, "USDJPY": 300.00},
            win_rate_by_symbol={"EURUSD": 0.62, "GBPUSD": 0.55, "XAUUSD": 0.48, "USDJPY": 0.58},
            trades_by_symbol={"EURUSD": 45, "GBPUSD": 38, "XAUUSD": 42, "USDJPY": 31},
            best_symbol="EURUSD",
            worst_symbol="XAUUSD",
            most_traded_symbol="EURUSD",
            pnl_by_direction={"BUY": 1650.50, "SELL": 800.25},
            win_rate_by_direction={"BUY": 0.60, "SELL": 0.52},
            current_streak=3,
            longest_win_streak=7,
            longest_loss_streak=4,
        ),
        archetype=TraderArchetype.DAY_TRADER,
        archetype_confidence=0.78,
        archetype_description="You're a Day Trader - closing all positions within the same trading day. You avoid overnight risk and capture intraday price movements.",
        weaknesses=[
            Weakness(
                id="low_sl_usage",
                name="Poor Stop Loss Discipline",
                severity=WeaknessSeverity.HIGH,
                description="Only 65% of your trades use stop losses. Trading without stop losses exposes you to unlimited downside risk.",
                recommendation="Always set a stop loss before entering a trade. Define your maximum acceptable loss per trade.",
                metric_value=0.65,
                threshold=0.5,
                related_course_ids=["placeholder-risk-management-101", "placeholder-position-sizing"],
            ),
            Weakness(
                id="no_tp_usage",
                name="Missing Take Profit Targets",
                severity=WeaknessSeverity.MEDIUM,
                description="Only 45% of your trades have take profit targets. Without exit plans, you may leave money on the table.",
                recommendation="Set take profit levels based on your analysis. Consider using trailing stops for trending markets.",
                metric_value=0.45,
                threshold=0.3,
                related_course_ids=["placeholder-trade-management", "placeholder-exit-strategies"],
            ),
        ],
        recommended_courses=[
            CourseRecommendation(
                course_id="placeholder-risk-management-101",
                course_title="Risk Management Fundamentals",
                reason="Addresses: Poor Stop Loss Discipline",
                priority=1,
                related_weaknesses=["low_sl_usage"],
                estimated_duration_minutes=45,
                url=None,
            ),
            CourseRecommendation(
                course_id="placeholder-trade-management",
                course_title="Active Trade Management",
                reason="Addresses: Missing Take Profit Targets",
                priority=2,
                related_weaknesses=["no_tp_usage"],
                estimated_duration_minutes=50,
                url=None,
            ),
        ],
        improvement_goals=[
            ImprovementGoal(
                id="improve_sl_usage",
                title="Improve Stop Loss Discipline",
                description="Use stop losses on at least 80% of your trades",
                target_metric="sl_usage_rate",
                current_value=0.65,
                target_value=0.8,
                timeframe_days=30,
            ),
        ],
        overall_score=72.5,
    )


# =============================================================================
# Badge Endpoints
# =============================================================================

# Global badge evaluator instance
_badge_evaluator: Optional[BadgeEvaluator] = None


def get_badge_evaluator() -> BadgeEvaluator:
    """Get or create the badge evaluator instance."""
    global _badge_evaluator
    if _badge_evaluator is None:
        _badge_evaluator = BadgeEvaluator()
    return _badge_evaluator


@router.get("/badges/{account_id}")
async def get_badges(
    account_id: int,
    days: int = Query(365, ge=1, le=3650, description="Days of history to analyze"),
) -> BadgeCheckResult:
    """
    Evaluate badges based on trading analysis.
    
    Returns newly earned badges and progress toward others.
    """
    try:
        # Get analysis report
        report = await get_analysis_report(account_id=account_id, days=days, max_deals=1000)
        
        # Evaluate badges
        evaluator = get_badge_evaluator()
        
        # TODO: Fetch already earned badges from Firestore
        # For now, assume no badges earned
        already_earned: set = set()
        
        # TODO: Fetch courses completed from Firestore
        courses_completed = 0
        
        result = evaluator.evaluate(
            report=report,
            already_earned=already_earned,
            courses_completed=courses_completed
        )
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Badge evaluation failed: {str(e)}",
        )


@router.get("/badges/demo")
async def get_demo_badges() -> BadgeCheckResult:
    """
    Get demo badges for UI development.
    
    Returns sample earned badges and progress.
    """
    evaluator = get_badge_evaluator()
    return evaluator.get_demo_badges()

