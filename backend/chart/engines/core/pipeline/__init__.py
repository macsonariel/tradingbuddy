"""Core Pipeline Package.

Provides the 8-layer analysis pipeline:
1. Structure Skeleton
2. Structural Sections
3. Internal Structure
4. Events
5. Market State
6. Importance Scoring
7. Interpretation
8. Visualization
"""
from backend.chart.engines.core.pipeline.pipeline import (
    Pipeline,
    AnalysisResult,
    run_pipeline,
    run_legacy_pipeline,
)
from backend.chart.engines.core.pipeline.skeleton import (
    StructureSkeleton,
    build_skeleton,
)
from backend.chart.engines.core.pipeline.sections import (
    StructuralSection,
    SectionType,
    segment_by_structure,
    get_current_section,
    get_section_by_index,
)


__all__ = [
    # Pipeline
    "Pipeline",
    "AnalysisResult",
    "run_pipeline",
    "run_legacy_pipeline",
    
    # Skeleton
    "StructureSkeleton",
    "build_skeleton",
    
    # Sections
    "StructuralSection",
    "SectionType",
    "segment_by_structure",
    "get_current_section",
    "get_section_by_index",
]
