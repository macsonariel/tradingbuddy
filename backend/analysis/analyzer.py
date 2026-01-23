"""
Trader Analyzer

Main orchestrator that runs all analysis components and generates
a complete behavior report.
"""

from typing import List, Optional
from datetime import datetime, timedelta

from backend.integrations.ctrader_models import CTraderDeal, CTraderPosition
from backend.analysis.models import (
    BehaviorReport,
    BehaviorReportSummary,
    ImprovementGoal,
)
from backend.analysis.metrics import (
    TimingAnalyzer,
    RiskAnalyzer,
    FrequencyAnalyzer,
    PerformanceAnalyzer,
)
from backend.analysis.recommendations import (
    WeaknessDetector,
    CourseRecommender,
    ArchetypeClassifier,
)


class TraderAnalyzer:
    """
    Main analyzer that orchestrates all analysis components
    and generates comprehensive behavior reports.
    """
    
    def __init__(self):
        # Metric analyzers
        self.timing_analyzer = TimingAnalyzer()
        self.risk_analyzer = RiskAnalyzer()
        self.frequency_analyzer = FrequencyAnalyzer()
        self.performance_analyzer = PerformanceAnalyzer()
        
        # Recommendation components
        self.weakness_detector = WeaknessDetector()
        self.course_recommender = CourseRecommender()
        self.archetype_classifier = ArchetypeClassifier()
    
    def analyze(
        self,
        account_id: int,
        deals: List[CTraderDeal],
        positions: Optional[List[CTraderPosition]] = None,
        user_completed_courses: Optional[List[str]] = None,
    ) -> BehaviorReport:
        """
        Generate a complete behavior analysis report.
        
        Args:
            account_id: cTrader account ID
            deals: List of historical deals
            positions: Optional list of positions (for SL/TP analysis)
            user_completed_courses: Optional list of completed course IDs
            
        Returns:
            Complete BehaviorReport
        """
        # Determine analysis period
        if deals:
            sorted_deals = sorted(deals, key=lambda d: d.execution_timestamp)
            period_start = sorted_deals[0].execution_timestamp
            period_end = sorted_deals[-1].execution_timestamp
        else:
            period_end = datetime.utcnow()
            period_start = period_end - timedelta(days=30)
        
        # Run all metric analyzers
        timing_metrics = self.timing_analyzer.analyze(deals)
        risk_metrics = self.risk_analyzer.analyze(deals, positions)
        frequency_metrics = self.frequency_analyzer.analyze(deals)
        performance_metrics = self.performance_analyzer.analyze(deals)
        
        # Detect weaknesses
        weaknesses = self.weakness_detector.detect(
            timing=timing_metrics,
            risk=risk_metrics,
            frequency=frequency_metrics,
            performance=performance_metrics,
        )
        
        # Recommend courses based on weaknesses
        recommended_courses = self.course_recommender.recommend(
            weaknesses=weaknesses,
            user_completed_courses=user_completed_courses,
        )
        
        # Classify trader archetype
        archetype, archetype_confidence, archetype_description = (
            self.archetype_classifier.classify(
                frequency=frequency_metrics,
                deals=deals,
            )
        )
        
        # Generate improvement goals based on weaknesses
        improvement_goals = self._generate_improvement_goals(
            risk=risk_metrics,
            frequency=frequency_metrics,
            performance=performance_metrics,
            weaknesses=weaknesses,
        )
        
        # Calculate overall score
        overall_score = self._calculate_overall_score(
            risk=risk_metrics,
            performance=performance_metrics,
            weaknesses=weaknesses,
        )
        
        # Count closing trades only
        closing_deals = [d for d in deals if d.close_position]
        total_pnl = sum(d.realized_pnl or 0.0 for d in closing_deals)
        
        return BehaviorReport(
            account_id=account_id,
            generated_at=datetime.utcnow(),
            period_start=period_start,
            period_end=period_end,
            total_trades=len(closing_deals),
            total_pnl=total_pnl,
            timing=timing_metrics,
            risk=risk_metrics,
            frequency=frequency_metrics,
            performance=performance_metrics,
            archetype=archetype,
            archetype_confidence=archetype_confidence,
            archetype_description=archetype_description,
            weaknesses=weaknesses,
            recommended_courses=recommended_courses,
            improvement_goals=improvement_goals,
            overall_score=overall_score,
        )
    
    def get_summary(self, report: BehaviorReport) -> BehaviorReportSummary:
        """Generate a condensed summary from a full report."""
        top_weakness = report.weaknesses[0].name if report.weaknesses else None
        top_recommendation = (
            report.recommended_courses[0].course_title 
            if report.recommended_courses else None
        )
        
        return BehaviorReportSummary(
            account_id=report.account_id,
            generated_at=report.generated_at,
            total_trades=report.total_trades,
            win_rate=report.performance.win_rate,
            total_pnl=report.total_pnl,
            risk_score=report.risk.risk_management_score,
            archetype=report.archetype,
            top_weakness=top_weakness,
            top_recommendation=top_recommendation,
        )
    
    def _generate_improvement_goals(
        self,
        risk,
        frequency,
        performance,
        weaknesses,
    ) -> List[ImprovementGoal]:
        """Generate actionable improvement goals based on metrics."""
        goals = []
        
        # Goal: Improve SL usage
        if risk.sl_usage_rate < 0.8:
            goals.append(ImprovementGoal(
                id="improve_sl_usage",
                title="Improve Stop Loss Discipline",
                description="Use stop losses on at least 80% of your trades",
                target_metric="sl_usage_rate",
                current_value=risk.sl_usage_rate,
                target_value=0.8,
                timeframe_days=30,
            ))
        
        # Goal: Reduce overtrading
        if frequency.overtrading_score > 0.2:
            goals.append(ImprovementGoal(
                id="reduce_overtrading",
                title="Trade More Selectively",
                description="Reduce trading frequency by focusing on quality setups",
                target_metric="avg_trades_per_day",
                current_value=frequency.avg_trades_per_day,
                target_value=max(3, frequency.avg_trades_per_day * 0.7),
                timeframe_days=14,
            ))
        
        # Goal: Improve win rate
        if performance.win_rate < 0.5:
            goals.append(ImprovementGoal(
                id="improve_win_rate",
                title="Increase Win Rate",
                description="Improve entry criteria to achieve at least 50% win rate",
                target_metric="win_rate",
                current_value=performance.win_rate,
                target_value=0.5,
                timeframe_days=30,
            ))
        
        # Goal: Improve position sizing consistency
        if risk.position_size_consistency < 0.7:
            goals.append(ImprovementGoal(
                id="consistent_sizing",
                title="Standardize Position Sizes",
                description="Use consistent position sizes based on risk percentage",
                target_metric="position_size_consistency",
                current_value=risk.position_size_consistency,
                target_value=0.7,
                timeframe_days=21,
            ))
        
        return goals[:3]  # Return top 3 goals
    
    def _calculate_overall_score(
        self,
        risk,
        performance,
        weaknesses,
    ) -> float:
        """
        Calculate overall trader score (0-100).
        
        Components:
        - Risk management score: 30%
        - Win rate: 25%
        - Profit factor: 25%
        - Weakness penalty: 20%
        """
        score = 0.0
        
        # Risk management (30 points)
        score += risk.risk_management_score * 0.3
        
        # Win rate (25 points)
        # 60%+ = full points, scales down
        wr_score = min(1.0, performance.win_rate / 0.6) if performance.win_rate > 0 else 0
        score += wr_score * 25
        
        # Profit factor (25 points)
        # 2+ = full points, 1 = 50%
        if performance.profit_factor is not None:
            pf_score = min(1.0, performance.profit_factor / 2.0)
            score += pf_score * 25
        
        # Weakness penalty (up to 20 points deduction)
        # Each high severity = -5, medium = -3, low = -1
        penalty = 0
        for w in weaknesses:
            if w.severity.value == "high":
                penalty += 5
            elif w.severity.value == "medium":
                penalty += 3
            else:
                penalty += 1
        
        # Start at 20 and subtract penalties, capped at 0
        weakness_score = max(0, 20 - penalty)
        score += weakness_score
        
        return min(100, max(0, score))
