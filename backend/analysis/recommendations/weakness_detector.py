"""
Weakness Detector

Identifies trader weaknesses based on behavioral metrics
and provides actionable recommendations.
"""

from typing import List, Callable, Any, Optional
from dataclasses import dataclass

from backend.analysis.models import (
    Weakness,
    WeaknessSeverity,
    TimingMetrics,
    RiskMetrics,
    FrequencyMetrics,
    PerformanceMetrics,
)


@dataclass
class WeaknessRule:
    """Definition of a weakness detection rule"""
    id: str
    name: str
    severity: WeaknessSeverity
    description_template: str
    recommendation: str
    condition: Callable[[Any], bool]
    get_metric_value: Callable[[Any], Optional[float]]
    threshold: Optional[float]
    related_courses: List[str]


class WeaknessDetector:
    """Detects trader weaknesses from behavioral metrics"""
    
    def __init__(self):
        self.rules = self._build_rules()
    
    def detect(
        self,
        timing: TimingMetrics,
        risk: RiskMetrics,
        frequency: FrequencyMetrics,
        performance: PerformanceMetrics,
    ) -> List[Weakness]:
        """
        Detect weaknesses from all metrics.
        
        Args:
            timing: Timing analysis results
            risk: Risk management analysis results
            frequency: Frequency analysis results
            performance: Performance analysis results
            
        Returns:
            List of detected weaknesses
        """
        # Bundle metrics for easy access
        metrics = {
            "timing": timing,
            "risk": risk,
            "frequency": frequency,
            "performance": performance,
        }
        
        weaknesses = []
        
        for rule in self.rules:
            try:
                if rule.condition(metrics):
                    metric_value = rule.get_metric_value(metrics)
                    
                    # Format description with actual value
                    description = rule.description_template
                    if metric_value is not None:
                        description = description.format(value=metric_value)
                    
                    weakness = Weakness(
                        id=rule.id,
                        name=rule.name,
                        severity=rule.severity,
                        description=description,
                        recommendation=rule.recommendation,
                        metric_value=metric_value,
                        threshold=rule.threshold,
                        related_course_ids=rule.related_courses,
                    )
                    weaknesses.append(weakness)
            except Exception:
                # Skip rules that fail to evaluate
                continue
        
        # Sort by severity (high first)
        severity_order = {
            WeaknessSeverity.HIGH: 0,
            WeaknessSeverity.MEDIUM: 1,
            WeaknessSeverity.LOW: 2,
        }
        weaknesses.sort(key=lambda w: severity_order.get(w.severity, 99))
        
        return weaknesses
    
    def _build_rules(self) -> List[WeaknessRule]:
        """Build all weakness detection rules."""
        return [
            # ========== RISK MANAGEMENT WEAKNESSES ==========
            WeaknessRule(
                id="low_sl_usage",
                name="Poor Stop Loss Discipline",
                severity=WeaknessSeverity.HIGH,
                description_template="Only {value:.0%} of your trades use stop losses. Trading without stop losses exposes you to unlimited downside risk.",
                recommendation="Always set a stop loss before entering a trade. Define your maximum acceptable loss per trade.",
                condition=lambda m: m["risk"].sl_usage_rate < 0.5,
                get_metric_value=lambda m: m["risk"].sl_usage_rate,
                threshold=0.5,
                related_courses=["placeholder-risk-management-101", "placeholder-position-sizing"],
            ),
            WeaknessRule(
                id="no_tp_usage",
                name="Missing Take Profit Targets",
                severity=WeaknessSeverity.MEDIUM,
                description_template="Only {value:.0%} of your trades have take profit targets. Without exit plans, you may leave money on the table.",
                recommendation="Set take profit levels based on your analysis. Consider using trailing stops for trending markets.",
                condition=lambda m: m["risk"].tp_usage_rate < 0.3,
                get_metric_value=lambda m: m["risk"].tp_usage_rate,
                threshold=0.3,
                related_courses=["placeholder-trade-management", "placeholder-exit-strategies"],
            ),
            WeaknessRule(
                id="inconsistent_sizing",
                name="Inconsistent Position Sizing",
                severity=WeaknessSeverity.MEDIUM,
                description_template="Your position sizing consistency is {value:.0%}. Inconsistent sizing can lead to outsized losses on bad trades.",
                recommendation="Use a fixed risk percentage per trade (e.g., 1-2% of account). Calculate position size based on stop loss distance.",
                condition=lambda m: m["risk"].position_size_consistency < 0.5,
                get_metric_value=lambda m: m["risk"].position_size_consistency,
                threshold=0.5,
                related_courses=["placeholder-position-sizing", "placeholder-money-management"],
            ),
            WeaknessRule(
                id="poor_risk_reward",
                name="Unfavorable Risk-Reward Ratio",
                severity=WeaknessSeverity.HIGH,
                description_template="Your realized risk-reward is {value:.2f}:1. You're risking more than you're gaining on average.",
                recommendation="Aim for at least 1.5:1 risk-reward. Only take trades where potential reward exceeds your risk.",
                condition=lambda m: m["risk"].realized_risk_reward is not None and m["risk"].realized_risk_reward < 1.0,
                get_metric_value=lambda m: m["risk"].realized_risk_reward,
                threshold=1.0,
                related_courses=["placeholder-risk-reward-basics", "placeholder-trade-selection"],
            ),
            WeaknessRule(
                id="high_drawdown",
                name="Excessive Drawdown",
                severity=WeaknessSeverity.HIGH,
                description_template="Your maximum drawdown reached {value:.1f}%. Large drawdowns require disproportionate gains to recover.",
                recommendation="Reduce position sizes during losing streaks. Consider taking breaks after significant losses.",
                condition=lambda m: m["risk"].max_drawdown_percent > 30,
                get_metric_value=lambda m: m["risk"].max_drawdown_percent,
                threshold=30,
                related_courses=["placeholder-drawdown-management", "placeholder-trading-psychology"],
            ),
            
            # ========== FREQUENCY WEAKNESSES ==========
            WeaknessRule(
                id="overtrading",
                name="Overtrading Tendency",
                severity=WeaknessSeverity.HIGH,
                description_template="Your overtrading score is {value:.0%}. Excessive trading increases costs and reduces decision quality.",
                recommendation="Limit yourself to a maximum number of trades per day. Focus on quality setups over quantity.",
                condition=lambda m: m["frequency"].overtrading_score > 0.3,
                get_metric_value=lambda m: m["frequency"].overtrading_score,
                threshold=0.3,
                related_courses=["placeholder-trading-discipline", "placeholder-patience-in-trading"],
            ),
            WeaknessRule(
                id="revenge_trading",
                name="Revenge Trading Pattern",
                severity=WeaknessSeverity.HIGH,
                description_template="Detected {value:.0f} instances of potential revenge trading. Trading emotionally after losses leads to more losses.",
                recommendation="After a loss, take a mandatory 30-minute break. Review your trade journal before re-entering.",
                condition=lambda m: m["frequency"].revenge_trading_instances > 3,
                get_metric_value=lambda m: float(m["frequency"].revenge_trading_instances),
                threshold=3,
                related_courses=["placeholder-emotional-control", "placeholder-trading-psychology"],
            ),
            WeaknessRule(
                id="too_few_trades",
                name="Insufficient Trading Activity",
                severity=WeaknessSeverity.LOW,
                description_template="You average only {value:.1f} trades per week. Limited activity makes it hard to develop consistency.",
                recommendation="Consider if you're being too selective or missing opportunities. Paper trade to practice more.",
                condition=lambda m: m["frequency"].avg_trades_per_week < 2 and m["frequency"].total_trades > 10,
                get_metric_value=lambda m: m["frequency"].avg_trades_per_week,
                threshold=2,
                related_courses=["placeholder-finding-setups", "placeholder-market-scanning"],
            ),
            
            # ========== PERFORMANCE WEAKNESSES ==========
            WeaknessRule(
                id="low_win_rate",
                name="Low Win Rate",
                severity=WeaknessSeverity.MEDIUM,
                description_template="Your win rate is {value:.0%}. While not critical if R:R is good, consistent losses can affect psychology.",
                recommendation="Review your entry criteria. Consider waiting for higher-probability setups.",
                condition=lambda m: m["performance"].win_rate < 0.4 and m["performance"].total_trades >= 20,
                get_metric_value=lambda m: m["performance"].win_rate,
                threshold=0.4,
                related_courses=["placeholder-entry-strategies", "placeholder-technical-analysis"],
            ),
            WeaknessRule(
                id="losses_larger_than_wins",
                name="Losses Exceed Wins",
                severity=WeaknessSeverity.HIGH,
                description_template="Your average loss ({value:.2f}) is larger than your average win. This makes profitability very difficult.",
                recommendation="Cut losing trades faster. Let winners run longer. Review your exit strategy.",
                condition=lambda m: abs(m["performance"].avg_loss) > m["performance"].avg_win and m["performance"].avg_win > 0,
                get_metric_value=lambda m: abs(m["performance"].avg_loss),
                threshold=None,
                related_courses=["placeholder-exit-strategies", "placeholder-trade-management"],
            ),
            WeaknessRule(
                id="long_losing_streak",
                name="Extended Losing Streaks",
                severity=WeaknessSeverity.MEDIUM,
                description_template="Your longest losing streak was {value:.0f} trades. Extended losses can severely impact account and psychology.",
                recommendation="Reduce size after 3 consecutive losses. Take a break to reassess your strategy.",
                condition=lambda m: m["performance"].longest_loss_streak >= 5,
                get_metric_value=lambda m: float(m["performance"].longest_loss_streak),
                threshold=5,
                related_courses=["placeholder-loss-recovery", "placeholder-trading-psychology"],
            ),
            WeaknessRule(
                id="directional_bias",
                name="Strong Directional Bias",
                severity=WeaknessSeverity.LOW,
                description_template="You perform significantly better in one direction. This may limit opportunities in ranging or trending markets.",
                recommendation="Practice trading in both directions. Analyze why one direction underperforms.",
                condition=lambda m: self._check_directional_bias(m["performance"]),
                get_metric_value=lambda m: self._get_directional_diff(m["performance"]),
                threshold=None,
                related_courses=["placeholder-market-structure", "placeholder-bias-management"],
            ),
            
            # ========== TIMING WEAKNESSES ==========
            WeaknessRule(
                id="poor_timing",
                name="Trading at Suboptimal Times",
                severity=WeaknessSeverity.LOW,
                description_template="You frequently trade during your worst performing hours. This reduces your edge.",
                recommendation="Review your hourly performance and avoid trading during your historically worst hours.",
                condition=lambda m: self._check_poor_timing(m["timing"]),
                get_metric_value=lambda m: None,
                threshold=None,
                related_courses=["placeholder-session-trading", "placeholder-market-timing"],
            ),
        ]
    
    def _check_directional_bias(self, perf: PerformanceMetrics) -> bool:
        """Check if trader has significant directional bias."""
        wr = perf.win_rate_by_direction
        if "BUY" in wr and "SELL" in wr:
            diff = abs(wr["BUY"] - wr["SELL"])
            return diff > 0.2  # 20% difference
        return False
    
    def _get_directional_diff(self, perf: PerformanceMetrics) -> Optional[float]:
        """Get the win rate difference between directions."""
        wr = perf.win_rate_by_direction
        if "BUY" in wr and "SELL" in wr:
            return abs(wr["BUY"] - wr["SELL"])
        return None
    
    def _check_poor_timing(self, timing: TimingMetrics) -> bool:
        """Check if trader often trades at their worst times."""
        if timing.worst_performing_hour is None:
            return False
        
        worst_hour = timing.worst_performing_hour
        trades_at_worst = timing.trades_by_hour.get(worst_hour, 0)
        total_trades = sum(timing.trades_by_hour.values())
        
        if total_trades > 0:
            # If more than 15% of trades are at worst hour
            return trades_at_worst / total_trades > 0.15
        return False
