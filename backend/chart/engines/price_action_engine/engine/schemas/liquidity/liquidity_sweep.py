"""Liquidity Sweep Schema - sweep event data contract

DATA CONTRACT ONLY - NO LOGIC
"""
from dataclasses import dataclass
from enum import Enum
from typing import Optional


class SweepType(Enum):
    """Types of liquidity sweeps."""
    STOP_HUNT = "stop_hunt"         # Quick sweep and reversal
    BREAKOUT = "breakout"           # Sweep with continuation
    FAKE_BREAKOUT = "fake_breakout" # Sweep then immediate reversal


@dataclass
class LiquiditySweep:
    """A liquidity sweep/grab event."""
    id: str
    pool_id: str            # ID of the swept liquidity pool
    sweep_type: str         # "stop_hunt" | "breakout" | "fake_breakout"
    direction: str          # "up" (swept highs) | "down" (swept lows)
    pool_price: float       # Original pool level
    sweep_price: float      # How far past the level
    sweep_depth: float      # Percentage beyond level
    index: int
    timestamp: int
    timeframe: str
    reversed: bool = False  # Did price reverse after sweep
    reversal_confirmed: bool = False
