"""
Trader Behavior Analysis Module

Analyzes cTrader trade history to provide personalized insights,
identify weaknesses, and recommend courses from the Learning Hub.
"""

from backend.analysis.models import (
    TimingMetrics,
    RiskMetrics,
    FrequencyMetrics,
    PerformanceMetrics,
    TraderArchetype,
    Weakness,
    CourseRecommendation,
    BehaviorReport,
)
from backend.analysis.analyzer import TraderAnalyzer

__all__ = [
    "TimingMetrics",
    "RiskMetrics",
    "FrequencyMetrics",
    "PerformanceMetrics",
    "TraderArchetype",
    "Weakness",
    "CourseRecommendation",
    "BehaviorReport",
    "TraderAnalyzer",
]
