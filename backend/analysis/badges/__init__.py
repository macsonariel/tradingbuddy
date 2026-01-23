"""
Badge System

Provides gamification through achievement badges for trader behavior analysis.
"""

from backend.analysis.badges.badge_definitions import (
    BadgeCategory,
    BadgeRarity,
    BadgeDefinition,
    BADGE_DEFINITIONS,
    get_badge,
    get_badges_by_category,
    get_all_badges,
)
from backend.analysis.badges.badge_models import (
    EarnedBadge,
    BadgeProgress,
    BadgeSummary,
    BadgeCheckResult,
)
from backend.analysis.badges.badge_evaluator import BadgeEvaluator


__all__ = [
    # Definitions
    "BadgeCategory",
    "BadgeRarity",
    "BadgeDefinition",
    "BADGE_DEFINITIONS",
    "get_badge",
    "get_badges_by_category",
    "get_all_badges",
    # Models
    "EarnedBadge",
    "BadgeProgress",
    "BadgeSummary",
    "BadgeCheckResult",
    # Evaluator
    "BadgeEvaluator",
]
