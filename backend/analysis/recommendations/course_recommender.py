"""
Course Recommender

Maps identified weaknesses to relevant courses from the Learning Hub.
Uses placeholder course IDs until the Learning Hub is populated.
"""

from typing import List, Dict, Optional
from dataclasses import dataclass

from backend.analysis.models import Weakness, CourseRecommendation, WeaknessSeverity


@dataclass
class PlaceholderCourse:
    """Placeholder course definition until Learning Hub is populated"""
    id: str
    title: str
    description: str
    category: str
    estimated_duration: int  # minutes
    addresses_weaknesses: List[str]  # weakness IDs this course helps with


class CourseRecommender:
    """Recommends courses based on identified weaknesses"""
    
    def __init__(self):
        self.courses = self._build_course_catalog()
    
    def recommend(
        self,
        weaknesses: List[Weakness],
        user_completed_courses: Optional[List[str]] = None,
        max_recommendations: int = 5,
    ) -> List[CourseRecommendation]:
        """
        Recommend courses based on identified weaknesses.
        
        Args:
            weaknesses: List of detected weaknesses
            user_completed_courses: Course IDs the user has already completed
            max_recommendations: Maximum number of courses to recommend
            
        Returns:
            List of course recommendations, prioritized by relevance
        """
        if not weaknesses:
            return []
        
        completed = set(user_completed_courses or [])
        
        # Score courses based on how many weaknesses they address
        course_scores: Dict[str, dict] = {}
        
        for weakness in weaknesses:
            severity_weight = {
                WeaknessSeverity.HIGH: 3,
                WeaknessSeverity.MEDIUM: 2,
                WeaknessSeverity.LOW: 1,
            }.get(weakness.severity, 1)
            
            for course_id in weakness.related_course_ids:
                if course_id in completed:
                    continue
                
                if course_id not in course_scores:
                    course_scores[course_id] = {
                        "score": 0,
                        "weaknesses": [],
                    }
                
                course_scores[course_id]["score"] += severity_weight
                course_scores[course_id]["weaknesses"].append(weakness.id)
        
        # Sort by score (highest first)
        sorted_courses = sorted(
            course_scores.items(),
            key=lambda x: x[1]["score"],
            reverse=True
        )
        
        # Build recommendations
        recommendations = []
        for i, (course_id, data) in enumerate(sorted_courses[:max_recommendations]):
            course = self.courses.get(course_id)
            
            if course:
                title = course.title
                duration = course.estimated_duration
                description = course.description
            else:
                # Fallback for unknown courses
                title = self._format_course_title(course_id)
                duration = None
                description = "Course content coming soon"
            
            # Generate reason based on weaknesses addressed
            weakness_names = []
            for w in weaknesses:
                if w.id in data["weaknesses"]:
                    weakness_names.append(w.name)
            
            reason = f"Addresses: {', '.join(weakness_names[:3])}"
            if len(weakness_names) > 3:
                reason += f" (+{len(weakness_names) - 3} more)"
            
            recommendations.append(CourseRecommendation(
                course_id=course_id,
                course_title=title,
                reason=reason,
                priority=i + 1,
                related_weaknesses=data["weaknesses"],
                estimated_duration_minutes=duration,
                url=None,  # Will be populated when Learning Hub is ready
            ))
        
        return recommendations
    
    def _format_course_title(self, course_id: str) -> str:
        """Convert course ID to readable title."""
        # Remove placeholder prefix and format
        title = course_id.replace("placeholder-", "")
        title = title.replace("-", " ").title()
        return title
    
    def _build_course_catalog(self) -> Dict[str, PlaceholderCourse]:
        """Build placeholder course catalog."""
        courses = [
            # Risk Management
            PlaceholderCourse(
                id="placeholder-risk-management-101",
                title="Risk Management Fundamentals",
                description="Learn the essential principles of protecting your trading capital.",
                category="risk-management",
                estimated_duration=45,
                addresses_weaknesses=["low_sl_usage", "inconsistent_sizing", "high_drawdown"],
            ),
            PlaceholderCourse(
                id="placeholder-position-sizing",
                title="Position Sizing Mastery",
                description="Calculate optimal position sizes based on your risk tolerance.",
                category="risk-management",
                estimated_duration=30,
                addresses_weaknesses=["low_sl_usage", "inconsistent_sizing"],
            ),
            PlaceholderCourse(
                id="placeholder-money-management",
                title="Money Management Strategies",
                description="Protect and grow your account with proven money management techniques.",
                category="risk-management",
                estimated_duration=40,
                addresses_weaknesses=["inconsistent_sizing", "high_drawdown"],
            ),
            PlaceholderCourse(
                id="placeholder-risk-reward-basics",
                title="Understanding Risk-Reward",
                description="Learn to evaluate trades based on potential risk vs. reward.",
                category="risk-management",
                estimated_duration=25,
                addresses_weaknesses=["poor_risk_reward"],
            ),
            PlaceholderCourse(
                id="placeholder-drawdown-management",
                title="Managing Drawdowns",
                description="Strategies for handling and recovering from account drawdowns.",
                category="risk-management",
                estimated_duration=35,
                addresses_weaknesses=["high_drawdown"],
            ),
            
            # Trade Management
            PlaceholderCourse(
                id="placeholder-trade-management",
                title="Active Trade Management",
                description="Learn to manage trades from entry to exit for maximum profit.",
                category="trade-management",
                estimated_duration=50,
                addresses_weaknesses=["no_tp_usage", "losses_larger_than_wins"],
            ),
            PlaceholderCourse(
                id="placeholder-exit-strategies",
                title="Exit Strategies That Work",
                description="Master the art of exiting trades at the right time.",
                category="trade-management",
                estimated_duration=40,
                addresses_weaknesses=["no_tp_usage", "losses_larger_than_wins"],
            ),
            PlaceholderCourse(
                id="placeholder-trade-selection",
                title="Selecting High-Probability Trades",
                description="Learn to filter setups and only take the best opportunities.",
                category="trade-management",
                estimated_duration=55,
                addresses_weaknesses=["poor_risk_reward", "low_win_rate"],
            ),
            
            # Trading Psychology
            PlaceholderCourse(
                id="placeholder-trading-psychology",
                title="Trading Psychology 101",
                description="Master your emotions and develop a winning trader mindset.",
                category="psychology",
                estimated_duration=60,
                addresses_weaknesses=["high_drawdown", "revenge_trading"],
            ),
            PlaceholderCourse(
                id="placeholder-emotional-control",
                title="Emotional Control in Trading",
                description="Techniques to manage fear, greed, and frustration while trading.",
                category="psychology",
                estimated_duration=45,
                addresses_weaknesses=["revenge_trading"],
            ),
            PlaceholderCourse(
                id="placeholder-trading-discipline",
                title="Building Trading Discipline",
                description="Develop the discipline needed for consistent profitability.",
                category="psychology",
                estimated_duration=40,
                addresses_weaknesses=["overtrading"],
            ),
            PlaceholderCourse(
                id="placeholder-patience-in-trading",
                title="The Patience Advantage",
                description="Learn why patience is your greatest edge in the markets.",
                category="psychology",
                estimated_duration=30,
                addresses_weaknesses=["overtrading"],
            ),
            PlaceholderCourse(
                id="placeholder-loss-recovery",
                title="Recovering from Losses",
                description="Mental and practical strategies for bouncing back from losing streaks.",
                category="psychology",
                estimated_duration=35,
                addresses_weaknesses=["long_losing_streak"],
            ),
            
            # Technical Analysis
            PlaceholderCourse(
                id="placeholder-entry-strategies",
                title="Entry Strategies That Work",
                description="Learn high-probability entry techniques for any market condition.",
                category="technical-analysis",
                estimated_duration=60,
                addresses_weaknesses=["low_win_rate"],
            ),
            PlaceholderCourse(
                id="placeholder-technical-analysis",
                title="Technical Analysis Foundations",
                description="Master the fundamentals of reading charts and identifying patterns.",
                category="technical-analysis",
                estimated_duration=90,
                addresses_weaknesses=["low_win_rate"],
            ),
            PlaceholderCourse(
                id="placeholder-market-structure",
                title="Understanding Market Structure",
                description="Learn to read market structure for better trade timing.",
                category="technical-analysis",
                estimated_duration=50,
                addresses_weaknesses=["directional_bias"],
            ),
            
            # Market Timing
            PlaceholderCourse(
                id="placeholder-session-trading",
                title="Trading the Sessions",
                description="Learn the characteristics of each trading session for better timing.",
                category="market-timing",
                estimated_duration=35,
                addresses_weaknesses=["poor_timing"],
            ),
            PlaceholderCourse(
                id="placeholder-market-timing",
                title="Market Timing Essentials",
                description="Know when to trade and when to sit on the sidelines.",
                category="market-timing",
                estimated_duration=40,
                addresses_weaknesses=["poor_timing"],
            ),
            PlaceholderCourse(
                id="placeholder-finding-setups",
                title="Finding Quality Setups",
                description="Learn to scan markets and identify high-quality trading opportunities.",
                category="market-timing",
                estimated_duration=45,
                addresses_weaknesses=["too_few_trades"],
            ),
            PlaceholderCourse(
                id="placeholder-market-scanning",
                title="Effective Market Scanning",
                description="Techniques for efficiently scanning multiple markets for opportunities.",
                category="market-timing",
                estimated_duration=30,
                addresses_weaknesses=["too_few_trades"],
            ),
            PlaceholderCourse(
                id="placeholder-bias-management",
                title="Managing Trading Biases",
                description="Identify and overcome cognitive biases that affect your trading.",
                category="psychology",
                estimated_duration=35,
                addresses_weaknesses=["directional_bias"],
            ),
        ]
        
        return {c.id: c for c in courses}
