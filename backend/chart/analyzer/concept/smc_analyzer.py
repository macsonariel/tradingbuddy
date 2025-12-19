"""
SMC Market Analyzer
====================

Smart Money Concepts analyzer that provides dual-perspective analysis (macro/micro)
for SMC structures, FVG zones, and market character.

Features:
- Macro (Overall) perspective: Longer lookback for big picture SMC structures
- Micro (Current) perspective: Shorter lookback for recent SMC activity
- Structure quality scoring (BOS vs CHoCH ratio)
- FVG analysis with mitigation tracking
- Market character assessment (trending vs ranging)
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Any, Optional

logger = logging.getLogger(__name__)


# ============================================================================
# DATA STRUCTURES
# ============================================================================

@dataclass
class SMCTimeframeAnalysis:
    """SMC analysis results for a single timeframe"""
    timeframe: str
    analyzed_at: datetime = field(default_factory=datetime.now)

    # Raw SMC data
    structures: List[Dict] = field(default_factory=list)  # BOS/CHoCH structures
    fvg_zones: List[Dict] = field(default_factory=list)   # Fair Value Gaps

    # MACRO metrics (Overall/Big Picture - longer lookback)
    macro_bos_count: int = 0
    macro_choch_count: int = 0
    macro_bullish_structures: int = 0
    macro_bearish_structures: int = 0
    macro_structure_direction: str = 'Neutral'  # Last structure direction
    macro_structure_quality: float = 0.0  # BOS ratio (0-100)
    macro_fvg_count: int = 0
    macro_active_fvg_count: int = 0

    # MICRO metrics (Current/Recent - shorter lookback)
    micro_bos_count: int = 0
    micro_choch_count: int = 0
    micro_bullish_structures: int = 0
    micro_bearish_structures: int = 0
    micro_structure_direction: str = 'Neutral'  # Last structure direction
    micro_structure_quality: float = 0.0  # BOS ratio (0-100)
    micro_fvg_count: int = 0
    micro_active_fvg_count: int = 0

    # Market character
    market_character: str = 'Neutral'  # Trending-Bullish, Trending-Bearish, Ranging, Choppy

    def to_dict(self) -> Dict:
        """Convert to dictionary"""
        return {
            'timeframe': self.timeframe,
            'analyzed_at': self.analyzed_at.isoformat(),
            'macro_bos_count': self.macro_bos_count,
            'macro_choch_count': self.macro_choch_count,
            'macro_bullish_structures': self.macro_bullish_structures,
            'macro_bearish_structures': self.macro_bearish_structures,
            'macro_structure_direction': self.macro_structure_direction,
            'macro_structure_quality': self.macro_structure_quality,
            'macro_fvg_count': self.macro_fvg_count,
            'macro_active_fvg_count': self.macro_active_fvg_count,
            'micro_bos_count': self.micro_bos_count,
            'micro_choch_count': self.micro_choch_count,
            'micro_bullish_structures': self.micro_bullish_structures,
            'micro_bearish_structures': self.micro_bearish_structures,
            'micro_structure_direction': self.micro_structure_direction,
            'micro_structure_quality': self.micro_structure_quality,
            'micro_fvg_count': self.micro_fvg_count,
            'micro_active_fvg_count': self.micro_active_fvg_count,
            'market_character': self.market_character,
        }


@dataclass
class SMCAnalysis:
    """Complete multi-timeframe SMC analysis"""
    symbol: str
    current_timeframe: str
    analyzed_at: datetime = field(default_factory=datetime.now)

    # Timeframe-specific analyses
    timeframe_analyses: Dict[str, SMCTimeframeAnalysis] = field(default_factory=dict)

    def to_dict(self) -> Dict:
        """Convert to dictionary"""
        return {
            'symbol': self.symbol,
            'current_timeframe': self.current_timeframe,
            'analyzed_at': self.analyzed_at.isoformat(),
            'timeframes': {
                tf: analysis.to_dict()
                for tf, analysis in self.timeframe_analyses.items()
            }
        }

    def get_current_timeframe(self) -> Optional[SMCTimeframeAnalysis]:
        """Get analysis for current timeframe"""
        return self.timeframe_analyses.get(self.current_timeframe)


# ============================================================================
# SMC ANALYZER
# ============================================================================

class SMCAnalyzer:
    """
    SMC Market Analyzer with dual-perspective analysis.

    Provides macro (overall) and micro (current) views of SMC structures,
    FVG zones, and market character.
    """

    # MACRO LOOKBACK: Structure count for overall perspective
    MACRO_STRUCTURE_LOOKBACK = {
        '1m': 20,   # Last 20 structures
        '5m': 15,   # Last 15 structures
        '15m': 12,  # Last 12 structures
        '30m': 10,  # Last 10 structures
        '1h': 10,   # Last 10 structures
        '4h': 8,    # Last 8 structures
        '1d': 6,    # Last 6 structures
        '1w': 5,    # Last 5 structures
    }

    # MICRO LOOKBACK: Structure count for current perspective
    MICRO_STRUCTURE_LOOKBACK = {
        '1m': 5,    # Last 5 structures
        '5m': 4,    # Last 4 structures
        '15m': 3,   # Last 3 structures
        '30m': 3,   # Last 3 structures
        '1h': 3,    # Last 3 structures
        '4h': 2,    # Last 2 structures
        '1d': 2,    # Last 2 structures
        '1w': 2,    # Last 2 structures
    }

    def __init__(self):
        """Initialize SMC analyzer"""
        try:
            # Try relative import first
            try:
                from ...concepts.concept_algos.smc_concept import detect_smc_structures
            except (ImportError, ValueError):
                # Fallback to absolute import
                import sys
                import os
                backend_path = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
                if backend_path not in sys.path:
                    sys.path.insert(0, backend_path)
                from chart.concepts.concept_algos.smc_concept import detect_smc_structures

            self.detect_smc = detect_smc_structures
            logger.info("✅ SMC analyzer initialized")
        except Exception as e:
            logger.error(f"Failed to import SMC detector: {e}")
            self.detect_smc = None

    def analyze_timeframe(
        self,
        chart_data: Dict,
        timeframe: str,
        **kwargs
    ) -> SMCTimeframeAnalysis:
        """
        Analyze a single timeframe for SMC structures.

        Args:
            chart_data: Chart data dict with OHLCV
            timeframe: Timeframe string (e.g., '1h')
            **kwargs: Additional parameters for SMC detection

        Returns:
            SMCTimeframeAnalysis with macro and micro perspectives
        """
        analysis = SMCTimeframeAnalysis(timeframe=timeframe)

        if not self.detect_smc:
            logger.warning("SMC detector not available")
            return analysis

        try:
            # Run SMC detection
            smc_result = self.detect_smc(
                chart_data=chart_data,
                timeframe=timeframe,
                **kwargs
            )

            analysis.structures = smc_result.get('structures', [])
            analysis.fvg_zones = smc_result.get('fvg_zones', [])

            # Get lookback counts
            macro_lookback = self.MACRO_STRUCTURE_LOOKBACK.get(timeframe, 10)
            micro_lookback = self.MICRO_STRUCTURE_LOOKBACK.get(timeframe, 3)

            # Analyze MACRO perspective (overall)
            if analysis.structures:
                macro_structures = analysis.structures[-macro_lookback:]
                self._analyze_structures(
                    structures=macro_structures,
                    analysis=analysis,
                    perspective='macro'
                )

            # Analyze MICRO perspective (current)
            if analysis.structures:
                micro_structures = analysis.structures[-micro_lookback:]
                self._analyze_structures(
                    structures=micro_structures,
                    analysis=analysis,
                    perspective='micro'
                )

            # Analyze FVG zones
            if analysis.fvg_zones:
                macro_fvgs = analysis.fvg_zones[-macro_lookback:]
                micro_fvgs = analysis.fvg_zones[-micro_lookback:]

                analysis.macro_fvg_count = len(macro_fvgs)
                analysis.macro_active_fvg_count = sum(
                    1 for fvg in macro_fvgs if not fvg.get('fully_mitigated', False)
                )

                analysis.micro_fvg_count = len(micro_fvgs)
                analysis.micro_active_fvg_count = sum(
                    1 for fvg in micro_fvgs if not fvg.get('fully_mitigated', False)
                )

            # Determine market character
            analysis.market_character = self._determine_market_character(analysis)

        except Exception as e:
            logger.error(f"Error analyzing SMC for {timeframe}: {e}", exc_info=True)

        return analysis

    def _analyze_structures(
        self,
        structures: List[Dict],
        analysis: SMCTimeframeAnalysis,
        perspective: str
    ) -> None:
        """
        Analyze structure list and populate metrics.

        Args:
            structures: List of structure dicts
            analysis: Analysis object to populate
            perspective: 'macro' or 'micro'
        """
        if not structures:
            return

        bos_count = 0
        choch_count = 0
        bullish_count = 0
        bearish_count = 0

        for struct in structures:
            kind = struct.get('kind', '')
            direction = struct.get('direction', '')

            if kind == 'BOS':
                bos_count += 1
            elif kind == 'CHoCH':
                choch_count += 1

            if direction == 'bullish':
                bullish_count += 1
            elif direction == 'bearish':
                bearish_count += 1

        # Calculate structure quality (BOS ratio)
        total_structures = bos_count + choch_count
        quality = (bos_count / total_structures * 100) if total_structures > 0 else 0

        # Get last structure direction
        last_direction = structures[-1].get('direction', 'Neutral') if structures else 'Neutral'
        last_direction = last_direction.capitalize() if last_direction != 'Neutral' else 'Neutral'

        # Populate analysis based on perspective
        if perspective == 'macro':
            analysis.macro_bos_count = bos_count
            analysis.macro_choch_count = choch_count
            analysis.macro_bullish_structures = bullish_count
            analysis.macro_bearish_structures = bearish_count
            analysis.macro_structure_direction = last_direction
            analysis.macro_structure_quality = quality
        else:  # micro
            analysis.micro_bos_count = bos_count
            analysis.micro_choch_count = choch_count
            analysis.micro_bullish_structures = bullish_count
            analysis.micro_bearish_structures = bearish_count
            analysis.micro_structure_direction = last_direction
            analysis.micro_structure_quality = quality

    def _determine_market_character(self, analysis: SMCTimeframeAnalysis) -> str:
        """
        Determine market character based on structure patterns.

        Returns:
            'Trending-Bullish', 'Trending-Bearish', 'Ranging', or 'Choppy'
        """
        macro_bos = analysis.macro_bos_count
        macro_choch = analysis.macro_choch_count
        macro_bullish = analysis.macro_bullish_structures
        macro_bearish = analysis.macro_bearish_structures

        total = macro_bos + macro_choch
        if total == 0:
            return 'Neutral'

        # High BOS ratio = trending
        bos_ratio = macro_bos / total

        if bos_ratio >= 0.7:  # Strong trend
            if macro_bullish > macro_bearish:
                return 'Trending-Bullish'
            elif macro_bearish > macro_bullish:
                return 'Trending-Bearish'
        elif bos_ratio >= 0.5:  # Moderate trend
            if macro_bullish > macro_bearish * 1.5:
                return 'Trending-Bullish'
            elif macro_bearish > macro_bullish * 1.5:
                return 'Trending-Bearish'

        # High CHoCH ratio = ranging/choppy
        if bos_ratio < 0.3:
            return 'Choppy'

        return 'Ranging'

    def analyze_multi_timeframe(
        self,
        chart_data_by_timeframe: Dict[str, Dict],
        current_timeframe: str,
        symbol: str = 'UNKNOWN',
        **kwargs
    ) -> SMCAnalysis:
        """
        Analyze multiple timeframes for SMC structures.

        Args:
            chart_data_by_timeframe: Dict of timeframe -> chart_data
            current_timeframe: Current timeframe being viewed
            symbol: Trading symbol
            **kwargs: Additional parameters for SMC detection

        Returns:
            SMCAnalysis with all timeframe analyses
        """
        analysis = SMCAnalysis(
            symbol=symbol,
            current_timeframe=current_timeframe
        )

        for tf, chart_data in chart_data_by_timeframe.items():
            tf_analysis = self.analyze_timeframe(
                chart_data=chart_data,
                timeframe=tf,
                **kwargs
            )
            analysis.timeframe_analyses[tf] = tf_analysis

        return analysis


__all__ = ['SMCAnalyzer', 'SMCTimeframeAnalysis', 'SMCAnalysis']
