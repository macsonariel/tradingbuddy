"""
Badge Evaluator

Evaluates a BehaviorReport against badge criteria to determine
which badges a user has earned and their progress toward others.
"""

from datetime import datetime
from typing import List, Dict, Any, Optional, Set, Tuple

from backend.analysis.badges.badge_definitions import (
    BADGE_DEFINITIONS,
    BadgeDefinition,
    BadgeCategory,
    BadgeRarity,
    get_all_badges,
)
from backend.analysis.badges.badge_models import (
    EarnedBadge,
    BadgeProgress,
    BadgeCheckResult,
)
from backend.analysis.models import BehaviorReport


class BadgeEvaluator:
    """
    Evaluates trader behavior reports to determine badge eligibility.
    
    Usage:
        evaluator = BadgeEvaluator()
        result = evaluator.evaluate(report, already_earned_ids)
    """
    
    def __init__(self):
        """Initialize the badge evaluator."""
        self.badges = BADGE_DEFINITIONS
    
    def evaluate(
        self,
        report: BehaviorReport,
        already_earned: Optional[Set[str]] = None,
        courses_completed: int = 0
    ) -> BadgeCheckResult:
        """
        Evaluate a behavior report against all badge criteria.
        
        Args:
            report: The behavior analysis report
            already_earned: Set of badge IDs the user has already earned
            courses_completed: Number of Learning Hub courses completed
            
        Returns:
            BadgeCheckResult with newly earned badges and progress
        """
        if already_earned is None:
            already_earned = set()
        
        newly_earned: List[EarnedBadge] = []
        progress: List[BadgeProgress] = []
        
        # Evaluate each badge
        for badge_id, badge_def in self.badges.items():
            if badge_id in already_earned:
                continue
            
            # Check if badge is earned
            is_earned, current_val, target_val, metadata = self._check_badge(
                badge_id, report, courses_completed
            )
            
            if is_earned:
                earned_badge = EarnedBadge(
                    badge_id=badge_id,
                    name=badge_def.name,
                    description=badge_def.description,
                    category=badge_def.category,
                    rarity=badge_def.rarity,
                    icon=badge_def.icon,
                    earned_at=datetime.utcnow(),
                    is_new=True,
                    metadata=metadata
                )
                newly_earned.append(earned_badge)
            else:
                # Track progress
                if target_val > 0:
                    progress_pct = min(100, (current_val / target_val) * 100)
                else:
                    progress_pct = 0
                
                badge_progress = BadgeProgress(
                    badge_id=badge_id,
                    name=badge_def.name,
                    description=badge_def.description,
                    category=badge_def.category,
                    rarity=badge_def.rarity,
                    icon=badge_def.icon,
                    criteria_description=badge_def.criteria_description,
                    current_value=current_val,
                    target_value=target_val,
                    progress_percent=progress_pct,
                    is_achievable=True
                )
                progress.append(badge_progress)
        
        # Sort progress by closest to completion
        progress.sort(key=lambda p: -p.progress_percent)
        
        return BadgeCheckResult(
            newly_earned=newly_earned,
            progress=progress[:5],  # Top 5 closest badges
            total_earned=len(already_earned) + len(newly_earned)
        )
    
    def _check_badge(
        self,
        badge_id: str,
        report: BehaviorReport,
        courses_completed: int = 0
    ) -> Tuple[bool, float, float, Dict[str, Any]]:
        """
        Check if a specific badge is earned.
        
        Returns:
            Tuple of (is_earned, current_value, target_value, metadata)
        """
        metadata: Dict[str, Any] = {}
        
        # =====================================================================
        # ACHIEVEMENT BADGES
        # =====================================================================
        
        if badge_id == "first_analysis":
            current = report.total_trades
            target = 1
            earned = current >= target
            return earned, current, target, metadata
        
        if badge_id == "100_trades":
            current = report.total_trades
            target = 100
            earned = current >= target
            return earned, current, target, metadata
        
        if badge_id == "500_trades":
            current = report.total_trades
            target = 500
            earned = current >= target
            return earned, current, target, metadata
        
        if badge_id == "1000_trades":
            current = report.total_trades
            target = 1000
            earned = current >= target
            return earned, current, target, metadata
        
        if badge_id == "profitable_month":
            # This requires monthly data - for now check overall PnL
            current = report.total_pnl
            target = 0.01  # Any positive
            earned = current > 0
            metadata["total_pnl"] = current
            return earned, 1 if earned else 0, 1, metadata
        
        if badge_id == "profitable_streak":
            current = report.performance.longest_win_streak
            target = 5
            earned = current >= target
            metadata["max_streak"] = current
            return earned, current, target, metadata
        
        if badge_id == "mega_streak":
            current = report.performance.longest_win_streak
            target = 10
            earned = current >= target
            metadata["max_streak"] = current
            return earned, current, target, metadata
        
        # =====================================================================
        # IMPROVEMENT BADGES
        # =====================================================================
        
        if badge_id == "sl_discipline":
            current = report.risk.sl_usage_rate * 100
            target = 90
            earned = current >= target
            return earned, current, target, metadata
        
        if badge_id == "tp_discipline":
            current = report.risk.tp_usage_rate * 100
            target = 80
            earned = current >= target
            return earned, current, target, metadata
        
        if badge_id == "risk_reward":
            current = report.risk.realized_risk_reward or 0
            target = 2.0
            earned = current >= target
            return earned, current, target, metadata
        
        if badge_id == "risk_reward_elite":
            current = report.risk.realized_risk_reward or 0
            target = 3.0
            earned = current >= target
            return earned, current, target, metadata
        
        if badge_id == "consistent_sizing":
            current = report.risk.position_size_consistency * 100
            target = 80
            earned = current >= target
            return earned, current, target, metadata
        
        if badge_id == "no_overtrading":
            # Inverted - we want overtrading to be False
            is_overtrading = report.frequency.overtrading_detected
            earned = not is_overtrading
            current = 1 if earned else 0
            target = 1
            return earned, current, target, metadata
        
        if badge_id == "no_revenge":
            current = report.frequency.revenge_trading_instances
            target = 0
            earned = current == 0
            # Progress is inverted for this badge
            return earned, 0 if earned else current, 1, metadata
        
        # =====================================================================
        # SKILL BADGES
        # =====================================================================
        
        if badge_id == "win_rate_50":
            current = report.performance.win_rate * 100
            target = 50
            earned = current >= target
            return earned, current, target, metadata
        
        if badge_id == "win_rate_60":
            current = report.performance.win_rate * 100
            target = 60
            earned = current >= target
            return earned, current, target, metadata
        
        if badge_id == "win_rate_70":
            current = report.performance.win_rate * 100
            target = 70
            earned = current >= target
            return earned, current, target, metadata
        
        if badge_id == "profit_factor":
            current = report.performance.profit_factor or 0
            target = 2.0
            earned = current >= target
            return earned, current, target, metadata
        
        if badge_id == "session_master":
            # Check if any session has 70%+ win rate with 20+ trades
            sessions = report.timing.session_distribution or {}
            win_rates = report.timing.win_rate_by_session or {}
            
            for session, trade_count in sessions.items():
                if trade_count >= 20:
                    session_wr = win_rates.get(session, 0) * 100
                    if session_wr >= 70:
                        metadata["session"] = session
                        metadata["win_rate"] = session_wr
                        return True, 70, 70, metadata
            
            # Not earned - find best session WR for progress
            best_wr = 0
            for session, wr in win_rates.items():
                if wr * 100 > best_wr:
                    best_wr = wr * 100
            return False, best_wr, 70, metadata
        
        if badge_id == "symbol_master":
            # Check if any symbol has 70%+ win rate with 50+ trades
            pnl_by_symbol = report.performance.pnl_by_symbol or {}
            win_rates = report.performance.win_rate_by_symbol or {}
            trades_by_symbol = report.performance.trades_by_symbol or {}
            
            for symbol, trade_count in trades_by_symbol.items():
                if trade_count >= 50:
                    symbol_wr = win_rates.get(symbol, 0) * 100
                    if symbol_wr >= 70:
                        metadata["symbol"] = symbol
                        metadata["win_rate"] = symbol_wr
                        metadata["trades"] = trade_count
                        return True, 70, 70, metadata
            
            # Not earned - find best symbol WR for progress
            best_wr = 0
            for symbol, wr in win_rates.items():
                if wr * 100 > best_wr:
                    best_wr = wr * 100
            return False, best_wr, 70, metadata
        
        if badge_id == "archetype_defined":
            current = (report.archetype_confidence or 0) * 100
            target = 80
            earned = current >= target
            metadata["archetype"] = report.archetype.value if report.archetype else None
            return earned, current, target, metadata
        
        if badge_id == "risk_score_high":
            current = report.risk.risk_management_score
            target = 80
            earned = current >= target
            return earned, current, target, metadata
        
        # =====================================================================
        # LEARNING BADGES
        # =====================================================================
        
        if badge_id == "first_course":
            current = courses_completed
            target = 1
            earned = current >= target
            return earned, current, target, metadata
        
        if badge_id == "five_courses":
            current = courses_completed
            target = 5
            earned = current >= target
            return earned, current, target, metadata
        
        if badge_id == "ten_courses":
            current = courses_completed
            target = 10
            earned = current >= target
            return earned, current, target, metadata
        
        # Default fallback
        return False, 0, 1, metadata
    
    def get_demo_badges(self) -> BadgeCheckResult:
        """
        Generate demo badges for UI development.
        
        Returns:
            BadgeCheckResult with sample earned badges and progress
        """
        now = datetime.utcnow()
        
        # Sample earned badges
        earned = [
            EarnedBadge(
                badge_id="first_analysis",
                name="First Steps",
                description="Complete your first trade analysis",
                category=BadgeCategory.ACHIEVEMENT,
                rarity=BadgeRarity.COMMON,
                icon="🎯",
                earned_at=now,
                is_new=False,
                metadata={}
            ),
            EarnedBadge(
                badge_id="100_trades",
                name="Century Trader",
                description="Analyze 100 trades",
                category=BadgeCategory.ACHIEVEMENT,
                rarity=BadgeRarity.UNCOMMON,
                icon="💯",
                earned_at=now,
                is_new=False,
                metadata={}
            ),
            EarnedBadge(
                badge_id="sl_discipline",
                name="Stop Loss Master",
                description="Use stop loss on 90%+ of trades",
                category=BadgeCategory.IMPROVEMENT,
                rarity=BadgeRarity.UNCOMMON,
                icon="🛡️",
                earned_at=now,
                is_new=True,  # This one is new!
                metadata={}
            ),
            EarnedBadge(
                badge_id="win_rate_50",
                name="Break Even Breaker",
                description="Achieve 50%+ win rate",
                category=BadgeCategory.SKILL,
                rarity=BadgeRarity.COMMON,
                icon="📊",
                earned_at=now,
                is_new=False,
                metadata={}
            ),
            EarnedBadge(
                badge_id="archetype_defined",
                name="Know Thyself",
                description="Establish a clear trading style",
                category=BadgeCategory.SKILL,
                rarity=BadgeRarity.COMMON,
                icon="🪞",
                earned_at=now,
                is_new=False,
                metadata={"archetype": "day_trader"}
            ),
        ]
        
        # Sample progress
        progress = [
            BadgeProgress(
                badge_id="500_trades",
                name="Veteran Trader",
                description="Analyze 500 trades",
                category=BadgeCategory.ACHIEVEMENT,
                rarity=BadgeRarity.RARE,
                icon="⭐",
                criteria_description="Analyze 500+ trades",
                current_value=247,
                target_value=500,
                progress_percent=49.4,
                is_achievable=True
            ),
            BadgeProgress(
                badge_id="win_rate_60",
                name="Sharp Shooter",
                description="Achieve 60%+ win rate",
                category=BadgeCategory.SKILL,
                rarity=BadgeRarity.UNCOMMON,
                icon="🎯",
                criteria_description="Win rate ≥ 60%",
                current_value=54.5,
                target_value=60,
                progress_percent=90.8,
                is_achievable=True
            ),
            BadgeProgress(
                badge_id="risk_reward",
                name="Risk Manager",
                description="Achieve 2:1+ realized R:R",
                category=BadgeCategory.IMPROVEMENT,
                rarity=BadgeRarity.RARE,
                icon="⚖️",
                criteria_description="Realized R:R ≥ 2.0",
                current_value=1.65,
                target_value=2.0,
                progress_percent=82.5,
                is_achievable=True
            ),
        ]
        
        return BadgeCheckResult(
            newly_earned=[b for b in earned if b.is_new],
            progress=progress,
            total_earned=len(earned)
        )
