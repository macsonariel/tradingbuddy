"""Liquidity - Liquidity-based structure models.

Neutral Terms:
- LiquidityPool (Buy-side / Sell-side)
- LiquiditySweep (Stop run)
- FairValueGap (Imbalance)
"""
from dataclasses import dataclass
from typing import Optional
from enum import Enum


class LiquidityType(str, Enum):
    """Type of liquidity pool."""
    BUY_SIDE = "buy_side"     # Above highs (stops for shorts)
    SELL_SIDE = "sell_side"  # Below lows (stops for longs)


@dataclass
class LiquidityPool:
    """Liquidity Pool - Area of resting orders.
    
    Buy-side liquidity: Above swing highs (stop losses of shorts)
    Sell-side liquidity: Below swing lows (stop losses of longs)
    """
    id: str
    price: float
    kind: str                   # "high" or "low"
    liquidity_type: str         # "buy_side" or "sell_side"
    swing_ids: list             # Associated swing IDs
    timestamp: int
    index: int
    swept: bool = False         # True if liquidity taken
    sweep_timestamp: Optional[int] = None
    timeframe: str = ""
    
    @property
    def is_buy_side(self) -> bool:
        return self.liquidity_type == "buy_side"
    
    @property
    def is_sell_side(self) -> bool:
        return self.liquidity_type == "sell_side"


@dataclass
class LiquiditySweep:
    """Liquidity Sweep - Taking of resting orders.
    
    Occurs when price moves through a liquidity pool
    and takes out stop losses.
    
    Also called: Stop run, Stop hunt
    """
    id: str
    pool_id: str                # ID of pool that was swept
    sweep_price: float          # Price reached during sweep
    direction: str              # "up" or "down"
    sweep_index: int
    sweep_timestamp: int
    depth: float = 0.0          # How far past the pool
    timeframe: str = ""
    
    @property
    def is_bullish_sweep(self) -> bool:
        """Bearish sweep under lows, leads to bullish move."""
        return self.direction == "down"
    
    @property
    def is_bearish_sweep(self) -> bool:
        """Bullish sweep above highs, leads to bearish move."""
        return self.direction == "up"


@dataclass
class FairValueGap:
    """Fair Value Gap (FVG) - Price imbalance.
    
    Created when price moves so fast that it leaves
    an unfilled gap in the price ladder.
    
    Bullish FVG: Gap up (price target below)
    Bearish FVG: Gap down (price target above)
    """
    id: str
    direction: str              # "bullish" or "bearish"
    high: float                 # Top of gap
    low: float                  # Bottom of gap
    midpoint: float             # 50% of gap
    timestamp: int              # When created
    index: int
    filled: bool = False        # True if price returned to fill
    fill_percentage: float = 0.0
    fill_timestamp: Optional[int] = None
    timeframe: str = ""
    
    @property
    def size(self) -> float:
        return self.high - self.low
    
    @property
    def is_bullish(self) -> bool:
        return self.direction == "bullish"
    
    @property
    def is_bearish(self) -> bool:
        return self.direction == "bearish"
