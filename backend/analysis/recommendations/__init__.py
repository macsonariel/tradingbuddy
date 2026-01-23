"""
Recommendations engine for trader behavior analysis.
"""

from backend.analysis.recommendations.weakness_detector import WeaknessDetector
from backend.analysis.recommendations.course_recommender import CourseRecommender
from backend.analysis.recommendations.archetype_classifier import ArchetypeClassifier

__all__ = [
    "WeaknessDetector",
    "CourseRecommender",
    "ArchetypeClassifier",
]
