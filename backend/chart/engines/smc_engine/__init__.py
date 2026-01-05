"""SMC Engine - Smart Money Concepts Analysis

This engine provides SMC-specific detectors including:
- Order Blocks
- Breaker Blocks
- Mitigation Blocks
- Inducement
- Kill Zones (Trading Sessions)
- OTE Zones (Optimal Trade Entry)
"""

from backend.chart.engines.smc_engine.engine.orchestration import SMCAnalyzer

__all__ = ['SMCAnalyzer']
