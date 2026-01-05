"""Price Action Analyzer - main entry point."""
from typing import List, Optional

from backend.chart.engines.price_action_engine.engine.schemas import Candle, MarketSnapshot, MultiTimeframeSnapshot
from backend.chart.engines.price_action_engine.engine.timeframe.htf import get_htf_swings, get_htf_structure, get_htf_ranges, build_htf_snapshot
from backend.chart.engines.price_action_engine.engine.timeframe.ltf import get_ltf_swings, get_ltf_structure, get_ltf_liquidity, build_ltf_snapshot
from backend.chart.engines.price_action_engine.engine.timeframe.alignment import build_mtf_snapshot


class PriceActionAnalyzer:
    """Main price action analyzer.
    
    Orchestrates the analysis pipeline.
    """
    
    def __init__(self, symbol: str):
        self.symbol = symbol
    
    def analyze_timeframe(
        self,
        candles: List[Candle],
        timeframe: str,
        is_htf: bool = False
    ) -> MarketSnapshot:
        """Analyze a single timeframe.
        
        Args:
            candles: Candle data
            timeframe: Timeframe string
            is_htf: Whether this is a higher timeframe
            
        Returns:
            MarketSnapshot for this timeframe
        """
        if is_htf:
            # HTF analysis
            swings = get_htf_swings(candles, timeframe)
            breaks, levels = get_htf_structure(candles, swings, timeframe)
            ranges = get_htf_ranges(candles, timeframe)
            
            return build_htf_snapshot(
                self.symbol, timeframe, candles,
                swings, breaks, levels, ranges
            )
        else:
            # LTF analysis
            swings = get_ltf_swings(candles, timeframe)
            breaks, levels = get_ltf_structure(candles, swings, timeframe)
            pools, sweeps = get_ltf_liquidity(candles, swings, timeframe)
            
            return build_ltf_snapshot(
                self.symbol, timeframe, candles,
                swings, breaks, levels, pools, sweeps
            )
    
    def analyze_multi_timeframe(
        self,
        htf_candles: List[Candle],
        htf_timeframe: str,
        ltf_candles: List[Candle],
        ltf_timeframe: str
    ) -> MultiTimeframeSnapshot:
        """Analyze multiple timeframes.
        
        Args:
            htf_candles: Higher timeframe candles
            htf_timeframe: HTF string (e.g., "4h")
            ltf_candles: Lower timeframe candles
            ltf_timeframe: LTF string (e.g., "15m")
            
        Returns:
            MultiTimeframeSnapshot with HTF + LTF
        """
        htf = self.analyze_timeframe(htf_candles, htf_timeframe, is_htf=True)
        ltf = self.analyze_timeframe(ltf_candles, ltf_timeframe, is_htf=False)
        
        return build_mtf_snapshot(htf, ltf)


def analyze(
    symbol: str,
    candles: List[Candle],
    timeframe: str,
    is_htf: bool = False
) -> MarketSnapshot:
    """Functional API for single timeframe analysis."""
    analyzer = PriceActionAnalyzer(symbol)
    return analyzer.analyze_timeframe(candles, timeframe, is_htf)
