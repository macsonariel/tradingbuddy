"""Pipeline - execution order and flow."""
from typing import List, Tuple
from dataclasses import dataclass

from backend.chart.engines.price_action_engine.engine.schemas import (
    Candle, SwingPoint, StructureBreak, ProtectedLevel,
    PriceRange, LiquidityPool, LiquiditySweep, FairValueGap
)
from backend.chart.engines.price_action_engine.engine.detectors import (
    detect_swings, classify_swings, score_swings,
    detect_structure_breaks, track_protected_levels,
    detect_ranges, detect_compression,
    detect_equal_levels, detect_liquidity_sweeps,
    detect_fvgs
)


@dataclass
class PipelineResult:
    """Result from running the pipeline."""
    swings: List[SwingPoint]
    structure_breaks: List[StructureBreak]
    protected_levels: List[ProtectedLevel]
    ranges: List[PriceRange]
    liquidity_pools: List[LiquidityPool]
    sweeps: List[LiquiditySweep]
    fvgs: List[FairValueGap]
    volatility_state: str


class Pipeline:
    """Analysis pipeline - defines execution order.
    
    Stage 1: Swings (no dependencies)
    Stage 2: Structure (depends on swings)
    Stage 3: Ranges (no dependencies)
    Stage 4: Liquidity (depends on swings)
    Stage 5: Imbalances (no dependencies)
    """
    
    def run(
        self,
        candles: List[Candle],
        timeframe: str
    ) -> PipelineResult:
        """Run the full analysis pipeline.
        
        Args:
            candles: Input candle data
            timeframe: Timeframe string
            
        Returns:
            PipelineResult with all detected elements
        """
        # Stage 1: Swings
        swings = detect_swings(candles, timeframe)
        swings = score_swings(candles, swings)
        swings = classify_swings(swings)
        
        # Stage 2: Structure (depends on swings)
        structure_breaks = detect_structure_breaks(candles, swings, timeframe)
        protected_levels = track_protected_levels(swings, structure_breaks, candles, timeframe)
        
        # Stage 3: Ranges
        ranges = detect_ranges(candles, timeframe)
        _, volatility_state = detect_compression(candles)
        
        # Stage 4: Liquidity (depends on swings)
        liquidity_pools = detect_equal_levels(swings, timeframe)
        sweeps = detect_liquidity_sweeps(candles, liquidity_pools, timeframe)
        
        # Stage 5: Imbalances
        fvgs = detect_fvgs(candles, timeframe)
        
        return PipelineResult(
            swings=swings,
            structure_breaks=structure_breaks,
            protected_levels=protected_levels,
            ranges=ranges,
            liquidity_pools=liquidity_pools,
            sweeps=sweeps,
            fvgs=fvgs,
            volatility_state=volatility_state
        )


def run_pipeline(
    candles: List[Candle],
    timeframe: str
) -> PipelineResult:
    """Functional API for running pipeline."""
    pipeline = Pipeline()
    return pipeline.run(candles, timeframe)
