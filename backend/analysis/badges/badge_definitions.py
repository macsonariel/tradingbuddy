"""
Badge Definitions

Contains all badge configurations including criteria, icons, and categories.
"""

from enum import Enum
from typing import Callable, Dict, Any, Optional, List
from dataclasses import dataclass


class BadgeCategory(str, Enum):
    """Badge category types."""
    ACHIEVEMENT = "achievement"
    IMPROVEMENT = "improvement"
    SKILL = "skill"
    LEARNING = "learning"


class BadgeRarity(str, Enum):
    """Badge rarity levels for visual distinction."""
    COMMON = "common"          # Easy to earn
    UNCOMMON = "uncommon"      # Moderate effort
    RARE = "rare"              # Significant achievement
    EPIC = "epic"              # Major milestone
    LEGENDARY = "legendary"    # Exceptional achievement


@dataclass
class BadgeDefinition:
    """Static definition of a badge."""
    id: str
    name: str
    description: str
    category: BadgeCategory
    rarity: BadgeRarity
    icon: str  # Emoji or icon identifier
    criteria_description: str  # Human-readable criteria
    sort_order: int = 0


# =============================================================================
# BADGE DEFINITIONS
# =============================================================================

BADGE_DEFINITIONS: Dict[str, BadgeDefinition] = {
    # -------------------------------------------------------------------------
    # ACHIEVEMENT BADGES - Milestones
    # -------------------------------------------------------------------------
    "first_analysis": BadgeDefinition(
        id="first_analysis",
        name="First Steps",
        description="Complete your first trade analysis",
        category=BadgeCategory.ACHIEVEMENT,
        rarity=BadgeRarity.COMMON,
        icon="🎯",
        criteria_description="Analyze at least 1 trade",
        sort_order=1
    ),
    "100_trades": BadgeDefinition(
        id="100_trades",
        name="Century Trader",
        description="Analyze 100 trades",
        category=BadgeCategory.ACHIEVEMENT,
        rarity=BadgeRarity.UNCOMMON,
        icon="💯",
        criteria_description="Analyze 100+ trades",
        sort_order=2
    ),
    "500_trades": BadgeDefinition(
        id="500_trades",
        name="Veteran Trader",
        description="Analyze 500 trades",
        category=BadgeCategory.ACHIEVEMENT,
        rarity=BadgeRarity.RARE,
        icon="⭐",
        criteria_description="Analyze 500+ trades",
        sort_order=3
    ),
    "1000_trades": BadgeDefinition(
        id="1000_trades",
        name="Trading Legend",
        description="Analyze 1000 trades",
        category=BadgeCategory.ACHIEVEMENT,
        rarity=BadgeRarity.EPIC,
        icon="👑",
        criteria_description="Analyze 1000+ trades",
        sort_order=4
    ),
    "profitable_month": BadgeDefinition(
        id="profitable_month",
        name="Green Month",
        description="Achieve positive PnL in a month",
        category=BadgeCategory.ACHIEVEMENT,
        rarity=BadgeRarity.UNCOMMON,
        icon="📈",
        criteria_description="End a month with positive total PnL",
        sort_order=5
    ),
    "profitable_streak": BadgeDefinition(
        id="profitable_streak",
        name="Winning Streak",
        description="5 consecutive winning trades",
        category=BadgeCategory.ACHIEVEMENT,
        rarity=BadgeRarity.UNCOMMON,
        icon="🔥",
        criteria_description="Achieve 5+ consecutive winning trades",
        sort_order=6
    ),
    "mega_streak": BadgeDefinition(
        id="mega_streak",
        name="Unstoppable",
        description="10 consecutive winning trades",
        category=BadgeCategory.ACHIEVEMENT,
        rarity=BadgeRarity.RARE,
        icon="⚡",
        criteria_description="Achieve 10+ consecutive winning trades",
        sort_order=7
    ),

    # -------------------------------------------------------------------------
    # IMPROVEMENT BADGES - Overcoming weaknesses
    # -------------------------------------------------------------------------
    "sl_discipline": BadgeDefinition(
        id="sl_discipline",
        name="Stop Loss Master",
        description="Use stop loss on 90%+ of trades",
        category=BadgeCategory.IMPROVEMENT,
        rarity=BadgeRarity.UNCOMMON,
        icon="🛡️",
        criteria_description="SL usage rate ≥ 90%",
        sort_order=10
    ),
    "tp_discipline": BadgeDefinition(
        id="tp_discipline",
        name="Target Setter",
        description="Use take profit on 80%+ of trades",
        category=BadgeCategory.IMPROVEMENT,
        rarity=BadgeRarity.UNCOMMON,
        icon="🎯",
        criteria_description="TP usage rate ≥ 80%",
        sort_order=11
    ),
    "risk_reward": BadgeDefinition(
        id="risk_reward",
        name="Risk Manager",
        description="Achieve 2:1+ realized risk-reward ratio",
        category=BadgeCategory.IMPROVEMENT,
        rarity=BadgeRarity.RARE,
        icon="⚖️",
        criteria_description="Realized R:R ≥ 2.0",
        sort_order=12
    ),
    "risk_reward_elite": BadgeDefinition(
        id="risk_reward_elite",
        name="Risk Elite",
        description="Achieve 3:1+ realized risk-reward ratio",
        category=BadgeCategory.IMPROVEMENT,
        rarity=BadgeRarity.EPIC,
        icon="💎",
        criteria_description="Realized R:R ≥ 3.0",
        sort_order=13
    ),
    "consistent_sizing": BadgeDefinition(
        id="consistent_sizing",
        name="Size Discipline",
        description="Maintain 80%+ position size consistency",
        category=BadgeCategory.IMPROVEMENT,
        rarity=BadgeRarity.UNCOMMON,
        icon="📏",
        criteria_description="Position size consistency ≥ 80%",
        sort_order=14
    ),
    "no_overtrading": BadgeDefinition(
        id="no_overtrading",
        name="Patience Pays",
        description="No overtrading detected",
        category=BadgeCategory.IMPROVEMENT,
        rarity=BadgeRarity.COMMON,
        icon="🧘",
        criteria_description="Overtrading flag is false",
        sort_order=15
    ),
    "no_revenge": BadgeDefinition(
        id="no_revenge",
        name="Cool Headed",
        description="No revenge trading instances detected",
        category=BadgeCategory.IMPROVEMENT,
        rarity=BadgeRarity.UNCOMMON,
        icon="❄️",
        criteria_description="Revenge trading instances = 0",
        sort_order=16
    ),

    # -------------------------------------------------------------------------
    # SKILL BADGES - Trading expertise
    # -------------------------------------------------------------------------
    "win_rate_50": BadgeDefinition(
        id="win_rate_50",
        name="Break Even Breaker",
        description="Achieve 50%+ win rate",
        category=BadgeCategory.SKILL,
        rarity=BadgeRarity.COMMON,
        icon="📊",
        criteria_description="Win rate ≥ 50%",
        sort_order=20
    ),
    "win_rate_60": BadgeDefinition(
        id="win_rate_60",
        name="Sharp Shooter",
        description="Achieve 60%+ win rate",
        category=BadgeCategory.SKILL,
        rarity=BadgeRarity.UNCOMMON,
        icon="🎯",
        criteria_description="Win rate ≥ 60%",
        sort_order=21
    ),
    "win_rate_70": BadgeDefinition(
        id="win_rate_70",
        name="Master Trader",
        description="Achieve 70%+ win rate",
        category=BadgeCategory.SKILL,
        rarity=BadgeRarity.RARE,
        icon="🏆",
        criteria_description="Win rate ≥ 70%",
        sort_order=22
    ),
    "profit_factor": BadgeDefinition(
        id="profit_factor",
        name="Profit Machine",
        description="Achieve 2.0+ profit factor",
        category=BadgeCategory.SKILL,
        rarity=BadgeRarity.RARE,
        icon="💰",
        criteria_description="Profit factor ≥ 2.0",
        sort_order=23
    ),
    "session_master": BadgeDefinition(
        id="session_master",
        name="Session Expert",
        description="Excel in one trading session",
        category=BadgeCategory.SKILL,
        rarity=BadgeRarity.UNCOMMON,
        icon="🕐",
        criteria_description="70%+ win rate in a single session (20+ trades)",
        sort_order=24
    ),
    "symbol_master": BadgeDefinition(
        id="symbol_master",
        name="Pair Specialist",
        description="Master a trading pair",
        category=BadgeCategory.SKILL,
        rarity=BadgeRarity.UNCOMMON,
        icon="💱",
        criteria_description="70%+ win rate on a symbol (50+ trades)",
        sort_order=25
    ),
    "archetype_defined": BadgeDefinition(
        id="archetype_defined",
        name="Know Thyself",
        description="Establish a clear trading style",
        category=BadgeCategory.SKILL,
        rarity=BadgeRarity.COMMON,
        icon="🪞",
        criteria_description="Archetype confidence ≥ 80%",
        sort_order=26
    ),
    "risk_score_high": BadgeDefinition(
        id="risk_score_high",
        name="Risk Conscious",
        description="Achieve 80+ risk management score",
        category=BadgeCategory.SKILL,
        rarity=BadgeRarity.RARE,
        icon="🎖️",
        criteria_description="Risk management score ≥ 80",
        sort_order=27
    ),

    # -------------------------------------------------------------------------
    # LEARNING BADGES - Education engagement
    # -------------------------------------------------------------------------
    "first_course": BadgeDefinition(
        id="first_course",
        name="Student",
        description="Complete your first course",
        category=BadgeCategory.LEARNING,
        rarity=BadgeRarity.COMMON,
        icon="📚",
        criteria_description="Complete 1 Learning Hub course",
        sort_order=30
    ),
    "five_courses": BadgeDefinition(
        id="five_courses",
        name="Scholar",
        description="Complete 5 courses",
        category=BadgeCategory.LEARNING,
        rarity=BadgeRarity.UNCOMMON,
        icon="🎓",
        criteria_description="Complete 5 Learning Hub courses",
        sort_order=31
    ),
    "ten_courses": BadgeDefinition(
        id="ten_courses",
        name="Knowledge Seeker",
        description="Complete 10 courses",
        category=BadgeCategory.LEARNING,
        rarity=BadgeRarity.RARE,
        icon="🧠",
        criteria_description="Complete 10 Learning Hub courses",
        sort_order=32
    ),
}


def get_badge(badge_id: str) -> Optional[BadgeDefinition]:
    """Get a badge definition by ID."""
    return BADGE_DEFINITIONS.get(badge_id)


def get_badges_by_category(category: BadgeCategory) -> List[BadgeDefinition]:
    """Get all badges in a specific category."""
    return [
        b for b in BADGE_DEFINITIONS.values()
        if b.category == category
    ]


def get_all_badges() -> List[BadgeDefinition]:
    """Get all badge definitions sorted by category and order."""
    return sorted(
        BADGE_DEFINITIONS.values(),
        key=lambda b: (b.category.value, b.sort_order)
    )
