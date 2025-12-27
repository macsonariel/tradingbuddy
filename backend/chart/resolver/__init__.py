"""
Swing Resolver Package
Provides event scanning utilities (structure event detection)
"""

from ..scanners.universal_structure.swing_resolver import (
    SwingResolver,
    SwingResolverConfig,
    StructureEvent,
    process_scanner_output,
)

__all__ = [
    'SwingResolver',
    'SwingResolverConfig',
    'StructureEvent',
    'process_scanner_output',
]
