"""
Badge Models

Pydantic models for badge-related data structures.
"""

from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field

from backend.analysis.badges.badge_definitions import BadgeCategory, BadgeRarity


class EarnedBadge(BaseModel):
    """A badge earned by a user."""
    badge_id: str = Field(..., description="Badge identifier")
    name: str = Field(..., description="Badge name")
    description: str = Field(..., description="Badge description")
    category: BadgeCategory = Field(..., description="Badge category")
    rarity: BadgeRarity = Field(..., description="Badge rarity")
    icon: str = Field(..., description="Badge icon emoji")
    earned_at: datetime = Field(default_factory=datetime.utcnow, description="When badge was earned")
    is_new: bool = Field(default=True, description="Whether user has been notified")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Context when earned")


class BadgeProgress(BaseModel):
    """Progress toward earning a badge."""
    badge_id: str = Field(..., description="Badge identifier")
    name: str = Field(..., description="Badge name")
    description: str = Field(..., description="Badge description")
    category: BadgeCategory = Field(..., description="Badge category")
    rarity: BadgeRarity = Field(..., description="Badge rarity")
    icon: str = Field(..., description="Badge icon emoji")
    criteria_description: str = Field(..., description="Human-readable criteria")
    current_value: float = Field(..., description="Current progress value")
    target_value: float = Field(..., description="Target value to earn badge")
    progress_percent: float = Field(..., description="Progress as percentage (0-100)")
    is_achievable: bool = Field(default=True, description="Whether badge can still be earned")


class BadgeSummary(BaseModel):
    """Summary of user's badges for display."""
    total_badges: int = Field(default=0, description="Total badges earned")
    total_available: int = Field(default=0, description="Total badges available")
    new_badges: List[EarnedBadge] = Field(default_factory=list, description="Newly earned badges")
    earned_badges: List[EarnedBadge] = Field(default_factory=list, description="All earned badges")
    next_badges: List[BadgeProgress] = Field(default_factory=list, description="Closest badges to earn")
    by_category: Dict[str, int] = Field(default_factory=dict, description="Count by category")
    by_rarity: Dict[str, int] = Field(default_factory=dict, description="Count by rarity")


class BadgeCheckResult(BaseModel):
    """Result of checking badges for a user."""
    newly_earned: List[EarnedBadge] = Field(default_factory=list, description="Badges just earned")
    progress: List[BadgeProgress] = Field(default_factory=list, description="Progress toward badges")
    total_earned: int = Field(default=0, description="Total badges now earned")
