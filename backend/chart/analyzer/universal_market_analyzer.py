"""
Universal Market Analyzer
Complete multi-timeframe market analysis with adaptive timeframe selection

Features:
- Adaptive timeframe selection (only analyzes relevant TFs)
- Integration with all 9 scanners
- HTF bias detection
- LTF confirmation
- Timeframe alignment scoring
- Performance optimized (44-67% faster than analyzing all TFs)

Compatible with:
- swing_scanner.py
- phase_scanner.py
- key_levels_scanner.py
- momentum_scanner.py
- volume_scanner.py
- volatility_scanner.py
- events_scanner.py
- ema_indicator.py
- range_scanner.py

Author: Trading Co-Pilot System
Version: 1.0
"""

from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ============================================================================
# TIMEFRAME MANAGEMENT
# ============================================================================

class Timeframe(Enum):
    """Timeframe hierarchy from lowest to highest"""
    M1 = ("1m", 1, "Scalping")
    M5 = ("5m", 5, "Scalping")
    M15 = ("15m", 15, "Day Trading")
    M30 = ("30m", 30, "Day Trading")
    H1 = ("1h", 60, "Swing Trading")
    H4 = ("4h", 240, "Swing Trading")
    D1 = ("1d", 1440, "Position Trading")
    W1 = ("1w", 10080, "Long-term")
    MN1 = ("1M", 43200, "Investment")
    
    def __init__(self, symbol: str, minutes: int, style: str):
        self.symbol = symbol
        self.minutes = minutes
        self.style = style
    
    @classmethod
    def from_string(cls, tf_string: str) -> 'Timeframe':
        """Convert string to Timeframe enum"""
        for tf in cls:
            if tf.symbol == tf_string:
                return tf
        raise ValueError(f"Unknown timeframe: {tf_string}")
    
    @classmethod
    def get_hierarchy(cls) -> List['Timeframe']:
        """Get all timeframes ordered from lowest to highest"""
        return [cls.M1, cls.M5, cls.M15, cls.M30, cls.H1, cls.H4, cls.D1, cls.W1, cls.MN1]
    
    def is_higher_than(self, other: 'Timeframe') -> bool:
        """Check if this timeframe is higher than another"""
        return self.minutes > other.minutes
    
    def is_lower_than(self, other: 'Timeframe') -> bool:
        """Check if this timeframe is lower than another"""
        return self.minutes < other.minutes


class AdaptiveTimeframeSelector:
    """
    Intelligently selects relevant timeframes based on current trading TF
    
    Rules:
    1. HTF provides directional bias (2-3 levels up, max 24x multiplier)
    2. Current TF is your trading timeframe
    3. LTF provides entry confirmation (1-2 levels down, min 1/4 divider)
    4. Maximum 5 relevant timeframes total
    """
    
    # Predefined optimal configurations
    OPTIMAL_CONFIGS = {
        '1m': {
            'htf': ['5m', '15m'],
            'ltf': [],
            'max_htf_multiplier': 15,
            'reasoning': 'Scalping: Only nearby TFs matter, 15m provides max context'
        },
        '5m': {
            'htf': ['15m', '30m', '1h'],
            'ltf': ['1m'],
            'max_htf_multiplier': 12,
            'reasoning': 'Day trading: Hour bias sufficient, 1m for precision entries'
        },
        '15m': {
            'htf': ['1h', '4h'],
            'ltf': ['5m', '1m'],
            'max_htf_multiplier': 16,
            'reasoning': 'Intraday: 4h provides bias, lower TFs for entry timing'
        },
        '30m': {
            'htf': ['1h', '4h'],
            'ltf': ['15m', '5m'],
            'max_htf_multiplier': 8,
            'reasoning': 'Intraday swing: 4h bias, 15m/5m for entry confirmation'
        },
        '1h': {
            'htf': ['4h', '1d'],
            'ltf': ['30m', '15m'],
            'max_htf_multiplier': 24,
            'reasoning': 'Swing trading: Daily bias, 30m/15m for entry precision'
        },
        '4h': {
            'htf': ['1d', '1w'],
            'ltf': ['1h', '30m'],
            'max_htf_multiplier': 42,
            'reasoning': 'Position trading: Weekly bias, hourly for entry timing'
        },
        '1d': {
            'htf': ['1w', '1M'],
            'ltf': ['4h', '1h'],
            'max_htf_multiplier': 30,
            'reasoning': 'Long-term: Monthly macro context, 4h for entry'
        },
        '1w': {
            'htf': ['1M'],
            'ltf': ['1d', '4h'],
            'max_htf_multiplier': 4,
            'reasoning': 'Long-term: Monthly only, daily for entry'
        },
        '1M': {
            'htf': [],
            'ltf': ['1w', '1d'],
            'max_htf_multiplier': 0,
            'reasoning': 'Investment: No higher TF, weekly for entry'
        }
    }
    
    @classmethod
    def select_relevant_timeframes(
        cls,
        current_timeframe: str,
        include_reasoning: bool = False
    ) -> Dict[str, Any]:
        """
        Select relevant timeframes for analysis
        
        Args:
            current_timeframe: User's trading timeframe
            include_reasoning: Include explanation
        
        Returns:
            Dictionary with htf, current, ltf, all lists
        """
        if current_timeframe not in cls.OPTIMAL_CONFIGS:
            logger.warning(f"No predefined config for {current_timeframe}, using dynamic calculation")
            return cls._calculate_dynamic_selection(current_timeframe, include_reasoning)
        
        config = cls.OPTIMAL_CONFIGS[current_timeframe]
        
        result = {
            'htf': config['htf'],
            'current': [current_timeframe],
            'ltf': config['ltf'],
            'all': config['htf'] + [current_timeframe] + config['ltf'],
            'total_count': len(config['htf']) + 1 + len(config['ltf']),
            'htf_count': len(config['htf']),
            'ltf_count': len(config['ltf'])
        }
        
        if include_reasoning:
            result['reasoning'] = config['reasoning']
            result['max_htf_multiplier'] = config['max_htf_multiplier']
        
        return result
    
    @classmethod
    def _calculate_dynamic_selection(
        cls,
        current_timeframe: str,
        include_reasoning: bool = False
    ) -> Dict[str, Any]:
        """Dynamic calculation for non-standard timeframes"""
        try:
            current = Timeframe.from_string(current_timeframe)
        except ValueError:
            logger.error(f"Invalid timeframe: {current_timeframe}")
            return {
                'htf': [],
                'current': [current_timeframe],
                'ltf': [],
                'all': [current_timeframe],
                'total_count': 1,
                'htf_count': 0,
                'ltf_count': 0
            }
        
        hierarchy = Timeframe.get_hierarchy()
        current_idx = hierarchy.index(current)
        
        htf_list = []
        ltf_list = []
        
        # HTF: Up to 2 levels or 24x multiplier
        for i in range(1, min(3, len(hierarchy) - current_idx)):
            htf = hierarchy[current_idx + i]
            multiplier = htf.minutes / current.minutes
            
            if multiplier <= 24:
                htf_list.append(htf.symbol)
            else:
                break
        
        # LTF: Up to 2 levels or 1/4 divider
        for i in range(1, min(3, current_idx + 1)):
            ltf = hierarchy[current_idx - i]
            divider = current.minutes / ltf.minutes
            
            if divider <= 4:
                ltf_list.append(ltf.symbol)
            else:
                break
        
        result = {
            'htf': htf_list,
            'current': [current_timeframe],
            'ltf': ltf_list,
            'all': htf_list + [current_timeframe] + ltf_list,
            'total_count': len(htf_list) + 1 + len(ltf_list),
            'htf_count': len(htf_list),
            'ltf_count': len(ltf_list)
        }
        
        if include_reasoning:
            result['reasoning'] = 'Dynamically calculated based on TF relationships'
        
        return result
    
    @classmethod
    def get_analysis_priority(cls, current_timeframe: str) -> List[str]:
        """
        Get timeframes in analysis priority order
        Priority: HTF (highest first) → Current → LTF (highest first)
        """
        selection = cls.select_relevant_timeframes(current_timeframe)
        
        # HTF: highest to lowest (reverse)
        htf_ordered = list(reversed(selection['htf']))
        
        # LTF: highest to lowest (already in correct order)
        ltf_ordered = selection['ltf']
        
        return htf_ordered + [current_timeframe] + ltf_ordered


# ============================================================================
# DATA STRUCTURES
# ============================================================================

@dataclass
class TimeframeAnalysis:
    """Analysis results for a single timeframe"""
    timeframe: str
    analyzed_at: datetime = field(default_factory=datetime.now)
    
    # Scanner results
    swings: List[Dict] = field(default_factory=list)
    phases: List[Dict] = field(default_factory=list)
    levels: List[Dict] = field(default_factory=list)
    momentum: List[float] = field(default_factory=list)
    volume_analysis: List[Dict] = field(default_factory=list)
    volatility: Dict = field(default_factory=dict)
    events: List[Dict] = field(default_factory=list)
    consolidation_zones: Dict = field(default_factory=dict)
    emas: Dict = field(default_factory=dict)
    
    # Derived metrics
    trend_direction: str = 'Unknown'
    trend_strength: float = 0.0
    structure_quality: float = 0.0
    
    # Counts
    swings_count: int = 0
    levels_count: int = 0
    events_count: int = 0
    
    def to_dict(self) -> Dict:
        """Convert to dictionary"""
        return {
            'timeframe': self.timeframe,
            'analyzed_at': self.analyzed_at.isoformat(),
            'trend_direction': self.trend_direction,
            'trend_strength': self.trend_strength,
            'structure_quality': self.structure_quality,
            'swings_count': self.swings_count,
            'levels_count': self.levels_count,
            'events_count': self.events_count,
            'has_data': len(self.swings) > 0
        }


@dataclass
class MarketAnalysis:
    """Complete multi-timeframe market analysis"""
    symbol: str
    current_timeframe: str
    analyzed_at: datetime = field(default_factory=datetime.now)
    
    # Timeframe-specific analyses
    timeframe_analyses: Dict[str, TimeframeAnalysis] = field(default_factory=dict)
    
    # Selection info
    selection: Dict = field(default_factory=dict)
    
    # Synthesis results
    htf_bias: Dict = field(default_factory=dict)
    ltf_confirmation: Dict = field(default_factory=dict)
    timeframe_alignment: Dict = field(default_factory=dict)
    
    # Performance metrics
    performance: Dict = field(default_factory=dict)
    
    def get_timeframe(self, timeframe: str) -> Optional[TimeframeAnalysis]:
        """Get analysis for specific timeframe"""
        return self.timeframe_analyses.get(timeframe)
    
    def get_current_timeframe(self) -> Optional[TimeframeAnalysis]:
        """Get current timeframe analysis"""
        return self.timeframe_analyses.get(self.current_timeframe)
    
    def get_htf_analyses(self) -> List[TimeframeAnalysis]:
        """Get higher timeframe analyses (ordered highest to lowest)"""
        if not self.selection or 'htf' not in self.selection:
            return []
        
        htf_tfs = list(reversed(self.selection['htf']))  # Highest first
        return [self.timeframe_analyses[tf] for tf in htf_tfs if tf in self.timeframe_analyses]
    
    def get_ltf_analyses(self) -> List[TimeframeAnalysis]:
        """Get lower timeframe analyses (ordered highest to lowest)"""
        if not self.selection or 'ltf' not in self.selection:
            return []
        
        ltf_tfs = self.selection['ltf']  # Already ordered
        return [self.timeframe_analyses[tf] for tf in ltf_tfs if tf in self.timeframe_analyses]
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for JSON serialization"""
        return {
            'symbol': self.symbol,
            'current_timeframe': self.current_timeframe,
            'analyzed_at': self.analyzed_at.isoformat(),
            'selection': self.selection,
            'htf_bias': self.htf_bias,
            'ltf_confirmation': self.ltf_confirmation,
            'timeframe_alignment': self.timeframe_alignment,
            'performance': self.performance,
            'timeframes': {
                tf: analysis.to_dict() 
                for tf, analysis in self.timeframe_analyses.items()
            }
        }


# ============================================================================
# UNIVERSAL MARKET ANALYZER
# ============================================================================

class UniversalMarketAnalyzer:
    """
    Complete multi-timeframe market analyzer with adaptive timeframe selection
    
    Features:
    - Adaptive timeframe selection (only relevant TFs)
    - Integration with all 9 scanners
    - HTF bias detection
    - LTF confirmation
    - Timeframe alignment scoring
    - Performance optimized (44-67% faster)
    """

    # Candle-based lookback windows (in candles) for context (macro/HTF) and active (micro/current+LTF)
    # Values are approximate midpoints of the recommended ranges:
    # Macro / Context:
    #   15m: 300–500  → 400
    #   1H:  200–300  → 250
    #   4H:  120–200  → 160
    #   1D:   80–150  → 115
    #   1W:   40–80   → 60
    MACRO_CANDLE_LOOKBACK = {
        '15m': 400,
        '1h': 250,
        '4h': 160,
        '1d': 115,
        '1w': 60,
    }

    # Micro / Active:
    #   5m:  50–120  → 80
    #   15m: 40–100  → 70
    #   1H:  30–80   → 55
    #   4H:  20–60   → 40
    #   1D:  10–30   → 20
    MICRO_CANDLE_LOOKBACK = {
        '5m': 80,
        '15m': 70,
        '1h': 55,
        '4h': 40,
        '1d': 20,
    }

    def __init__(self):
        self.selector = AdaptiveTimeframeSelector()
        self._import_scanners()
    
    def _import_scanners(self):
        """Import all scanner modules"""
        # Prefer the new backend.chart.scanners locations, with graceful fallbacks
        try:
            from backend.chart.scanners.swing_scanner import detect_swing_structure
            self.detect_swing_structure = detect_swing_structure
            logger.info("✅ Loaded swing_scanner")
        except ImportError as e:
            logger.warning(f"⚠️ Could not import swing_scanner from backend.chart.scanners: {e}")
            self.detect_swing_structure = None
        
        try:
            from backend.chart.scanners.phase_scanner import detect_market_phases
            self.detect_market_phases = detect_market_phases
            logger.info("✅ Loaded phase_scanner")
        except ImportError as e:
            logger.warning(f"⚠️ Could not import phase_scanner from backend.chart.scanners: {e}")
            self.detect_market_phases = None
        
        try:
            from backend.chart.scanners.key_levels_scanner import detect_key_levels
            self.detect_key_levels = detect_key_levels
            logger.info("✅ Loaded key_levels_scanner")
        except ImportError as e:
            logger.warning(f"⚠️ Could not import key_levels_scanner from backend.chart.scanners: {e}")
            self.detect_key_levels = None
        
        try:
            from backend.chart.scanners.momentum_scanner import calculate_momentum
            self.calculate_momentum = calculate_momentum
            logger.info("✅ Loaded momentum_scanner")
        except ImportError as e:
            logger.warning(f"⚠️ Could not import momentum_scanner from backend.chart.scanners: {e}")
            self.calculate_momentum = None
        
        try:
            from backend.chart.scanners.volume_scanner import calculate_volume_analysis
            self.calculate_volume_analysis = calculate_volume_analysis
            logger.info("✅ Loaded volume_scanner")
        except ImportError as e:
            logger.warning(f"⚠️ Could not import volume_scanner from backend.chart.scanners: {e}")
            self.calculate_volume_analysis = None
        
        try:
            from backend.chart.scanners.volatility_scanner import calculate_volatility_analysis
            self.calculate_volatility_analysis = calculate_volatility_analysis
            logger.info("✅ Loaded volatility_scanner")
        except ImportError as e:
            logger.warning(f"⚠️ Could not import volatility_scanner from backend.chart.scanners: {e}")
            self.calculate_volatility_analysis = None
        
        try:
            from backend.chart.scanners.events_scanner import detect_events
            self.detect_events = detect_events
            logger.info("✅ Loaded events_scanner")
        except ImportError as e:
            logger.warning(f"⚠️ Could not import events_scanner from backend.chart.scanners: {e}")
            self.detect_events = None
        
        try:
            from backend.chart.indicators.ema_indicator import calculate_double_ema
            self.calculate_double_ema = calculate_double_ema
            logger.info("✅ Loaded ema_indicator")
        except ImportError as e:
            logger.warning(f"⚠️ Could not import ema_indicator from backend.chart.indicators: {e}")
            self.calculate_double_ema = None
        
        try:
            from backend.chart.scanners.range_scanner import calculate_consolidation_zones
            self.calculate_consolidation_zones = calculate_consolidation_zones
            logger.info("✅ Loaded range_scanner")
        except ImportError as e:
            logger.warning(f"⚠️ Could not import range_scanner from backend.chart.scanners: {e}")
            self.calculate_consolidation_zones = None
    
    def analyze(
        self,
        chart_data_by_timeframe: Dict[str, Dict],
        current_timeframe: str,
        symbol: str = "UNKNOWN",
        verbose: bool = False,
        print_summary: bool = False
    ) -> MarketAnalysis:
        """
        Complete multi-timeframe market analysis
        
        Args:
            chart_data_by_timeframe: Chart data keyed by timeframe
                Example: {
                    '1h': {'open': [...], 'high': [...], 'low': [...], 'close': [...], 'volume': [...]},
                    '4h': {...},
                    '1d': {...}
                }
            current_timeframe: User's trading timeframe
            symbol: Trading symbol (e.g., 'BTCUSDT')
            verbose: Print detailed progress during analysis (default: False)
            print_summary: Print summary after analysis completes (default: False)
        
        Returns:
            MarketAnalysis object with complete analysis
            
        Note:
            - Analysis data is ALWAYS returned in MarketAnalysis object
            - Console output is OPTIONAL (controlled by verbose and print_summary)
            - Use generate_report() to get formatted text report as string
        """
        start_time = datetime.now()
        
        # Initialize result
        analysis = MarketAnalysis(
            symbol=symbol,
            current_timeframe=current_timeframe
        )
        
        # Select relevant timeframes
        selection = self.selector.select_relevant_timeframes(
            current_timeframe,
            include_reasoning=True
        )
        analysis.selection = selection
        
        if verbose:
            self._print_header(symbol, current_timeframe, selection)
        
        # Get analysis priority order
        priority_order = self.selector.get_analysis_priority(current_timeframe)
        
        # Track performance
        tfs_analyzed = 0
        tfs_skipped = 0
        
        # Analyze each relevant timeframe
        for tf in priority_order:
            if tf not in chart_data_by_timeframe:
                if verbose:
                    logger.warning(f"⚠️ {tf} - No data available, skipping")
                tfs_skipped += 1
                continue
            
            if verbose:
                logger.info(f"📊 Analyzing {tf}...")
            
            # Run all scanners for this timeframe
            tf_analysis = self._analyze_single_timeframe(
                chart_data_by_timeframe[tf],
                tf,
                verbose=verbose
            )
            
            analysis.timeframe_analyses[tf] = tf_analysis
            tfs_analyzed += 1
            
            if verbose:
                logger.info(
                    f"   ✅ Complete - Trend: {tf_analysis.trend_direction} "
                    f"({tf_analysis.trend_strength:.0f}/100), "
                    f"Structure: {tf_analysis.structure_quality:.0f}/100"
                )

        # Recompute trend metrics using candle-count based lookbacks
        self._apply_candle_lookback_for_trend_metrics(
            analysis=analysis,
            chart_data_by_timeframe=chart_data_by_timeframe,
            current_timeframe=current_timeframe,
            selection=selection,
        )

        # Synthesize HTF bias
        if selection['htf']:
            if verbose:
                logger.info(f"\n🔍 Synthesizing HTF bias...")
            analysis.htf_bias = self._synthesize_htf_bias(analysis)
        
        # Check LTF confirmation
        if selection['ltf']:
            if verbose:
                logger.info(f"✅ Checking LTF confirmation...")
            analysis.ltf_confirmation = self._check_ltf_confirmation(analysis)
        
        # Calculate timeframe alignment
        if verbose:
            logger.info(f"🎯 Calculating timeframe alignment...")
        analysis.timeframe_alignment = self._calculate_timeframe_alignment(analysis)
        
        # Performance metrics
        end_time = datetime.now()
        total_possible_tfs = 9
        saved = total_possible_tfs - tfs_analyzed
        
        analysis.performance = {
            'tfs_analyzed': tfs_analyzed,
            'tfs_skipped': tfs_skipped,
            'total_possible': total_possible_tfs,
            'reduction_percent': (saved / total_possible_tfs) * 100,
            'time_taken_ms': int((end_time - start_time).total_seconds() * 1000),
            'message': (
                f"Analyzed {tfs_analyzed}/{total_possible_tfs} timeframes "
                f"({saved} skipped = {(saved/total_possible_tfs)*100:.0f}% reduction)"
            )
        }
        
        if verbose:
            self._print_summary(analysis)
        elif print_summary:
            self._print_summary(analysis)
        
        return analysis
    
    def _analyze_single_timeframe(
        self,
        chart_data: Dict,
        timeframe: str,
        verbose: bool = False
    ) -> TimeframeAnalysis:
        """Run all scanners for a single timeframe"""
        
        tf_analysis = TimeframeAnalysis(timeframe=timeframe)
        
        try:
            # 1. EMAs (needed by phase scanner)
            if self.calculate_double_ema:
                if verbose:
                    logger.debug(f"     → Calculating EMAs...")
                tf_analysis.emas = self.calculate_double_ema(chart_data)
            
            # 2. Consolidation zones (needed by phase scanner)
            if self.calculate_consolidation_zones:
                if verbose:
                    logger.debug(f"     → Detecting consolidation zones...")
                tf_analysis.consolidation_zones = self.calculate_consolidation_zones(chart_data)
            
            # 3. Swings
            if self.detect_swing_structure:
                if verbose:
                    logger.debug(f"     → Detecting swings...")
                tf_analysis.swings = self.detect_swing_structure(
                    chart_data,
                    timeframe=timeframe,
                    sensitivity_factor=1.0
                )
                tf_analysis.swings_count = len(tf_analysis.swings)
            
            # 4. Phases
            if self.detect_market_phases:
                if verbose:
                    logger.debug(f"     → Detecting market phases...")
                tf_analysis.phases = self.detect_market_phases(
                    chart_data,
                    ema_data=tf_analysis.emas,
                    consolidation_zones=tf_analysis.consolidation_zones
                )
            
            # 5. Key levels
            if self.detect_key_levels:
                if verbose:
                    logger.debug(f"     → Detecting key levels...")
                tf_analysis.levels = self.detect_key_levels(chart_data)
                tf_analysis.levels_count = len(tf_analysis.levels)
            
            # 6. Momentum
            if self.calculate_momentum:
                if verbose:
                    logger.debug(f"     → Calculating momentum...")
                tf_analysis.momentum = self.calculate_momentum(chart_data, timeframe)
            
            # 7. Volume
            if self.calculate_volume_analysis:
                if verbose:
                    logger.debug(f"     → Analyzing volume...")
                tf_analysis.volume_analysis = self.calculate_volume_analysis(chart_data)
            
            # 8. Volatility
            if self.calculate_volatility_analysis:
                if verbose:
                    logger.debug(f"     → Calculating volatility...")
                tf_analysis.volatility = self.calculate_volatility_analysis(chart_data)
            
            # 9. Events
            if self.detect_events:
                if verbose:
                    logger.debug(f"     → Detecting events...")

                # Extract zones array from consolidation_zones dict
                consolidation_zones_array = []
                if tf_analysis.consolidation_zones:
                    if isinstance(tf_analysis.consolidation_zones, dict):
                        consolidation_zones_array = tf_analysis.consolidation_zones.get('zones', [])
                    elif isinstance(tf_analysis.consolidation_zones, list):
                        consolidation_zones_array = tf_analysis.consolidation_zones

                events_result = self.detect_events(
                    chart_data,
                    precomputed_swings=tf_analysis.swings,
                    precomputed_phases=tf_analysis.phases,
                    precomputed_consolidation=consolidation_zones_array
                )
                # detect_events returns a dict with 'eventDetails' key
                if isinstance(events_result, dict):
                    # Try both 'eventDetails' (new format) and 'events' (legacy)
                    tf_analysis.events = events_result.get('eventDetails', events_result.get('events', []))
                else:
                    tf_analysis.events = events_result if isinstance(events_result, list) else []
                tf_analysis.events_count = len(tf_analysis.events)
            
            # Calculate derived metrics
            tf_analysis.trend_direction = self._calculate_trend_direction(tf_analysis.swings)
            tf_analysis.trend_strength = self._calculate_trend_strength(tf_analysis.phases)
            tf_analysis.structure_quality = self._calculate_structure_quality(tf_analysis.swings)
            
        except Exception as e:
            logger.error(f"Error analyzing {timeframe}: {e}", exc_info=True)
        
        return tf_analysis
    
    def _synthesize_htf_bias(self, analysis: MarketAnalysis) -> Dict:
        """Synthesize higher timeframe bias"""
        
        htf_analyses = analysis.get_htf_analyses()
        
        if not htf_analyses:
            return {
                'direction': 'Unknown',
                'confidence': 0,
                'alignment': 0,
                'source_timeframe': None,
                'supporting_tfs': [],
                'message': 'No higher timeframe data available'
            }
        
        # Highest TF is leader
        leader = htf_analyses[0]
        leader_direction = leader.trend_direction
        leader_strength = leader.trend_strength
        
        # Check agreement from other HTFs
        agreeing = 0
        supporting_tfs = []
        
        for tf_analysis in htf_analyses:
            if tf_analysis.trend_direction == leader_direction:
                agreeing += 1
                supporting_tfs.append(tf_analysis.timeframe)
        
        alignment = agreeing / len(htf_analyses)
        
        # Determine strength description
        if alignment >= 0.75:
            strength_desc = "strong"
        elif alignment >= 0.5:
            strength_desc = "moderate"
        else:
            strength_desc = "weak"
        
        return {
            'direction': leader_direction,
            'confidence': leader_strength / 100.0,
            'alignment': alignment,
            'source_timeframe': leader.timeframe,
            'supporting_tfs': supporting_tfs,
            'agreeing_count': agreeing,
            'total_count': len(htf_analyses),
            'message': (
                f"HTF bias is {strength_desc} {leader_direction} "
                f"(led by {leader.timeframe}, {agreeing}/{len(htf_analyses)} HTFs agree)"
            )
        }
    
    def _check_ltf_confirmation(self, analysis: MarketAnalysis) -> Dict:
        """
        Check lower timeframe confirmation.

        Returns two separate signals:
        - alignment: fraction of LTFs whose trend_direction matches the current TF
        - confidence: average trend_strength (0-1) of the agreeing LTFs
        """
        
        current_tf_analysis = analysis.get_current_timeframe()
        ltf_analyses = analysis.get_ltf_analyses()
        
        if not current_tf_analysis or not ltf_analyses:
            return {
                'confirmed': False,
                'alignment': 0,
                'confidence': 0,
                'message': 'No lower timeframe data available'
            }
        
        current_direction = current_tf_analysis.trend_direction
        
        if not current_direction or current_direction == 'Unknown':
            return {
                'confirmed': False,
                'alignment': 0,
                'confidence': 0,
                'message': 'Current timeframe trend unclear'
            }
        
        # Check how many LTFs agree with current TF, and how strong those signals are
        agreeing = 0
        agreeing_strengths: List[float] = []
        ltf_directions = []
        
        for tf_analysis in ltf_analyses:
            agrees = tf_analysis.trend_direction == current_direction
            ltf_directions.append({
                'timeframe': tf_analysis.timeframe,
                'direction': tf_analysis.trend_direction,
                'agrees': agrees
            })
            
            if agrees:
                agreeing += 1
                # Normalize trend_strength (0-100) to 0-1
                agreeing_strengths.append(tf_analysis.trend_strength / 100.0)
        
        # Alignment: fraction of LTFs that agree with the current TF direction
        alignment = agreeing / len(ltf_analyses)
        
        # Confidence: average strength of agreeing LTF trends (0-1)
        confidence = sum(agreeing_strengths) / len(agreeing_strengths) if agreeing_strengths else 0.0
        
        return {
            'confirmed': alignment >= 0.5,
            'alignment': alignment,
            'confidence': confidence,
            'current_direction': current_direction,
            'ltf_directions': ltf_directions,
            'agreeing_count': agreeing,
            'total_count': len(ltf_analyses),
            'message': (
                f"LTF confirmation: {agreeing}/{len(ltf_analyses)} timeframes "
                f"{'confirm' if alignment >= 0.5 else 'conflict with'} "
                f"{current_direction} trend"
            )
        }
    
    def _calculate_timeframe_alignment(self, analysis: MarketAnalysis) -> Dict:
        """
        Calculate overall timeframe alignment with weighted confidence

        HTF trends carry more weight than LTF trends:
        - HTF (highest): 3.0x weight
        - HTF (other): 2.0x weight
        - Current TF: 1.5x weight
        - LTF: 1.0x weight
        """

        all_analyses = list(analysis.timeframe_analyses.values())

        if not all_analyses:
            return {
                'score': 0,
                'status': 'No data',
                'dominant_direction': 'Unknown',
                'weighted_confidence': 0,
                'timeframes_analyzed': 0,
                'direction_breakdown': {},
                'message': 'No timeframe data available'
            }

        # Get categorized timeframes
        htf_analyses = analysis.get_htf_analyses()
        current_tf = analysis.get_current_timeframe()
        ltf_analyses = analysis.get_ltf_analyses()

        # Calculate weighted scores for each direction
        direction_weights = {}  # {direction: total_weight}
        direction_strengths = {}  # {direction: [strength_values]}
        total_weight = 0

        # HTF (highest gets 3x, others get 2x)
        for i, tf_analysis in enumerate(htf_analyses):
            weight = 3.0 if i == 0 else 2.0  # Highest HTF gets most weight
            direction = tf_analysis.trend_direction
            strength = tf_analysis.trend_strength / 100.0  # Normalize to 0-1

            if direction not in direction_weights:
                direction_weights[direction] = 0
                direction_strengths[direction] = []

            direction_weights[direction] += weight * strength
            direction_strengths[direction].append(strength)
            total_weight += weight

        # Current TF (1.5x weight)
        if current_tf:
            weight = 1.5
            direction = current_tf.trend_direction
            strength = current_tf.trend_strength / 100.0

            if direction not in direction_weights:
                direction_weights[direction] = 0
                direction_strengths[direction] = []

            direction_weights[direction] += weight * strength
            direction_strengths[direction].append(strength)
            total_weight += weight

        # LTF (1.0x weight)
        for tf_analysis in ltf_analyses:
            weight = 1.0
            direction = tf_analysis.trend_direction
            strength = tf_analysis.trend_strength / 100.0

            if direction not in direction_weights:
                direction_weights[direction] = 0
                direction_strengths[direction] = []

            direction_weights[direction] += weight * strength
            direction_strengths[direction].append(strength)
            total_weight += weight

        # Find dominant direction based on weighted scores
        if direction_weights:
            dominant_direction = max(direction_weights.items(), key=lambda x: x[1])[0]
            dominant_weight = direction_weights[dominant_direction]
        else:
            dominant_direction = 'Unknown'
            dominant_weight = 0

        # Calculate alignment score (0-1)
        alignment_score = dominant_weight / total_weight if total_weight > 0 else 0

        # Calculate weighted confidence (average strength of dominant direction)
        if dominant_direction in direction_strengths and direction_strengths[dominant_direction]:
            weighted_confidence = sum(direction_strengths[dominant_direction]) / len(direction_strengths[dominant_direction])
        else:
            weighted_confidence = 0

        # Determine status
        if alignment_score >= 0.7:
            status = 'Strong Alignment'
        elif alignment_score >= 0.5:
            status = 'Moderate Alignment'
        elif alignment_score >= 0.35:
            status = 'Mixed Signals'
        else:
            status = 'Conflicting Signals'

        # Count timeframes per direction (for display)
        direction_breakdown = {}
        for tf_analysis in all_analyses:
            direction = tf_analysis.trend_direction
            direction_breakdown[direction] = direction_breakdown.get(direction, 0) + 1

        return {
            'score': alignment_score,
            'weighted_confidence': weighted_confidence,
            'status': status,
            'dominant_direction': dominant_direction,
            'timeframes_analyzed': len(all_analyses),
            'direction_breakdown': direction_breakdown,
            'direction_weights': {k: v/total_weight if total_weight > 0 else 0 for k, v in direction_weights.items()},
            'message': (
                f"{status}: {dominant_direction} with {alignment_score:.1%} weighted alignment "
                f"(confidence: {weighted_confidence:.1%})"
            )
        }
    
    def _calculate_trend_direction(self, swings: List[Dict]) -> str:
        """
        Calculate trend direction from swings

        Uses adaptive lookback:
        - If < 10 swings: use all swings
        - If 10-20 swings: use last 8 swings (medium-term trend)
        - If > 20 swings: use last 12 swings (captures more structure)

        This prevents recent noise from overriding the broader trend.
        """
        if not swings or len(swings) < 4:
            return 'Unknown'

        # Adaptive lookback based on total swings
        total_swings = len(swings)
        if total_swings < 10:
            lookback = total_swings  # Use all swings
        elif total_swings < 20:
            lookback = 8  # Medium-term view
        else:
            lookback = 12  # Broader view for larger datasets

        recent = swings[-lookback:]
        structures = [s.get('structure', '') for s in recent]

        hh_hl = structures.count('HH') + structures.count('HL')
        lh_ll = structures.count('LH') + structures.count('LL')

        # Require stronger conviction with more data
        if hh_hl > lh_ll * 1.2:  # 20% margin
            return 'Bullish'
        elif lh_ll > hh_hl * 1.2:
            return 'Bearish'
        else:
            return 'Neutral'
    
    def _calculate_trend_strength(self, phases: List[Dict]) -> float:
        """
        Calculate trend strength from phases

        Uses weighted average of recent phases:
        - Most recent phase: 50% weight
        - Previous 2-3 phases: 30% weight
        - Earlier phases: 20% weight

        This provides more stable strength readings that don't swing
        wildly based on a single phase transition.
        """
        if not phases:
            return 0.0

        # Single phase: use its confidence
        if len(phases) == 1:
            return phases[-1].get('confidence', 0.5) * 100

        # Multiple phases: weighted average
        total_phases = len(phases)

        if total_phases <= 3:
            # Use last 1-3 phases with simple average
            recent_phases = phases[-3:]
            confidences = [p.get('confidence', 0.5) for p in recent_phases]
            avg_confidence = sum(confidences) / len(confidences)
            return avg_confidence * 100
        else:
            # Weighted average: recent phases matter more
            most_recent = phases[-1].get('confidence', 0.5) * 0.5  # 50% weight
            recent_2_3 = sum([phases[-i].get('confidence', 0.5) for i in range(2, min(4, total_phases + 1))]) / min(2, total_phases - 1) * 0.3  # 30% weight
            earlier = sum([p.get('confidence', 0.5) for p in phases[:-3]]) / max(1, len(phases) - 3) * 0.2  # 20% weight

            weighted_confidence = most_recent + recent_2_3 + earlier
            return weighted_confidence * 100
    
    def _calculate_structure_quality(self, swings: List[Dict]) -> float:
        """Calculate structure quality from swings"""
        if not swings:
            return 0.0
        
        # Check for alternating swings
        alternating = True
        for i in range(1, len(swings)):
            if swings[i].get('type') == swings[i-1].get('type'):
                alternating = False
                break
        
        # Average confidence
        confidences = [s.get('confidence', 0.5) for s in swings]
        avg_confidence = sum(confidences) / len(confidences) if confidences else 0
        
        # Quality score
        quality = avg_confidence * (1.0 if alternating else 0.7)
        
        return quality * 100

    def _get_timeframe_role(self, tf: str, current_timeframe: str, selection: Dict) -> str:
        """
        Get logical role of timeframe for lookback purposes:
        - 'htf': higher timeframes (context / macro)
        - 'current': current trading timeframe
        - 'ltf': lower timeframes (active / micro)
        - 'other': anything else (no special lookback applied)
        """
        if tf == current_timeframe:
            return 'current'

        if selection:
            if 'htf' in selection and tf in selection['htf']:
                return 'htf'
            if 'ltf' in selection and tf in selection['ltf']:
                return 'ltf'

        return 'other'

    def _get_macro_lookback_candles(self, timeframe: str) -> Optional[int]:
        """Get macro/context candle lookback for a given timeframe, if configured."""
        return self.MACRO_CANDLE_LOOKBACK.get(timeframe)

    def _get_micro_lookback_candles(self, timeframe: str) -> Optional[int]:
        """Get micro/active candle lookback for a given timeframe, if configured."""
        return self.MICRO_CANDLE_LOOKBACK.get(timeframe)

    def _apply_candle_lookback_for_trend_metrics(
        self,
        analysis: MarketAnalysis,
        chart_data_by_timeframe: Dict[str, Dict],
        current_timeframe: str,
        selection: Dict,
    ) -> None:
        """
        Recompute trend_direction, trend_strength, and structure_quality
        using *candle-count* based lookbacks instead of pure swing-count lookbacks.

        - HTFs use MACRO_CANDLE_LOOKBACK (context window)
        - Current TF and LTFs use MICRO_CANDLE_LOOKBACK (active window)
        """
        if not analysis.timeframe_analyses:
            return

        for tf, tf_analysis in analysis.timeframe_analyses.items():
            role = self._get_timeframe_role(tf, current_timeframe, selection)

            # Decide which lookback table to use
            if role == 'htf':
                lookback_candles = self._get_macro_lookback_candles(tf)
            elif role in ('current', 'ltf'):
                lookback_candles = self._get_micro_lookback_candles(tf)
            else:
                continue

            if not lookback_candles or lookback_candles <= 0:
                continue

            chart_data = chart_data_by_timeframe.get(tf)
            if not chart_data or 'close' not in chart_data:
                continue

            total_candles = len(chart_data['close'])
            if total_candles == 0:
                continue

            cutoff_index = max(0, total_candles - lookback_candles)

            # Filter swings and phases to those within the candle lookback window
            swings_for_trend = [
                s for s in (tf_analysis.swings or [])
                if isinstance(s, dict) and s.get('index', -1) >= cutoff_index
            ]

            phases_for_trend = [
                p for p in (tf_analysis.phases or [])
                if isinstance(p, dict) and p.get('endIndex', -1) >= cutoff_index
            ]

            # Recompute derived metrics based on filtered data
            try:
                tf_analysis.trend_direction = self._calculate_trend_direction(swings_for_trend)
                tf_analysis.trend_strength = self._calculate_trend_strength(phases_for_trend)
                tf_analysis.structure_quality = self._calculate_structure_quality(swings_for_trend)
            except Exception as e:
                logger.warning(f"Failed to apply candle lookback for {tf}: {e}")
    
    def _print_header(self, symbol: str, current_tf: str, selection: Dict):
        """Print analysis header"""
        print("\n" + "=" * 80)
        print("UNIVERSAL MARKET ANALYZER")
        print("=" * 80)
        print(f"Symbol: {symbol}")
        print(f"Current Timeframe: {current_tf}")
        print(f"Reasoning: {selection.get('reasoning', 'N/A')}")
        print(f"Relevant Timeframes: {selection['all']}")
        print(f"Total TFs to Analyze: {selection['total_count']} (vs 9 if analyzing all)")
        print(f"HTF: {selection['htf']} | LTF: {selection['ltf']}")
        print("=" * 80 + "\n")
    
    def _print_summary(self, analysis: MarketAnalysis):
        """Print analysis summary"""
        print("\n" + "=" * 80)
        print("ANALYSIS SUMMARY")
        print("=" * 80)
        
        # Current timeframe
        current = analysis.get_current_timeframe()
        if current:
            print(f"\n📊 CURRENT TIMEFRAME ({analysis.current_timeframe}):")
            print(f"   Trend: {current.trend_direction} ({current.trend_strength:.0f}/100)")
            print(f"   Structure Quality: {current.structure_quality:.0f}/100")
            print(f"   Swings: {current.swings_count}, Levels: {current.levels_count}, Events: {current.events_count}")
        
        # HTF bias
        if analysis.htf_bias:
            print(f"\n🔍 HIGHER TIMEFRAME BIAS:")
            print(f"   {analysis.htf_bias['message']}")
            print(f"   Confidence: {analysis.htf_bias['confidence']:.1%}")
            print(f"   Alignment: {analysis.htf_bias['alignment']:.1%}")
        
        # LTF confirmation
        if analysis.ltf_confirmation:
            print(f"\n✅ LOWER TIMEFRAME CONFIRMATION:")
            print(f"   {analysis.ltf_confirmation['message']}")
            if 'alignment' in analysis.ltf_confirmation:
                print(f"   Alignment: {analysis.ltf_confirmation['alignment']:.1%}")
            print(f"   Confidence: {analysis.ltf_confirmation['confidence']:.1%}")
        
        # Overall alignment
        if analysis.timeframe_alignment:
            print(f"\n🎯 TIMEFRAME ALIGNMENT:")
            print(f"   {analysis.timeframe_alignment['message']}")
            print(f"   Weighted Score: {analysis.timeframe_alignment['score']:.1%}")
            if 'direction_weights' in analysis.timeframe_alignment:
                print(f"   Direction Weights: {', '.join([f'{k}: {v:.1%}' for k, v in analysis.timeframe_alignment['direction_weights'].items()])}")
        
        # Performance
        if analysis.performance:
            print(f"\n⚡ PERFORMANCE:")
            print(f"   {analysis.performance['message']}")
            print(f"   Time Taken: {analysis.performance['time_taken_ms']}ms")
        
        print("\n" + "=" * 80 + "\n")
    
    def generate_report(self, analysis: MarketAnalysis) -> str:
        """Generate detailed text report"""
        lines = []
        
        lines.append("=" * 80)
        lines.append("MULTI-TIMEFRAME ANALYSIS REPORT")
        lines.append("=" * 80)
        lines.append(f"Symbol: {analysis.symbol}")
        lines.append(f"Generated: {analysis.analyzed_at.strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append("")
        
        # Current timeframe
        current = analysis.get_current_timeframe()
        if current:
            lines.append(f"📊 CURRENT TIMEFRAME: {analysis.current_timeframe}")
            lines.append(f"   Trend: {current.trend_direction} ({current.trend_strength:.0f}/100)")
            lines.append(f"   Structure Quality: {current.structure_quality:.0f}/100")
            lines.append("")
        
        # HTF bias
        if analysis.htf_bias and analysis.htf_bias.get('source_timeframe'):
            lines.append("🔍 HIGHER TIMEFRAME BIAS:")
            lines.append(f"   {analysis.htf_bias['message']}")
            lines.append("")
        
        # LTF confirmation
        if analysis.ltf_confirmation and analysis.ltf_confirmation.get('total_count', 0) > 0:
            lines.append("✅ LOWER TIMEFRAME CONFIRMATION:")
            lines.append(f"   {analysis.ltf_confirmation['message']}")
            lines.append("")
        
        # Alignment
        if analysis.timeframe_alignment:
            lines.append("🎯 TIMEFRAME ALIGNMENT:")
            lines.append(f"   {analysis.timeframe_alignment['message']}")
            lines.append("")
        
        # All timeframes
        lines.append("📈 ALL ANALYZED TIMEFRAMES:")
        lines.append("")
        
        # Get all TFs in order
        all_tfs = []
        
        # HTF (highest to lowest)
        htf_analyses = analysis.get_htf_analyses()
        for tf_analysis in htf_analyses:
            all_tfs.append((tf_analysis, '↑'))
        
        # Current
        current = analysis.get_current_timeframe()
        if current:
            all_tfs.append((current, '→'))
        
        # LTF (highest to lowest)
        ltf_analyses = analysis.get_ltf_analyses()
        for tf_analysis in ltf_analyses:
            all_tfs.append((tf_analysis, '↓'))
        
        for tf_analysis, marker in all_tfs:
            lines.append(
                f"   {marker} {tf_analysis.timeframe:>4} | "
                f"Trend: {tf_analysis.trend_direction:>8} | "
                f"Strength: {tf_analysis.trend_strength:>3.0f}/100 | "
                f"Structure: {tf_analysis.structure_quality:>3.0f}/100 | "
                f"Swings: {tf_analysis.swings_count:>3} | "
                f"Levels: {tf_analysis.levels_count:>3}"
            )
        
        lines.append("")
        lines.append("=" * 80)
        
        return "\n".join(lines)


# ============================================================================
# CONVENIENCE FUNCTIONS
# ============================================================================

def quick_analyze(
    chart_data_by_timeframe: Dict[str, Dict],
    current_timeframe: str,
    symbol: str = "UNKNOWN",
    verbose: bool = False
) -> MarketAnalysis:
    """
    Quick analysis with default settings (no console output by default)
    
    Args:
        chart_data_by_timeframe: Chart data by timeframe
        current_timeframe: Current trading timeframe
        symbol: Trading symbol
        verbose: Print progress (default: False)
    
    Returns:
        MarketAnalysis object
        
    Example:
        analysis = quick_analyze(chart_data, '1h', 'BTCUSDT')
        print(f"HTF Bias: {analysis.htf_bias['direction']}")
    """
    analyzer = UniversalMarketAnalyzer()
    return analyzer.analyze(chart_data_by_timeframe, current_timeframe, symbol, verbose=verbose)


def get_relevant_timeframes(current_timeframe: str) -> Dict[str, List[str]]:
    """
    Get relevant timeframes for a given trading timeframe
    
    Args:
        current_timeframe: Trading timeframe
    
    Returns:
        Dictionary with htf, current, ltf lists
    """
    return AdaptiveTimeframeSelector.select_relevant_timeframes(current_timeframe)


# ============================================================================
# MAIN / EXAMPLE USAGE
# ============================================================================

if __name__ == "__main__":
    # Example usage
    print("Universal Market Analyzer - Example\n")
    
    # Example 1: Show relevant timeframes for different trading styles
    print("=" * 80)
    print("RELEVANT TIMEFRAMES BY TRADING STYLE")
    print("=" * 80 + "\n")
    
    for tf in ['1m', '5m', '15m', '1h', '4h', '1d']:
        selection = get_relevant_timeframes(tf)
        print(f"{tf} Trading:")
        print(f"  HTF: {selection['htf']}")
        print(f"  LTF: {selection['ltf']}")
        print(f"  Total: {selection['total_count']} timeframes")
        print(f"  Reasoning: {selection.get('reasoning', 'N/A')}")
        print()
    
    # Example 2: Analyze market (with dummy data)
    print("=" * 80)
    print("EXAMPLE ANALYSIS (with dummy data)")
    print("=" * 80 + "\n")
    
    # Create dummy chart data
    dummy_chart_data = {
        'open': [50000] * 100,
        'high': [50100] * 100,
        'low': [49900] * 100,
        'close': [50050] * 100,
        'volume': [1000] * 100
    }
    
    # Provide data for relevant timeframes
    chart_data_by_timeframe = {
        '4h': dummy_chart_data.copy(),
        '1d': dummy_chart_data.copy(),
        '1h': dummy_chart_data.copy(),
        '30m': dummy_chart_data.copy(),
        '15m': dummy_chart_data.copy()
    }
    
    # Analyze
    analyzer = UniversalMarketAnalyzer()
    analysis = analyzer.analyze(
        chart_data_by_timeframe=chart_data_by_timeframe,
        current_timeframe='1h',
        symbol='BTCUSDT',
        verbose=True
    )
    
    # Generate report
    report = analyzer.generate_report(analysis)
    print(report)
    
    # Access specific data
    print("\n" + "=" * 80)
    print("ACCESSING ANALYSIS DATA")
    print("=" * 80 + "\n")
    
    # Get current timeframe analysis
    current = analysis.get_current_timeframe()
    if current:
        print(f"Current TF ({analysis.current_timeframe}):")
        print(f"  Trend: {current.trend_direction}")
        print(f"  Swings detected: {current.swings_count}")
        print(f"  Levels detected: {current.levels_count}")
    
    # Get HTF bias
    if analysis.htf_bias:
        print(f"\nHTF Bias:")
        print(f"  Direction: {analysis.htf_bias['direction']}")
        print(f"  Confidence: {analysis.htf_bias['confidence']:.1%}")
    
    # Convert to dict for JSON
    analysis_dict = analysis.to_dict()
    print(f"\nAnalysis can be serialized to JSON ({len(str(analysis_dict))} chars)")
