"""SMC Analyzer - main orchestrator for SMC analysis.

Coordinates all SMC detectors and produces SMCSnapshot.
"""
from typing import List, Optional
from backend.chart.engines.price_action_engine.engine.schemas import Candle, SwingPoint
from backend.chart.engines.price_action_engine.engine.detectors.swings import detect_swings, classify_swings, score_swings
from backend.chart.engines.smc_engine.engine.schemas import (
    OrderBlock, BreakerBlock, Inducement, KillZone, OTEZone, SMCSnapshot
)
from backend.chart.engines.smc_engine.engine.detectors import (
    detect_order_blocks, detect_breaker_blocks, 
    detect_inducements, detect_kill_zones, detect_ote_zones
)
from backend.chart.engines.smc_engine.engine.scoring import score_zone_confidence


class SMCAnalyzer:
    """Main SMC analyzer orchestrating all detectors."""
    
    def __init__(self, symbol: str):
        self.symbol = symbol
    
    def analyze(
        self,
        candles: List[Candle],
        timeframe: str,
        swings: Optional[List[SwingPoint]] = None
    ) -> SMCSnapshot:
        """Perform complete SMC analysis.
        
        Args:
            candles: List of Candle objects
            timeframe: Timeframe string
            swings: Optional pre-computed swings (from price action engine)
            
        Returns:
            Complete SMCSnapshot
        """
        if not candles:
            return self._empty_snapshot(timeframe)
        
        current_price = candles[-1].close
        timestamp = candles[-1].timestamp
        current_index = len(candles) - 1
        
        # Get swings (use provided or detect)
        if swings is None:
            swings = detect_swings(candles, timeframe)
            swings = score_swings(candles, swings)
            swings = classify_swings(swings)
        
        # Detect Order Blocks
        order_blocks = detect_order_blocks(candles, timeframe)
        
        # Track OB mitigation first (needed for confidence scoring)
        self._update_ob_mitigation(candles, order_blocks)
        
        # Score confidence for each Order Block
        self._score_order_blocks(candles, order_blocks, current_index)
        
        fresh_obs = [ob for ob in order_blocks if ob.is_fresh]
        
        # Detect Breaker Blocks (from broken OBs)
        breaker_blocks = detect_breaker_blocks(candles, order_blocks, timeframe)
        
        # Detect Inducement
        inducements = detect_inducements(candles, swings, timeframe)
        active_inducements = [i for i in inducements if not i.swept]
        
        # Detect Kill Zones
        kill_zones = detect_kill_zones(candles, timestamp)
        active_kz = next((kz for kz in kill_zones if kz.active), None)
        
        # Detect OTE Zones
        ote_zones = detect_ote_zones(swings, current_price, timeframe)
        active_ote = next((ote for ote in ote_zones if ote.active), None)
        
        return SMCSnapshot(
            symbol=self.symbol,
            timeframe=timeframe,
            timestamp=timestamp,
            current_price=current_price,
            order_blocks=order_blocks,
            fresh_order_blocks=fresh_obs,
            breaker_blocks=breaker_blocks,
            mitigation_blocks=[],  # Extracted from order_blocks if needed
            inducements=inducements,
            active_inducements=active_inducements,
            kill_zones=kill_zones,
            active_kill_zone=active_kz,
            ote_zones=ote_zones,
            active_ote=active_ote
        )
    
    def _empty_snapshot(self, timeframe: str) -> SMCSnapshot:
        """Return empty snapshot."""
        return SMCSnapshot(
            symbol=self.symbol,
            timeframe=timeframe,
            timestamp=0,
            current_price=0.0
        )
    
    def _score_order_blocks(
        self,
        candles: List[Candle],
        order_blocks: List[OrderBlock],
        current_index: int
    ):
        """Score confidence for each Order Block."""
        for ob in order_blocks:
            try:
                breakdown = score_zone_confidence(ob, candles, current_index)
                # Update the OB's strength to the confidence score (0-1)
                ob.strength = breakdown.total / 100.0
                # Store the rating for annotation purposes
                ob._confidence_rating = breakdown.rating
                ob._confidence_breakdown = breakdown
            except Exception as e:
                # If scoring fails, keep default strength
                ob._confidence_rating = 'medium'
                ob._confidence_breakdown = None
    
    def _update_ob_mitigation(
        self,
        candles: List[Candle],
        order_blocks: List[OrderBlock]
    ):
        """Update Order Block mitigation status based on price action."""
        for ob in order_blocks:
            if ob.status == 'broken':
                continue
            
            # Check last candle for mitigation
            for candle in candles[ob.index + 1:]:
                touched = False
                
                if ob.direction == 'bullish':
                    # Demand OB: check if price dipped into zone
                    if candle.low <= ob.high:
                        touched = True
                        # Calculate mitigation percentage
                        if candle.low <= ob.low:
                            ob.mitigated_percent = 100.0
                            ob.status = 'mitigated'
                        else:
                            depth = ob.high - candle.low
                            ob_range = ob.high - ob.low
                            ob.mitigated_percent = min(100, (depth / ob_range) * 100)
                else:
                    # Supply OB: check if price rallied into zone
                    if candle.high >= ob.low:
                        touched = True
                        if candle.high >= ob.high:
                            ob.mitigated_percent = 100.0
                            ob.status = 'mitigated'
                        else:
                            depth = candle.high - ob.low
                            ob_range = ob.high - ob.low
                            ob.mitigated_percent = min(100, (depth / ob_range) * 100)
                
                if touched:
                    ob.touches += 1


def analyze_smc(
    symbol: str,
    candles: List[Candle],
    timeframe: str,
    swings: Optional[List[SwingPoint]] = None
) -> SMCSnapshot:
    """Functional API for SMC analysis."""
    analyzer = SMCAnalyzer(symbol)
    return analyzer.analyze(candles, timeframe, swings)
