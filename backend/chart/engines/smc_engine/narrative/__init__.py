"""SMC Narrative Package.

Provides human-friendly SMC analysis narratives using ICT terminology.
"""
from backend.chart.engines.smc_engine.narrative.smc_narrative import (
    SMCNarrativeBuilder,
    SMCNarrative,
    SMCScenario,
    SMCInsight,
    build_smc_narrative,
)

__all__ = [
    "SMCNarrativeBuilder",
    "SMCNarrative",
    "SMCScenario",
    "SMCInsight",
    "build_smc_narrative",
]
