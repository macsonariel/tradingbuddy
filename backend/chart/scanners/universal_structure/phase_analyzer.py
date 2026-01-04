"""
Phase Analyzer - Enhanced with Swing Fallback
Determines market phases from structural events with swing context

Processing Chain:
    swing_scanner.py -> event_scanner.py -> phase_analyzer.py
    
    Scanner: Raw swing points (H, HH, HL, L, LL, LH)
    Event Scanner: Structural events (BOS/CHoCH)
    Phase Analyzer: Market phases (uptrend/downtrend/ranging)

Phase Classification Strategy:
    PRIMARY: Use BOS/CHoCH events (most reliable)
    FALLBACK: Analyze swing patterns when events are sparse
    
    This dual approach ensures:
    - High confidence when events are present
    - Still functional during quiet periods
    - Smooth transitions between modes

Author: TradingBuddy
Version: 2.0 (Enhanced with Swing Fallback)
"""

from typing import Dict, List, Optional, Any, Tuple
import logging
from dataclasses import dataclass, asdict
from enum import Enum
import json
from collections import defaultdict
from datetime import datetime

logger = logging.getLogger(__name__)


class Phase(Enum):
    """Market phase types - includes NEUTRAL for insufficient data"""
    UPTREND = "mark-up"
    DOWNTREND = "mark-down"
    RANGING = "range"
    NEUTRAL = "neutral"  # Insufficient data to determine phase
    UNKNOWN = "unknown"


@dataclass
class PhaseSegment:
    """Represents a continuous market phase"""
    phase: Phase
    tf: str
    start_timestamp: int
    end_timestamp: Optional[int] = None
    confidence: float = 0.0
    
    # Supporting metrics
    bos_count: int = 0
    choch_count: int = 0
    bullish_events: int = 0
    bearish_events: int = 0
    
    # Price metrics
    highest_price: Optional[float] = None
    lowest_price: Optional[float] = None

    # Origin tracking - the price level where this phase started
    origin_high: Optional[float] = None  # Highest price at phase origin
    origin_low: Optional[float] = None   # Lowest price at phase origin

    # Detection method
    detection_method: str = "events"  # "events" or "swings"
    
    # Metadata
    segment_id: str = ""
    notes: str = ""
    
    def __post_init__(self):
        if not self.segment_id:
            self.segment_id = f"{self.tf}_{self.phase.value}_{self.start_timestamp}"
    
    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        data['phase'] = self.phase.value
        return data
    
    @property
    def duration(self) -> Optional[int]:
        if self.end_timestamp is None:
            return None
        return self.end_timestamp - self.start_timestamp
    
    @property
    def is_active(self) -> bool:
        return self.end_timestamp is None


@dataclass
class PhaseAnalyzerConfig:
    """Configuration for phase analyzer - simplified for 3 phases: UPTREND, DOWNTREND, RANGING"""

    # Analysis windows
    lookback_window: int = 10  # Events to analyze (increased for stability)
    swing_lookback_window: int = 15  # Swings to analyze when falling back

    # Confidence thresholds
    confidence_threshold: float = 0.55  # Minimum confidence for phase detection (raised)

    # ============================================================================
    # MINIMUM DATA REQUIREMENTS FOR PHASE DECISION
    # Prevents false signals from phases with too little data
    # ============================================================================
    min_candles_for_phase: int = 30  # Minimum candles before deciding phase (increased from 20)
    min_events_for_phase: int = 3  # Minimum BOS/CHoCH events needed
    min_swings_for_phase: int = 7  # Minimum swing points for swing-based (increased from 5)
    min_volume_samples: int = 5  # Minimum volume data points (optional)
    min_momentum_samples: int = 3  # Minimum momentum candles (optional)
    require_volume_data: bool = False  # Volume is OPTIONAL enhancement
    require_momentum_data: bool = False  # Momentum is OPTIONAL enhancement
    require_swing_data: bool = False  # Swings are fallback, not required
    neutral_confidence: float = 0.30  # Confidence score for NEUTRAL phase

    # Phase detection rules (EVENT-BASED) - Made stricter
    uptrend_bos_ratio: float = 0.55  # 55% bullish events for uptrend
    downtrend_bos_ratio: float = 0.55  # 55% bearish events for downtrend
    ranging_choch_threshold: float = 0.30  # 30% CHoCH suggests ranging

    # Phase detection rules (SWING-BASED FALLBACK)
    swing_uptrend_ratio: float = 0.55  # 55% HH+HL for uptrend
    swing_downtrend_ratio: float = 0.55  # 55% LL+LH for downtrend

    # Event scarcity detection
    min_events_for_primary: int = 3  # Minimum events for event-based (raised)
    event_recency_window: int = 7200  # 2 hour window

    # Phase management - CRITICAL for avoiding short false phases
    min_phase_duration: int = 900  # 15 minutes minimum phase duration (raised from 5min)
    min_phase_events: int = 2  # Minimum events before phase can change
    merge_similar_phases: bool = True

    # Volume & Momentum Enhancement
    use_volume_confirmation: bool = True
    use_momentum_confirmation: bool = True
    volume_spike_threshold: float = 2.0  # 2x average volume = spike
    high_volume_threshold: float = 1.5  # 1.5x average = high volume
    volume_momentum_alignment_bonus: float = 0.10  # Bonus when vol+mom align
    # DISABLED: Immediate volume trigger was overriding structural analysis
    # Momentum candles alone should NOT determine phase - structure first!
    enable_immediate_volume_trigger: bool = False  # DISABLED - can cause false phase triggers
    # Immediate momentum confirmation threshold (0-1) used alongside immediate volume spikes
    immediate_momentum_confirmation: float = 0.70
    immediate_volume_spike_threshold: float = 3.0  # For extreme moves
    min_momentum_candles: int = 3
    momentum_candle_lookback: int = 10
    momentum_candle_body_ratio: float = 0.70

    # Trend Exhaustion Detection - for ranging detection
    detect_exhaustion: bool = True
    exhaustion_no_new_event_periods: int = 3
    exhaustion_momentum_threshold: float = 0.25
    exhaustion_volume_drop_threshold: float = 0.6

    # RANGING DETECTION - Key for natural market cycle
    choch_triggers_range: bool = True  # CHoCH breaks trend -> range
    range_balance_threshold: float = 0.15  # 15% difference = balanced = ranging
    min_choch_for_range: int = 1

    # RECENCY WEIGHTING - Faster phase transitions
    # When transitioning FROM ranging, recent events should dominate
    use_recency_weighting: bool = True  # Enable recency weighting
    recency_weight_factor: float = 2.0  # Recent events weighted 2x more
    recency_half_window: int = 3  # Last N events get full weight, older events decay
    
    # Fast transition from ranging - use smaller effective window
    fast_transition_from_ranging: bool = True
    ranging_exit_window: int = 4  # When exiting ranging, only look at last N events
    ranging_exit_bos_threshold: int = 2  # Need N consecutive same-direction BOS to exit ranging

    # ============================================================================
    # NEUTRAL AS TRANSITION STATE
    # Instead of jumping directly TREND -> RANGING, use NEUTRAL as decision phase
    # Flow: TREND -> NEUTRAL (CHoCH) -> RANGING (if no follow-through) or TREND (if confirmed)
    # ============================================================================
    use_neutral_transition: bool = True  # Enable NEUTRAL as transition state
    neutral_decision_events: int = 3  # Events to wait before deciding next phase
    neutral_confirmation_bos: int = 2  # BOS needed to confirm new trend from neutral
    neutral_to_range_choch: int = 2  # CHoCH count that confirms ranging from neutral
    trend_exhaustion_to_neutral: bool = True  # Go to NEUTRAL when trend shows exhaustion
    range_breakout_to_neutral: bool = True  # Go to NEUTRAL on range breakout, then confirm
    
    # NEUTRAL TEMPORARY LIMITS - Neutral should not persist, force decision
    neutral_max_events: int = 5  # Max events to stay neutral before forcing decision
    neutral_force_trend_bias: bool = True  # When forcing, use slight bias to pick trend vs range
    
    # ============================================================================
    # TIMEFRAME SCALING - Lower TFs generate more events, need larger windows
    # Daily is the baseline (scale_factor = 1.0), lower TFs scale up
    # ============================================================================
    use_timeframe_scaling: bool = True  # Scale parameters based on timeframe
    tf_scale_base: str = "1d"  # Baseline timeframe (scale_factor = 1.0)

    # Output
    verbose: bool = False


class PhaseAnalyzer:
    """
    Analyzes structural events to determine market phases
    Falls back to swing analysis when events are sparse
    """
    
    def __init__(self, config: Optional[PhaseAnalyzerConfig] = None):
        self.config = config or PhaseAnalyzerConfig()
        self.logger = logger

        # State management
        self.phases: Dict[str, List[PhaseSegment]] = defaultdict(list)
        self.current_phases: Dict[str, PhaseSegment] = {}
        
        # Neutral event counter - tracks events since entering neutral
        self.neutral_event_count: Dict[str, int] = {}

        # Store swings for fallback analysis
        self.swing_cache: Dict[str, List[Dict[str, Any]]] = {}

        # Cache for volume and momentum data
        self.volume_cache: Dict[str, List[Dict[str, Any]]] = {}
        self.momentum_cache: Dict[str, List[Dict[str, Any]]] = {}
        
        # Cache for raw candle data (for momentum candle analysis)
        self.candle_cache: Dict[str, Dict[str, Any]] = {}
    
    def _get_price_bounds_from_candles(
        self, 
        tf: str,
        start_ts: Optional[int] = None, 
        end_ts: Optional[int] = None
    ) -> Tuple[Optional[float], Optional[float]]:
        """
        Calculate highest and lowest prices from actual candle data within a time range.
        This uses the real candle highs and lows, not just swing points.
        
        Args:
            tf: Timeframe to get candle data from
            start_ts: Start timestamp (inclusive), None means no lower bound
            end_ts: End timestamp (inclusive), None means no upper bound
            
        Returns:
            Tuple of (highest_price, lowest_price), both can be None if no data
        """
        chart_data = self.candle_cache.get(tf, {})
        if not chart_data:
            return None, None
        
        highs = chart_data.get("high", [])
        lows = chart_data.get("low", [])
        timestamps = chart_data.get("x", [])
        
        if not highs or not lows or len(highs) != len(lows):
            return None, None
        
        # If no timestamps available, use all data
        if not timestamps or len(timestamps) != len(highs):
            if highs and lows:
                return max(highs), min(lows)
            return None, None
        
        # Normalize timestamps to milliseconds for comparison
        def normalize_ts(ts):
            if isinstance(ts, str):
                from datetime import datetime
                try:
                    dt = datetime.fromisoformat(ts.replace('Z', '+00:00'))
                    return int(dt.timestamp() * 1000)
                except:
                    return int(ts) if str(ts).isdigit() else 0
            elif isinstance(ts, (int, float)):
                return int(ts) if ts > 1e12 else int(ts * 1000)
            return 0
        
        # Filter candles within time range and get high/low
        filtered_highs = []
        filtered_lows = []
        
        for i, ts in enumerate(timestamps):
            candle_ts = normalize_ts(ts)
            
            # Apply time range filter
            if start_ts is not None and candle_ts < start_ts:
                continue
            if end_ts is not None and candle_ts > end_ts:
                continue
            
            if i < len(highs) and i < len(lows):
                h = highs[i]
                l = lows[i]
                if isinstance(h, (int, float)) and h > 0:
                    filtered_highs.append(h)
                if isinstance(l, (int, float)) and l > 0:
                    filtered_lows.append(l)
        
        if not filtered_highs or not filtered_lows:
            return None, None
        
        return max(filtered_highs), min(filtered_lows)

    def _get_price_bounds_from_swings(
        self, 
        swings: List[Dict[str, Any]], 
        start_ts: Optional[int] = None, 
        end_ts: Optional[int] = None
    ) -> Tuple[Optional[float], Optional[float]]:
        """
        Calculate highest and lowest prices from swings within a time range.
        DEPRECATED: Use _get_price_bounds_from_candles for accurate bounds.
        
        Args:
            swings: List of swing dictionaries with 'price' and 'timestamp' keys
            start_ts: Start timestamp (inclusive), None means no lower bound
            end_ts: End timestamp (inclusive), None means no upper bound
            
        Returns:
            Tuple of (highest_price, lowest_price), both can be None if no valid swings
        """
        if not swings:
            return None, None
        
        prices = []
        for s in swings:
            price = s.get("price", 0)
            ts = s.get("timestamp", 0)
            if price <= 0:
                continue
            # Filter by time range if specified
            if start_ts is not None and ts < start_ts:
                continue
            if end_ts is not None and ts > end_ts:
                continue
            prices.append(price)
        
        if not prices:
            return None, None
        
        return max(prices), min(prices)
    
    def get_min_phase_duration_for_tf(self, tf: str) -> int:
        """
        Get minimum phase duration in SECONDS based on timeframe.
        Higher timeframes need longer minimum durations to avoid false phases.

        Args:
            tf: Timeframe string (e.g., '1m', '5m', '1h', '4h', '1d')

        Returns:
            Minimum duration in seconds
        """
        # Map timeframes to candle durations in seconds
        tf_seconds = {
            '1m': 60, '5m': 300, '15m': 900, '30m': 1800,
            '1h': 3600, '4h': 14400, '1d': 86400, '1w': 604800,
            '1M': 2592000, '3M': 7776000  # ~30 days, ~90 days
        }

        candle_duration = tf_seconds.get(tf, 3600)  # Default to 1h

        # Require at least 25 candles worth of duration for a phase
        # This ensures phases have enough data to be meaningful
        # Increased to 25 to prevent short false phases
        min_candles_for_phase = 25

        return max(self.config.min_phase_duration, candle_duration * min_candles_for_phase)
    
    def get_tf_scale_factor(self, tf: str) -> float:
        """
        Get scaling factor for timeframe-dependent parameters.
        
        Daily is the baseline (1.0). Lower timeframes have higher factors
        because they generate more events and need larger windows.
        
        Args:
            tf: Timeframe string
            
        Returns:
            Scale factor (1.0 for daily, higher for lower TFs)
        """
        if not self.config.use_timeframe_scaling:
            return 1.0
        
        # Map timeframes to relative scale factors
        # Daily = 1.0 (baseline), lower TF = higher factor
        tf_scale = {
            '1m': 8.0,   # 1m has ~8x more events than 1d
            '5m': 6.0,   # 5m has ~6x more events
            '15m': 4.0,  # 15m has ~4x more events
            '30m': 3.0,  # 30m has ~3x more events
            '1h': 2.0,   # 1h has ~2x more events
            '4h': 1.5,   # 4h slightly more
            '1d': 1.0,   # Baseline
            '1w': 0.8,   # Weekly has fewer events
            '1M': 0.6,   # Monthly has even fewer
        }
        
        return tf_scale.get(tf, 1.0)
    
    def get_scaled_lookback_window(self, tf: str) -> int:
        """Get lookback window scaled for timeframe"""
        scale = self.get_tf_scale_factor(tf)
        return max(3, int(self.config.lookback_window * scale))
    
    def get_scaled_neutral_decision_events(self, tf: str) -> int:
        """Get neutral decision events scaled for timeframe"""
        scale = self.get_tf_scale_factor(tf)
        return max(2, int(self.config.neutral_decision_events * scale))
    
    def get_scaled_neutral_max_events(self, tf: str) -> int:
        """Get max neutral events scaled for timeframe"""
        scale = self.get_tf_scale_factor(tf)
        return max(3, int(self.config.neutral_max_events * scale))
    
    def get_scaled_neutral_confirmation_bos(self, tf: str) -> int:
        """Get BOS confirmation count scaled for timeframe"""
        scale = self.get_tf_scale_factor(tf)
        return max(1, int(self.config.neutral_confirmation_bos * scale))
    
    def is_phase_duration_valid(self, tf: str, start_ts: int, end_ts: Optional[int]) -> bool:
        """
        Check if a phase has valid minimum duration.
        
        Args:
            tf: Timeframe
            start_ts: Start timestamp (seconds or milliseconds)
            end_ts: End timestamp (seconds or milliseconds), or None for active phases
            
        Returns:
            True if duration is valid, False otherwise
        """
        if end_ts is None:
            return True  # Active phases are always valid
        
        # Normalize to seconds
        start_sec = start_ts // 1000 if start_ts > 1e12 else start_ts
        end_sec = end_ts // 1000 if end_ts > 1e12 else end_ts
        
        duration = end_sec - start_sec
        min_duration = self.get_min_phase_duration_for_tf(tf)
        
        return duration >= min_duration
    
    def check_data_sufficiency(
        self,
        tf: str,
        events: List[Any],
        swings: List[Dict[str, Any]],
        volume_metrics: Dict[str, Any],
        momentum_metrics: Dict[str, Any]
    ) -> Tuple[bool, List[str]]:
        """
        Check if we have sufficient data to make a phase decision.
        
        We need EITHER enough events OR enough swings to determine phase.
        Volume and momentum are optional enhancements.
        
        Args:
            tf: Timeframe
            events: List of BOS/CHoCH events
            swings: List of swing points
            volume_metrics: Volume analysis results
            momentum_metrics: Momentum analysis results
            
        Returns:
            Tuple of (is_sufficient, list_of_missing_requirements)
        """
        missing = []
        
        # Check candle data
        candle_data = self.candle_cache.get(tf, {})
        candle_count = len(candle_data.get("close", []))
        if candle_count < self.config.min_candles_for_phase:
            missing.append(f"CANDLES({candle_count}/{self.config.min_candles_for_phase})")
        
        # We need EITHER events OR swings - not both
        has_enough_events = len(events) >= self.config.min_events_for_phase
        has_enough_swings = len(swings) >= self.config.min_swings_for_phase
        
        if not has_enough_events and not has_enough_swings:
            missing.append(f"EVENTS({len(events)}/{self.config.min_events_for_phase}) or SWINGS({len(swings)}/{self.config.min_swings_for_phase})")
        
        # Volume and momentum are OPTIONAL - only check if explicitly required
        if self.config.require_volume_data:
            volume_samples = volume_metrics.get("sample_count", 0)
            has_valid_volume = volume_metrics.get("volume_ratio", 0) > 0
            if volume_samples < self.config.min_volume_samples or not has_valid_volume:
                missing.append(f"VOLUME({volume_samples}/{self.config.min_volume_samples})")
        
        if self.config.require_momentum_data:
            momentum_samples = momentum_metrics.get("sample_count", 0)
            has_valid_momentum = momentum_metrics.get("momentum_score", -1) >= 0
            if momentum_samples < self.config.min_momentum_samples or not has_valid_momentum:
                missing.append(f"MOMENTUM({momentum_samples}/{self.config.min_momentum_samples})")
        
        is_sufficient = len(missing) == 0
        return is_sufficient, missing
    
    def calculate_volume_metrics(
        self,
        swings: List[Dict[str, Any]],
        tf: str
    ) -> Dict[str, Any]:
        """
        Calculate volume metrics for phase detection
        Uses raw candle data when available for more accurate recent volume analysis

        Args:
            swings: List of swing points with volume data
            tf: Timeframe

        Returns:
            Dictionary with volume metrics
        """
        if not self.config.use_volume_confirmation:
            return {"avg_volume": 0, "volume_ratio": 1.0, "has_spike": False, "volume_score": 0.5, "volume_direction": "neutral"}
        
        # PREFER raw candle data for volume analysis (more accurate for recent candles)
        if tf in self.candle_cache:
            candle_result = self._calculate_volume_from_candles(tf)
            if candle_result.get("volume_ratio", 1.0) != 1.0:  # Valid result
                return candle_result
        
        # Fallback to swing-based volume if no candle data
        if not swings:
            return {"avg_volume": 0, "volume_ratio": 1.0, "has_spike": False, "volume_score": 0.5, "volume_direction": "neutral"}

        # Require minimum 2 swings only (reduced from 5+ requirement)
        if len(swings) < 2:
            return {"avg_volume": 0, "volume_ratio": 1.0, "has_spike": False, "volume_score": 0.5, "volume_direction": "neutral"}

        try:
            # Use simple manual calculation for small datasets
            recent_swings = swings[-min(5, len(swings)):]  # Last 5 or fewer
            volumes = [s.get("volume", 0) for s in recent_swings if s.get("volume", 0) > 0]

            if len(volumes) < 2:
                return {"avg_volume": 0, "volume_ratio": 1.0, "has_spike": False, "volume_score": 0.5, "volume_direction": "neutral"}

            # Simple average
            avg_volume = sum(volumes) / len(volumes)
            current_volume = volumes[-1]
            prev_volume = volumes[-2] if len(volumes) > 1 else current_volume

            # Calculate ratio and direction
            volume_ratio = current_volume / avg_volume if avg_volume > 0 else 1.0
            volume_change = (current_volume - prev_volume) / prev_volume if prev_volume > 0 else 0

            # Determine direction
            if volume_change > 0.2:
                volume_direction = "increasing"
                volume_score = min(1.0, volume_change)
            elif volume_change < -0.2:
                volume_direction = "decreasing"
                volume_score = min(1.0, abs(volume_change))
            else:
                volume_direction = "neutral"
                volume_score = 0.5

            # Check for volume spike
            has_spike = volume_ratio >= self.config.volume_spike_threshold

            return {
                "avg_volume": avg_volume,
                "volume_ratio": volume_ratio,
                "has_spike": has_spike,
                "volume_direction": volume_direction,
                "volume_score": volume_score
            }
        except Exception as e:
            if self.config.verbose:
                self.logger.warning(f"[{tf}] Volume calculation error: {e}")
            return {"avg_volume": 0, "volume_ratio": 1.0, "has_spike": False, "volume_score": 0.5, "volume_direction": "neutral"}

    def _calculate_volume_from_candles(self, tf: str) -> Dict[str, Any]:
        """
        Calculate volume metrics from raw candle data for more accurate recent analysis
        
        Args:
            tf: Timeframe
            
        Returns:
            Dictionary with volume metrics
        """
        chart_data = self.candle_cache.get(tf, {})
        volumes = chart_data.get("volume", [])
        
        if not volumes or len(volumes) < 10:
            return {"avg_volume": 0, "volume_ratio": 1.0, "has_spike": False, "volume_score": 0.5, "volume_direction": "neutral"}
        
        try:
            # Use last 20 candles for average, last 5 for recent
            lookback_avg = min(20, len(volumes))
            lookback_recent = min(5, len(volumes))
            
            # Calculate average volume (excluding most recent candles to avoid skew)
            avg_window = volumes[-lookback_avg:-lookback_recent] if len(volumes) > lookback_recent + 5 else volumes[-lookback_avg:]
            avg_volume = sum(avg_window) / len(avg_window) if avg_window else 0
            
            if avg_volume <= 0:
                return {"avg_volume": 0, "volume_ratio": 1.0, "has_spike": False, "volume_score": 0.5, "volume_direction": "neutral"}
            
            # Get recent candle volumes
            recent_volumes = volumes[-lookback_recent:]
            current_volume = recent_volumes[-1] if recent_volumes else 0
            
            # Calculate max recent volume (catches spike even if not the last candle)
            max_recent_volume = max(recent_volumes) if recent_volumes else 0
            
            # Use the higher of current or max recent for spike detection
            volume_for_ratio = max(current_volume, max_recent_volume)
            volume_ratio = volume_for_ratio / avg_volume if avg_volume > 0 else 1.0
            
            # Calculate recent trend
            recent_avg = sum(recent_volumes) / len(recent_volumes) if recent_volumes else 0
            volume_change = (recent_avg - avg_volume) / avg_volume if avg_volume > 0 else 0
            
            # Determine direction
            if volume_change > 0.3:
                volume_direction = "increasing"
                volume_score = min(1.0, volume_change)
            elif volume_change < -0.2:
                volume_direction = "decreasing"
                volume_score = min(1.0, abs(volume_change))
            else:
                volume_direction = "neutral"
                volume_score = 0.5
            
            # Check for volume spike (either in last candle or recent window)
            has_spike = volume_ratio >= self.config.volume_spike_threshold
            
            # Extra check: any single candle with extreme volume
            has_extreme_spike = any(v >= avg_volume * self.config.immediate_volume_spike_threshold for v in recent_volumes)
            
            if has_extreme_spike:
                has_spike = True
                volume_ratio = max(volume_ratio, max_recent_volume / avg_volume)
            
            return {
                "avg_volume": avg_volume,
                "volume_ratio": volume_ratio,
                "has_spike": has_spike,
                "volume_direction": volume_direction,
                "volume_score": volume_score,
                "max_recent_volume": max_recent_volume,
                "current_volume": current_volume
            }
        except Exception as e:
            if self.config.verbose:
                self.logger.warning(f"[{tf}] Candle volume calculation error: {e}")
            return {"avg_volume": 0, "volume_ratio": 1.0, "has_spike": False, "volume_score": 0.5, "volume_direction": "neutral"}

    def calculate_momentum_metrics(
        self,
        swings: List[Dict[str, Any]],
        tf: str
    ) -> Dict[str, Any]:
        """
        Calculate momentum metrics for phase detection

        Args:
            swings: List of swing points with price data
            tf: Timeframe

        Returns:
            Dictionary with momentum metrics
        """
        if not swings or not self.config.use_momentum_confirmation:
            return {"momentum_score": 0.5, "momentum_direction": "neutral"}

        # Require minimum 3 swings only (reduced from 5+ requirement)
        if len(swings) < 3:
            return {"momentum_score": 0.5, "momentum_direction": "neutral"}

        try:
            # Use simple price-based momentum calculation
            recent_swings = swings[-min(5, len(swings)):]  # Last 5 or fewer
            prices = [s.get("price", 0) for s in recent_swings if s.get("price", 0) > 0]

            if len(prices) < 3:
                return {"momentum_score": 0.5, "momentum_direction": "neutral"}

            # Calculate simple momentum: (current - start) / start
            current_price = prices[-1]
            start_price = prices[0]
            mid_price = prices[len(prices) // 2]

            # Overall momentum
            overall_momentum = (current_price - start_price) / start_price if start_price > 0 else 0

            # Recent momentum (last half)
            recent_momentum = (current_price - mid_price) / mid_price if mid_price > 0 else 0

            # Determine direction and score
            avg_momentum = (overall_momentum + recent_momentum) / 2
            momentum_score = min(1.0, abs(avg_momentum * 10))  # Scale to 0-1

            if avg_momentum > 0.01:
                momentum_direction = "bullish"
            elif avg_momentum < -0.01:
                momentum_direction = "bearish"
            else:
                momentum_direction = "neutral"

            return {
                "momentum_score": momentum_score,
                "momentum_direction": momentum_direction,
                "raw_momentum": avg_momentum
            }
        except Exception as e:
            if self.config.verbose:
                self.logger.warning(f"[{tf}] Momentum calculation error: {e}")
            return {"momentum_score": 0.5, "momentum_direction": "neutral"}

    def set_candle_data(self, tf: str, chart_data: Dict[str, Any]) -> None:
        """
        Cache raw candle data for a timeframe (needed for momentum candle analysis)
        
        Args:
            tf: Timeframe identifier
            chart_data: Dictionary with 'open', 'high', 'low', 'close', 'volume' arrays
        """
        self.candle_cache[tf] = chart_data

    def detect_momentum_candles(
        self,
        tf: str,
        lookback: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Detect momentum candles in the recent price action
        
        A momentum candle has:
        - Large body relative to range (>65% body/range ratio)
        - Higher than average volume
        - Clear direction (bullish or bearish)
        
        Args:
            tf: Timeframe to analyze
            lookback: Number of candles to analyze (default: config.momentum_candle_lookback)
        
        Returns:
            Dictionary with momentum candle analysis:
            - bullish_momentum_candles: count of bullish momentum candles
            - bearish_momentum_candles: count of bearish momentum candles
            - dominant_direction: 'bullish', 'bearish', or 'neutral'
            - momentum_candle_ratio: ratio of momentum candles to total
            - avg_body_ratio: average body/range ratio
            - has_momentum_confirmation: True if dominant direction has min required candles
        """
        if tf not in self.candle_cache:
            return {
                "bullish_momentum_candles": 0,
                "bearish_momentum_candles": 0,
                "dominant_direction": "neutral",
                "momentum_candle_ratio": 0.0,
                "avg_body_ratio": 0.0,
                "has_momentum_confirmation": False
            }
        
        chart_data = self.candle_cache[tf]
        lookback = lookback or self.config.momentum_candle_lookback
        
        # Get required arrays
        opens = chart_data.get("open", [])
        highs = chart_data.get("high", [])
        lows = chart_data.get("low", [])
        closes = chart_data.get("close", [])
        volumes = chart_data.get("volume", [])
        
        if len(closes) < lookback:
            return {
                "bullish_momentum_candles": 0,
                "bearish_momentum_candles": 0,
                "dominant_direction": "neutral",
                "momentum_candle_ratio": 0.0,
                "avg_body_ratio": 0.0,
                "has_momentum_confirmation": False
            }
        
        # Calculate average volume for comparison
        vol_window = min(20, len(volumes))
        avg_volume = sum(volumes[-vol_window:]) / vol_window if vol_window > 0 else 0
        
        bullish_momentum = 0
        bearish_momentum = 0
        body_ratios = []
        
        # Analyze recent candles
        for i in range(-lookback, 0):
            try:
                o = opens[i]
                h = highs[i]
                l = lows[i]
                c = closes[i]
                v = volumes[i] if volumes else 0
                
                candle_range = h - l
                if candle_range <= 0:
                    continue
                
                body = abs(c - o)
                body_ratio = body / candle_range
                body_ratios.append(body_ratio)
                
                is_bullish = c > o
                is_bearish = c < o
                
                # Check if this is a momentum candle
                is_momentum_candle = (
                    body_ratio >= self.config.momentum_candle_body_ratio and
                    (v >= avg_volume * 1.2 if avg_volume > 0 else True)  # Volume confirmation
                )
                
                if is_momentum_candle:
                    if is_bullish:
                        bullish_momentum += 1
                    elif is_bearish:
                        bearish_momentum += 1
            except (IndexError, TypeError):
                continue
        
        total_momentum_candles = bullish_momentum + bearish_momentum
        momentum_candle_ratio = total_momentum_candles / lookback if lookback > 0 else 0
        avg_body_ratio = sum(body_ratios) / len(body_ratios) if body_ratios else 0
        
        # Determine dominant direction
        if bullish_momentum > bearish_momentum and bullish_momentum >= self.config.min_momentum_candles:
            dominant_direction = "bullish"
            has_confirmation = True
        elif bearish_momentum > bullish_momentum and bearish_momentum >= self.config.min_momentum_candles:
            dominant_direction = "bearish"
            has_confirmation = True
        else:
            dominant_direction = "neutral"
            has_confirmation = False
        
        return {
            "bullish_momentum_candles": bullish_momentum,
            "bearish_momentum_candles": bearish_momentum,
            "dominant_direction": dominant_direction,
            "momentum_candle_ratio": momentum_candle_ratio,
            "avg_body_ratio": avg_body_ratio,
            "has_momentum_confirmation": has_confirmation
        }

    def check_immediate_volume_trigger(
        self,
        tf: str,
        volume_metrics: Dict[str, Any],
        momentum_metrics: Dict[str, Any]
    ) -> Tuple[Optional[Phase], float]:
        """
        Check if conditions are met for an immediate phase trigger based on
        extreme volume spike + momentum confirmation
        
        This bypasses normal phase detection when there's overwhelming evidence
        of a strong directional move (e.g., news event, breakout)
        
        Args:
            tf: Timeframe
            volume_metrics: Volume analysis metrics
            momentum_metrics: Momentum analysis metrics
        
        Returns:
            Tuple of (Phase or None, confidence)
            Returns (None, 0) if no immediate trigger
        """
        if not self.config.enable_immediate_volume_trigger:
            return None, 0.0
        
        volume_ratio = volume_metrics.get("volume_ratio", 1.0)
        has_extreme_spike = volume_ratio >= self.config.immediate_volume_spike_threshold
        
        if not has_extreme_spike:
            return None, 0.0
        
        # Get momentum candle analysis
        candle_analysis = self.detect_momentum_candles(tf)
        momentum_direction = momentum_metrics.get("momentum_direction", "neutral")
        momentum_score = momentum_metrics.get("momentum_score", 0.5)
        
        # Check momentum confirmation
        has_momentum_confirmation = (
            momentum_score >= self.config.immediate_momentum_confirmation and
            candle_analysis.get("has_momentum_confirmation", False)
        )
        
        if not has_momentum_confirmation:
            return None, 0.0
        
        # Determine direction from combined signals
        candle_direction = candle_analysis.get("dominant_direction", "neutral")
        
        # Both momentum and candle analysis must agree on direction
        if momentum_direction == "bullish" and candle_direction == "bullish":
            # Calculate confidence based on alignment
            base_confidence = 0.85
            vol_bonus = min(0.1, (volume_ratio - self.config.immediate_volume_spike_threshold) * 0.05)
            mom_bonus = self.config.volume_momentum_alignment_bonus
            confidence = min(0.98, base_confidence + vol_bonus + mom_bonus)
            
            print(f"  🚀 IMMEDIATE TRIGGER: UPTREND (Vol: {volume_ratio:.2f}x, Mom: {momentum_score:.2f})")
            return Phase.UPTREND, confidence
        
        elif momentum_direction == "bearish" and candle_direction == "bearish":
            base_confidence = 0.85
            vol_bonus = min(0.1, (volume_ratio - self.config.immediate_volume_spike_threshold) * 0.05)
            mom_bonus = self.config.volume_momentum_alignment_bonus
            confidence = min(0.98, base_confidence + vol_bonus + mom_bonus)
            
            print(f"  🔻 IMMEDIATE TRIGGER: DOWNTREND (Vol: {volume_ratio:.2f}x, Mom: {momentum_score:.2f})")
            return Phase.DOWNTREND, confidence
        
        return None, 0.0

    def analyze(
        self,
        events: List[Any],
        tf: Optional[str] = None,
        swings_by_tf: Optional[Dict[str, List[Dict[str, Any]]]] = None,
        chart_data_by_tf: Optional[Dict[str, Dict[str, Any]]] = None
    ) -> Dict[str, List[PhaseSegment]]:
        """
        Analyze structural events and determine phases
        
        Args:
            events: List of StructureEvent objects from event_scanner
            tf: Specific timeframe to analyze (analyzes all if None)
            swings_by_tf: Optional swing data for fallback analysis
            chart_data_by_tf: Optional raw candle data for momentum candle analysis
        
        Returns:
            Dictionary mapping timeframe -> list of phase segments
        """
        if not events:
            if self.config.verbose:
                self.logger.info("No events to analyze")
            
            # If we have swings but no events, use swing-only analysis
            if swings_by_tf:
                return self._analyze_swings_only(swings_by_tf, tf, chart_data_by_tf)
            
            return self.phases
        
        # Update swing cache
        if swings_by_tf:
            self.swing_cache.update(swings_by_tf)
        
        # Update candle cache for momentum candle analysis
        if chart_data_by_tf:
            for timeframe, chart_data in chart_data_by_tf.items():
                self.set_candle_data(timeframe, chart_data)
        
        print(f"\n[PHASE_ANALYZER] Analyzing {len(events)} event(s)...")
        
        # Group events by timeframe
        events_by_tf = self._group_events_by_timeframe(events)
        
        # Analyze each timeframe
        for timeframe, tf_events in events_by_tf.items():
            if tf and timeframe != tf:
                continue
            
            # Get swings for this timeframe
            tf_swings = self.swing_cache.get(timeframe, [])
            
            # Analyze this timeframe
            self._analyze_timeframe(timeframe, tf_events, tf_swings)
        
        # Post-process: filter out phases that are too short
        self._filter_short_phases()
        
        return self.phases
    
    def _group_events_by_timeframe(self, events: List[Any]) -> Dict[str, List[Any]]:
        """Group events by timeframe"""
        grouped = defaultdict(list)
        for event in events:
            grouped[event.tf].append(event)
        
        # Sort by timestamp
        for tf in grouped:
            grouped[tf].sort(key=lambda e: e.timestamp)
        
        return dict(grouped)
    
    def _analyze_timeframe(
        self,
        tf: str,
        events: List[Any],
        swings: List[Dict[str, Any]]
    ) -> None:
        """
        Analyze events for a single timeframe
        Falls back to swing analysis if events are sparse

        Args:
            tf: Timeframe identifier
            events: Sorted list of events
            swings: Swings for fallback analysis
        """
        if not events:
            return

        if self.config.verbose:
            self.logger.info(f"[{tf}] Analyzing {len(events)} events with {len(swings)} swings")

        # Calculate volume and momentum metrics for this timeframe
        volume_metrics = self.calculate_volume_metrics(swings, tf)
        momentum_metrics = self.calculate_momentum_metrics(swings, tf)

        # ====================================================================
        # DATA SUFFICIENCY CHECK - Require enough data before making decisions
        # If we don't have enough data, default to NEUTRAL phase
        # ====================================================================
        is_sufficient, missing_requirements = self.check_data_sufficiency(
            tf, events, swings, volume_metrics, momentum_metrics
        )
        
        if not is_sufficient:
            print(f"  [{tf}] INSUFFICIENT DATA for phase decision: {', '.join(missing_requirements)}")
            print(f"  [{tf}] → NEUTRAL phase (confidence: {self.config.neutral_confidence:.0%})")
            
            # Set NEUTRAL phase since we don't have enough data
            current_event = events[-1] if events else None
            if current_event:
                self._update_phase(
                    tf,
                    Phase.NEUTRAL,
                    self.config.neutral_confidence,
                    current_event.timestamp,
                    current_event.new_price,
                    "insufficient_data"
                )
            return  # Don't proceed with normal classification

        # ====================================================================
        # CREATE INITIAL PHASE FROM CHART DATA START
        # If we have chart data and events don't start from the beginning,
        # create an initial phase to cover the period before the first event
        # ====================================================================
        chart_data = self.candle_cache.get(tf)
        if chart_data and chart_data.get("x") and events:
            raw_chart_start = chart_data["x"][0]
            # Normalize chart_start_ts to integer milliseconds
            if isinstance(raw_chart_start, str):
                from datetime import datetime
                try:
                    dt = datetime.fromisoformat(raw_chart_start.replace('Z', '+00:00'))
                    chart_start_ts = int(dt.timestamp() * 1000)
                except:
                    chart_start_ts = int(raw_chart_start) if raw_chart_start.isdigit() else 0
            elif isinstance(raw_chart_start, (int, float)):
                chart_start_ts = int(raw_chart_start) if raw_chart_start > 1e12 else int(raw_chart_start * 1000)
            else:
                chart_start_ts = 0
            
            first_event_ts = events[0].timestamp
            
            # If first event is significantly after chart start, create initial phase
            # BUT only if duration is sufficient (avoid short false phases)
            if chart_start_ts > 0 and first_event_ts > chart_start_ts:
                # Check duration before creating initial phase
                if self.is_phase_duration_valid(tf, chart_start_ts, first_event_ts):
                    # Analyze initial period using swings
                    initial_phase, initial_conf = self._classify_phase_from_swings(
                        swings, first_event_ts, tf, volume_metrics, momentum_metrics
                    )
                    if initial_conf >= self.config.confidence_threshold:
                        # Calculate price bounds from actual candle data within this phase's time range
                        phase_high, phase_low = self._get_price_bounds_from_candles(
                            tf, chart_start_ts, first_event_ts
                        )
                        # Fallback to swings if candle data not available
                        if phase_high is None or phase_low is None:
                            phase_high, phase_low = self._get_price_bounds_from_swings(
                                swings, chart_start_ts, first_event_ts
                            )
                        # Create initial phase segment starting from chart data start
                        initial_segment = PhaseSegment(
                            phase=initial_phase,
                            tf=tf,
                            start_timestamp=chart_start_ts,
                            end_timestamp=first_event_ts,
                            confidence=initial_conf,
                            highest_price=phase_high,
                            lowest_price=phase_low,
                            detection_method="swings_initial"
                        )
                        self.phases[tf].append(initial_segment)
                        print(f"  [{tf}] Created initial phase {initial_phase.value} from chart start to first event")
                else:
                    min_dur = self.get_min_phase_duration_for_tf(tf)
                    actual_dur = (first_event_ts - chart_start_ts) // 1000 if first_event_ts > 1e12 else (first_event_ts - chart_start_ts)
                    print(f"  [{tf}] Skipped initial phase - duration {actual_dur}s < min {min_dur}s")

        # ====================================================================
        # IMMEDIATE VOLUME-MOMENTUM TRIGGER CHECK
        # If extreme volume + momentum detected, immediately trigger phase
        # This takes priority over normal event-based detection
        # ====================================================================
        immediate_phase, immediate_confidence = self.check_immediate_volume_trigger(
            tf, volume_metrics, momentum_metrics
        )
        
        if immediate_phase is not None and immediate_confidence >= self.config.confidence_threshold:
            # Use the most recent event timestamp
            current_event = events[-1]
            self._update_phase(
                tf,
                immediate_phase,
                immediate_confidence,
                current_event.timestamp,
                current_event.new_price,
                "volume_momentum"  # Special detection method
            )
            print(f"  [{tf}] Volume-Momentum triggered {immediate_phase.value} phase (conf: {immediate_confidence:.2%})")
            return  # Skip normal processing since we have a strong signal

        # Process events using sliding window (SCALED FOR TIMEFRAME)
        scaled_lookback = self.get_scaled_lookback_window(tf)
        print(f"  [{tf}] Using scaled lookback window: {scaled_lookback} (base: {self.config.lookback_window}, scale: {self.get_tf_scale_factor(tf):.1f}x)")
        
        for i in range(len(events)):
            window_start = max(0, i - scaled_lookback + 1)
            window = events[window_start:i+1]
            current_event = events[i]

            # Determine if we should use event-based or swing-based analysis
            use_swing_fallback = self._should_use_swing_fallback(
                window, current_event.timestamp
            )

            if use_swing_fallback and swings:
                # FALLBACK: Use swing-based analysis
                phase_type, confidence = self._classify_phase_from_swings(
                    swings, current_event.timestamp, tf, volume_metrics, momentum_metrics
                )
                detection_method = "swings"

                if self.config.verbose:
                    print(f"  [{tf}] Using SWING fallback (events sparse)")
            else:
                # PRIMARY: Use event-based analysis
                phase_type, confidence = self._classify_phase_from_events(
                    window, tf, volume_metrics, momentum_metrics
                )
                detection_method = "events"

            # Get the origin price for phase invalidation
            # For UPTREND: origin is the broken_price (the swing low that was surpassed)
            # For DOWNTREND: origin is the broken_price (the swing high that was broken)
            origin_price = getattr(current_event, 'broken_price', None)
            
            # Update phase with event info for proper counting
            self._update_phase(
                tf,
                phase_type,
                confidence,
                current_event.timestamp,
                current_event.new_price,
                detection_method,
                event_type=getattr(current_event, 'type', None),
                event_direction=getattr(current_event, 'direction', None),
                origin_price=origin_price  # Pass the broken price as origin
            )
        
        # Don't close the last active phase - leave end_timestamp as None
        # The API layer will set it to the last candle timestamp when serializing
        # This allows the phase to "stretch" to the current chart data
        if tf in self.current_phases and self.config.verbose:
            current_phase = self.current_phases[tf]
            self.logger.info(
                f"[{tf}] Active phase: {current_phase.phase.value} "
                f"(method: {current_phase.detection_method}, end_timestamp=None - will extend to last candle)"
            )
    
    def _filter_short_phases(self) -> None:
        """
        Post-process phases to:
        1. Merge consecutive same-type phases into one
        2. Remove phases that are too short
        3. Merge short phases into adjacent phases
        """
        for tf in list(self.phases.keys()):
            phases = self.phases[tf]
            if len(phases) <= 1:
                continue

            print(f"\n[{tf}] POST-PROCESSING {len(phases)} phases...")
            for i, p in enumerate(phases):
                start_sec = p.start_timestamp // 1000 if p.start_timestamp > 1e12 else p.start_timestamp
                end_sec = (p.end_timestamp // 1000 if p.end_timestamp > 1e12 else p.end_timestamp) if p.end_timestamp else 'active'
                dur = (end_sec - start_sec) if isinstance(end_sec, (int, float)) else '?'
                print(f"  Phase {i+1}: {p.phase.value} (dur: {dur}s, start: {start_sec})")

            # STEP 1: Merge consecutive same-type phases
            merged_phases = self._merge_consecutive_same_phases(phases, tf)

            # STEP 2: Filter out phases that are still too short
            min_duration = self.get_min_phase_duration_for_tf(tf)
            filtered_phases = []

            for phase in merged_phases:
                # Active phases (end_timestamp=None) are kept
                if phase.end_timestamp is None:
                    filtered_phases.append(phase)
                    continue

                # Calculate duration
                start_sec = phase.start_timestamp // 1000 if phase.start_timestamp > 1e12 else phase.start_timestamp
                end_sec = phase.end_timestamp // 1000 if phase.end_timestamp > 1e12 else phase.end_timestamp
                duration = end_sec - start_sec

                if duration >= min_duration:
                    filtered_phases.append(phase)
                else:
                    # Phase is too short - try to merge into previous
                    if filtered_phases and len(filtered_phases) > 0:
                        # Extend previous phase's end time and merge metrics
                        prev_phase = filtered_phases[-1]
                        prev_phase.end_timestamp = phase.end_timestamp
                        prev_phase.bos_count += phase.bos_count
                        prev_phase.choch_count += phase.choch_count
                        prev_phase.bullish_events += phase.bullish_events
                        prev_phase.bearish_events += phase.bearish_events

                        # Update price bounds
                        if phase.highest_price is not None:
                            if prev_phase.highest_price is None:
                                prev_phase.highest_price = phase.highest_price
                            else:
                                prev_phase.highest_price = max(prev_phase.highest_price, phase.highest_price)

                        if phase.lowest_price is not None:
                            if prev_phase.lowest_price is None:
                                prev_phase.lowest_price = phase.lowest_price
                            else:
                                prev_phase.lowest_price = min(prev_phase.lowest_price, phase.lowest_price)

                        print(f"  [{tf}] ✓ Merged short {phase.phase.value} phase ({duration}s < {min_duration}s min) into previous {prev_phase.phase.value}")
                    else:
                        # No previous phase - SKIP this phase entirely (too short to be reliable)
                        print(f"  [{tf}] ✗ REMOVED short {phase.phase.value} phase ({duration}s < {min_duration}s min) - too short, no previous to merge into")

            # STEP 3: Final merge pass - merging short phases into previous can create new consecutive same-type phases
            # Example: UPTREND, short DOWNTREND, UPTREND -> after merging short -> UPTREND, UPTREND
            final_phases = self._merge_consecutive_same_phases(filtered_phases, tf)
            
            # Update phases list
            self.phases[tf] = final_phases

            print(f"[{tf}] FINAL: {len(final_phases)} phases after post-processing")
            for i, p in enumerate(final_phases):
                start_sec = p.start_timestamp // 1000 if p.start_timestamp > 1e12 else p.start_timestamp
                end_sec = (p.end_timestamp // 1000 if p.end_timestamp > 1e12 else p.end_timestamp) if p.end_timestamp else 'active'
                dur = (end_sec - start_sec) if isinstance(end_sec, (int, float)) else '?'
                print(f"  Final Phase {i+1}: {p.phase.value} (dur: {dur}s)")

            # Update current_phase reference if needed
            if tf in self.current_phases:
                if final_phases and final_phases[-1].end_timestamp is None:
                    self.current_phases[tf] = final_phases[-1]
            
            # STEP 4: Recalculate price bounds from actual candle data
            # This ensures phase boxes cover the true high/low of all candles, not just event prices
            self._recalculate_phase_price_bounds(tf, final_phases)

    def _recalculate_phase_price_bounds(self, tf: str, phases: List[PhaseSegment]) -> None:
        """
        Recalculate highest_price and lowest_price for each phase using actual candle data.
        This ensures phase boxes cover all candle highs/lows, not just event or swing prices.
        
        Args:
            tf: Timeframe
            phases: List of phases to update
        """
        if not phases:
            return
        
        chart_data = self.candle_cache.get(tf, {})
        if not chart_data:
            print(f"  [{tf}] No candle data cached, keeping swing-based price bounds")
            return
        
        highs = chart_data.get("high", [])
        lows = chart_data.get("low", [])
        timestamps = chart_data.get("x", [])
        
        if not highs or not lows or not timestamps:
            return
        
        # Helper to normalize timestamps
        def normalize_ts(ts):
            if isinstance(ts, str):
                from datetime import datetime
                try:
                    dt = datetime.fromisoformat(ts.replace('Z', '+00:00'))
                    return int(dt.timestamp() * 1000)
                except:
                    return int(ts) if str(ts).isdigit() else 0
            elif isinstance(ts, (int, float)):
                return int(ts) if ts > 1e12 else int(ts * 1000)
            return 0
        
        for phase in phases:
            start_ts = phase.start_timestamp
            # For active phases (end_timestamp=None), use the last candle timestamp
            if phase.end_timestamp is None:
                end_ts = normalize_ts(timestamps[-1]) if timestamps else None
            else:
                end_ts = phase.end_timestamp
            
            if end_ts is None:
                continue
            
            # Find all candles within this phase's time range
            phase_highs = []
            phase_lows = []
            
            for i, ts in enumerate(timestamps):
                candle_ts = normalize_ts(ts)
                
                if candle_ts < start_ts:
                    continue
                if candle_ts > end_ts:
                    continue
                
                if i < len(highs) and isinstance(highs[i], (int, float)) and highs[i] > 0:
                    phase_highs.append(highs[i])
                if i < len(lows) and isinstance(lows[i], (int, float)) and lows[i] > 0:
                    phase_lows.append(lows[i])
            
            if phase_highs and phase_lows:
                new_high = max(phase_highs)
                new_low = min(phase_lows)
                
                # Log if bounds changed significantly
                if phase.highest_price and phase.lowest_price:
                    if abs(new_high - phase.highest_price) > 0.01 or abs(new_low - phase.lowest_price) > 0.01:
                        print(f"  [{tf}] Updated {phase.phase.value} bounds: {phase.lowest_price:.2f}-{phase.highest_price:.2f} -> {new_low:.2f}-{new_high:.2f}")
                
                phase.highest_price = new_high
                phase.lowest_price = new_low

    def _merge_consecutive_same_phases(self, phases: List[PhaseSegment], tf: str) -> List[PhaseSegment]:
        """
        Merge consecutive phases of the same type into a single phase.

        Example:
            [UPTREND, UPTREND, DOWNTREND, DOWNTREND, UPTREND]
            becomes:
            [UPTREND (merged), DOWNTREND (merged), UPTREND]

        Args:
            phases: List of phase segments
            tf: Timeframe for logging

        Returns:
            List of merged phase segments
        """
        if not phases or len(phases) <= 1:
            return phases

        merged = []
        current_merge = phases[0]

        for i in range(1, len(phases)):
            next_phase = phases[i]

            # Check if we should merge (same phase type)
            if current_merge.phase == next_phase.phase and current_merge.phase != Phase.NEUTRAL:
                # Merge: extend end time and accumulate metrics
                current_merge.end_timestamp = next_phase.end_timestamp
                current_merge.bos_count += next_phase.bos_count
                current_merge.choch_count += next_phase.choch_count
                current_merge.bullish_events += next_phase.bullish_events
                current_merge.bearish_events += next_phase.bearish_events

                # Update confidence (take max or average)
                current_merge.confidence = max(current_merge.confidence, next_phase.confidence)

                # Update price bounds
                if next_phase.highest_price is not None:
                    if current_merge.highest_price is None:
                        current_merge.highest_price = next_phase.highest_price
                    else:
                        current_merge.highest_price = max(current_merge.highest_price, next_phase.highest_price)

                if next_phase.lowest_price is not None:
                    if current_merge.lowest_price is None:
                        current_merge.lowest_price = next_phase.lowest_price
                    else:
                        current_merge.lowest_price = min(current_merge.lowest_price, next_phase.lowest_price)

                print(f"  [{tf}] Merged consecutive {current_merge.phase.value} phases")
            else:
                # Different phase type - save current and start new merge
                merged.append(current_merge)
                current_merge = next_phase

        # Don't forget the last one
        merged.append(current_merge)

        print(f"  [{tf}] Merged {len(phases)} phases into {len(merged)} phases")
        return merged

    def _calculate_weighted_counts(
        self,
        window: List[Any]
    ) -> Tuple[float, float, float, float, float]:
        """
        Calculate weighted counts for events, giving more weight to recent events.
        
        This helps phases transition faster when new events contradict old ones.
        
        Args:
            window: List of events (oldest first)
            
        Returns:
            Tuple of (bullish_weighted, bearish_weighted, bos_weighted, choch_weighted, total_weight)
        """
        n = len(window)
        half_window = self.config.recency_half_window
        weight_factor = self.config.recency_weight_factor
        
        bullish_weighted = 0.0
        bearish_weighted = 0.0
        bos_weighted = 0.0
        choch_weighted = 0.0
        total_weight = 0.0
        
        for i, event in enumerate(window):
            # Calculate weight: recent events (last half_window) get full weight
            # Older events get decayed weight
            position_from_end = n - 1 - i
            
            if position_from_end < half_window:
                # Recent event - full weight * factor
                weight = weight_factor
            else:
                # Older event - decaying weight
                decay = (position_from_end - half_window + 1) / (n - half_window)
                weight = max(0.5, 1.0 - (decay * 0.5))  # Decay to minimum 0.5
            
            total_weight += weight
            
            if event.direction == "bullish":
                bullish_weighted += weight
            elif event.direction == "bearish":
                bearish_weighted += weight
            
            if event.type == "BOS":
                bos_weighted += weight
            elif event.type == "CHoCH":
                choch_weighted += weight
        
        return bullish_weighted, bearish_weighted, bos_weighted, choch_weighted, total_weight

    def _check_fast_ranging_exit(
        self,
        window: List[Any],
        tf: str
    ) -> Tuple[Optional[Phase], float]:
        """
        Check for fast exit from ranging phase.
        
        When in ranging, if we see consecutive same-direction BOS events,
        we can exit ranging faster without waiting for the full lookback window.
        
        Args:
            window: Full event window
            tf: Timeframe
            
        Returns:
            Tuple of (Phase or None, confidence) - None means no fast exit triggered
        """
        exit_window = self.config.ranging_exit_window
        bos_threshold = self.config.ranging_exit_bos_threshold
        
        # Get recent events only
        recent = window[-exit_window:] if len(window) >= exit_window else window
        
        if len(recent) < bos_threshold:
            return None, 0.0
        
        # Count consecutive same-direction BOS from the end
        recent_bos = [e for e in recent if e.type == "BOS"]
        
        if len(recent_bos) < bos_threshold:
            return None, 0.0
        
        # Check if last N BOS are same direction
        last_bos = recent_bos[-bos_threshold:]
        bullish_bos = sum(1 for e in last_bos if e.direction == "bullish")
        bearish_bos = sum(1 for e in last_bos if e.direction == "bearish")
        
        if bullish_bos >= bos_threshold:
            confidence = 0.65 + (bullish_bos / bos_threshold) * 0.15
            print(f"  [{tf}] FAST EXIT from ranging -> UPTREND ({bullish_bos} consecutive bullish BOS)")
            return Phase.UPTREND, confidence
        
        if bearish_bos >= bos_threshold:
            confidence = 0.65 + (bearish_bos / bos_threshold) * 0.15
            print(f"  [{tf}] FAST EXIT from ranging -> DOWNTREND ({bearish_bos} consecutive bearish BOS)")
            return Phase.DOWNTREND, confidence
        
        return None, 0.0
    
    def _should_use_swing_fallback(
        self,
        event_window: List[Any],
        current_timestamp: int
    ) -> bool:
        """
        Determine if we should fall back to swing analysis
        
        Fallback triggers:
        1. Too few events in window
        2. No recent events
        
        Args:
            event_window: Recent events
            current_timestamp: Current timestamp
        
        Returns:
            True if should use swing fallback
        """
        # Check 1: Too few events
        if len(event_window) < self.config.min_events_for_primary:
            return True
        
        # Check 2: No recent events
        if event_window:
            most_recent_event_ts = max(e.timestamp for e in event_window)
            time_since_last_event = current_timestamp - most_recent_event_ts
            
            if time_since_last_event > self.config.event_recency_window:
                return True
        
        return False
    
    def _classify_phase_from_events(
        self,
        window: List[Any],
        tf: str,
        volume_metrics: Dict[str, Any],
        momentum_metrics: Dict[str, Any]
    ) -> Tuple[Phase, float]:
        """
        PRIMARY: Classify phase based on BOS/CHoCH events with volume/momentum confirmation
        
        Uses recency weighting: recent events count more than older events.
        When in ranging, checks for fast exit conditions.

        Args:
            window: Recent events to analyze
            tf: Timeframe
            volume_metrics: Volume metrics dictionary
            momentum_metrics: Momentum metrics dictionary

        Returns:
            Tuple of (Phase, confidence_score)
        """
        if not window:
            return Phase.NEUTRAL, 0.0

        # Check for fast exit from ranging - use smaller window
        current_phase = self.current_phases.get(tf)
        is_currently_ranging = current_phase and current_phase.phase == Phase.RANGING
        
        if is_currently_ranging and self.config.fast_transition_from_ranging:
            fast_exit_phase, fast_exit_conf = self._check_fast_ranging_exit(window, tf)
            if fast_exit_phase is not None:
                return fast_exit_phase, fast_exit_conf

        # Apply recency weighting if enabled
        if self.config.use_recency_weighting and len(window) > self.config.recency_half_window:
            bullish_weighted, bearish_weighted, bos_weighted, choch_weighted, total_weight = \
                self._calculate_weighted_counts(window)
            
            bos_ratio = bos_weighted / total_weight if total_weight > 0 else 0
            choch_ratio = choch_weighted / total_weight if total_weight > 0 else 0
            bullish_ratio = bullish_weighted / total_weight if total_weight > 0 else 0
            bearish_ratio = bearish_weighted / total_weight if total_weight > 0 else 0
            
            # For logging
            total = len(window)
            bos_count = sum(1 for e in window if e.type == "BOS")
            choch_count = sum(1 for e in window if e.type == "CHoCH")
            bullish_count = sum(1 for e in window if e.direction == "bullish")
            bearish_count = sum(1 for e in window if e.direction == "bearish")
        else:
            total = len(window)
            bos_count = sum(1 for e in window if e.type == "BOS")
            choch_count = sum(1 for e in window if e.type == "CHoCH")
            bullish_count = sum(1 for e in window if e.direction == "bullish")
            bearish_count = sum(1 for e in window if e.direction == "bearish")

            # Calculate ratios
            bos_ratio = bos_count / total
            choch_ratio = choch_count / total
            bullish_ratio = bullish_count / total
            bearish_ratio = bearish_count / total

        # Extract volume and momentum info
        volume_ratio = volume_metrics.get("volume_ratio", 1.0)
        has_volume_spike = volume_metrics.get("has_spike", False)
        has_extreme_spike = volume_ratio >= self.config.immediate_volume_spike_threshold
        volume_direction = volume_metrics.get("volume_direction", "neutral")
        volume_score = volume_metrics.get("volume_score", 0.5)

        momentum_score = momentum_metrics.get("momentum_score", 0.5)
        momentum_direction = momentum_metrics.get("momentum_direction", "neutral")

        # Get momentum candle analysis for enhanced confirmation
        candle_analysis = self.detect_momentum_candles(tf)
        candle_direction = candle_analysis.get("dominant_direction", "neutral")
        has_momentum_candles = candle_analysis.get("has_momentum_confirmation", False)
        momentum_candle_ratio = candle_analysis.get("momentum_candle_ratio", 0.0)

        print(f"  Window: {total} events | BOS: {bos_count} | CHoCH: {choch_count} | "
              f"Bull: {bullish_count} | Bear: {bearish_count} | "
              f"Vol: {volume_ratio:.2f}x | Mom: {momentum_score:.2f} | "
              f"MomCandles: {candle_direction} ({momentum_candle_ratio:.0%})")
        
        # ====================================================================
        # NEUTRAL TRANSITION LOGIC
        # Use NEUTRAL as a decision/transition state instead of jumping phases
        # Flow: TREND -> NEUTRAL (CHoCH) -> RANGING or TREND (confirmed)
        # ====================================================================
        
        current_phase = self.current_phases.get(tf)
        was_uptrend = current_phase and current_phase.phase == Phase.UPTREND
        was_downtrend = current_phase and current_phase.phase == Phase.DOWNTREND
        was_trending = was_uptrend or was_downtrend
        was_neutral = current_phase and current_phase.phase == Phase.NEUTRAL
        was_ranging = current_phase and current_phase.phase == Phase.RANGING
        
        # CHoCH detection
        has_choch = choch_count >= getattr(self.config, 'min_choch_for_range', 1)
        bearish_choch = sum(1 for e in window if e.type == "CHoCH" and e.direction == "bearish")
        bullish_choch = sum(1 for e in window if e.type == "CHoCH" and e.direction == "bullish")
        
        # BOS counts for confirmation
        bullish_bos = sum(1 for e in window if e.type == "BOS" and e.direction == "bullish")
        bearish_bos = sum(1 for e in window if e.type == "BOS" and e.direction == "bearish")
        
        # Recent events for quick decisions - USE TIMEFRAME SCALING
        scaled_decision_events = self.get_scaled_neutral_decision_events(tf)
        recent_n = min(scaled_decision_events, len(window))
        recent_events = window[-recent_n:] if recent_n > 0 else []
        recent_bullish_bos = sum(1 for e in recent_events if e.type == "BOS" and e.direction == "bullish")
        recent_bearish_bos = sum(1 for e in recent_events if e.type == "BOS" and e.direction == "bearish")
        recent_choch = sum(1 for e in recent_events if e.type == "CHoCH")
        
        # Balance detection
        range_balance = getattr(self.config, 'range_balance_threshold', 0.15)
        is_balanced = abs(bullish_ratio - bearish_ratio) < range_balance
        
        if self.config.use_neutral_transition:
            # ================================================================
            # CASE 1: Currently in UPTREND - check for CHoCH to go NEUTRAL
            # ================================================================
            if was_uptrend:
                if bearish_choch > 0:
                    # CHoCH against uptrend - go to NEUTRAL (decision pending)
                    self.neutral_event_count[tf] = 0  # Reset counter when entering neutral
                    confidence = 0.60
                    print(f"  -> NEUTRAL (conf: {confidence:.2%}) [UPTREND_CHOCH - awaiting decision]")
                    return Phase.NEUTRAL, confidence
                
                # Still trending - check if trend continues
                if bullish_ratio >= self.config.uptrend_bos_ratio:
                    confidence = min(1.0, bullish_ratio + (bos_ratio * 0.2))
                    print(f"  -> UPTREND (conf: {confidence:.2%}) [CONTINUING]")
                    return Phase.UPTREND, confidence
            
            # ================================================================
            # CASE 2: Currently in DOWNTREND - check for CHoCH to go NEUTRAL
            # ================================================================
            if was_downtrend:
                if bullish_choch > 0:
                    # CHoCH against downtrend - go to NEUTRAL (decision pending)
                    self.neutral_event_count[tf] = 0  # Reset counter when entering neutral
                    confidence = 0.60
                    print(f"  -> NEUTRAL (conf: {confidence:.2%}) [DOWNTREND_CHOCH - awaiting decision]")
                    return Phase.NEUTRAL, confidence
                
                # Still trending - check if trend continues
                if bearish_ratio >= self.config.downtrend_bos_ratio:
                    confidence = min(1.0, bearish_ratio + (bos_ratio * 0.2))
                    print(f"  -> DOWNTREND (conf: {confidence:.2%}) [CONTINUING]")
                    return Phase.DOWNTREND, confidence
            
            # ================================================================
            # CASE 3: Currently NEUTRAL - decide: TREND or RANGING?
            # NEUTRAL is TEMPORARY - must force decision after max events
            # ================================================================
            if was_neutral:
                # Get scaled thresholds for this timeframe
                scaled_confirm_bos = self.get_scaled_neutral_confirmation_bos(tf)
                scaled_max_events = self.get_scaled_neutral_max_events(tf)
                confirm_choch = self.config.neutral_to_range_choch
                
                # Track events while neutral
                neutral_events = self.neutral_event_count.get(tf, 0) + 1
                self.neutral_event_count[tf] = neutral_events
                
                print(f"  [NEUTRAL] Events seen: {neutral_events}/{scaled_max_events}, need {scaled_confirm_bos} BOS to confirm")
                
                # Check for trend confirmation (strong directional BOS)
                if recent_bullish_bos >= scaled_confirm_bos and recent_bearish_bos == 0:
                    self.neutral_event_count[tf] = 0  # Reset counter
                    confidence = 0.70 + (recent_bullish_bos * 0.1)
                    print(f"  -> UPTREND (conf: {confidence:.2%}) [NEUTRAL_CONFIRMED - {recent_bullish_bos} bullish BOS]")
                    return Phase.UPTREND, min(1.0, confidence)
                
                if recent_bearish_bos >= scaled_confirm_bos and recent_bullish_bos == 0:
                    self.neutral_event_count[tf] = 0  # Reset counter
                    confidence = 0.70 + (recent_bearish_bos * 0.1)
                    print(f"  -> DOWNTREND (conf: {confidence:.2%}) [NEUTRAL_CONFIRMED - {recent_bearish_bos} bearish BOS]")
                    return Phase.DOWNTREND, min(1.0, confidence)
                
                # Check for ranging confirmation (balanced or more CHoCH)
                if recent_choch >= confirm_choch or is_balanced:
                    self.neutral_event_count[tf] = 0  # Reset counter
                    confidence = 0.65 + (choch_ratio * 0.2)
                    print(f"  -> RANGING (conf: {confidence:.2%}) [NEUTRAL_TO_RANGE - balanced/CHoCH]")
                    return Phase.RANGING, min(1.0, confidence)
                
                # ============================================================
                # FORCE DECISION if neutral too long (temporary state expired)
                # ============================================================
                if neutral_events >= scaled_max_events:
                    self.neutral_event_count[tf] = 0  # Reset counter
                    
                    if self.config.neutral_force_trend_bias:
                        # Use slight bias to decide - more bullish = uptrend, more bearish = downtrend
                        if bullish_ratio > bearish_ratio:
                            confidence = 0.55 + (bullish_ratio * 0.2)
                            print(f"  -> UPTREND (conf: {confidence:.2%}) [NEUTRAL_EXPIRED - bullish bias]")
                            return Phase.UPTREND, confidence
                        elif bearish_ratio > bullish_ratio:
                            confidence = 0.55 + (bearish_ratio * 0.2)
                            print(f"  -> DOWNTREND (conf: {confidence:.2%}) [NEUTRAL_EXPIRED - bearish bias]")
                            return Phase.DOWNTREND, confidence
                        else:
                            # Truly balanced - go ranging
                            confidence = 0.60
                            print(f"  -> RANGING (conf: {confidence:.2%}) [NEUTRAL_EXPIRED - balanced]")
                            return Phase.RANGING, confidence
                    else:
                        # Default to ranging when neutral expires
                        confidence = 0.60
                        print(f"  -> RANGING (conf: {confidence:.2%}) [NEUTRAL_EXPIRED - default]")
                        return Phase.RANGING, confidence
                
                # Stay neutral - still gathering data (but limited time)
                confidence = 0.55
                print(f"  -> NEUTRAL (conf: {confidence:.2%}) [DECIDING - {scaled_max_events - neutral_events} events left]")
                return Phase.NEUTRAL, confidence
            
            # ================================================================
            # CASE 4: Currently RANGING - check for breakout to NEUTRAL
            # ================================================================
            if was_ranging:
                if self.config.range_breakout_to_neutral:
                    # Check for potential breakout (consecutive same-direction BOS)
                    if recent_bullish_bos >= 2 and recent_bearish_bos == 0:
                        self.neutral_event_count[tf] = 0  # Reset counter when entering neutral
                        confidence = 0.60
                        print(f"  -> NEUTRAL (conf: {confidence:.2%}) [RANGE_BREAKOUT_PENDING - bullish]")
                        return Phase.NEUTRAL, confidence
                    
                    if recent_bearish_bos >= 2 and recent_bullish_bos == 0:
                        self.neutral_event_count[tf] = 0  # Reset counter when entering neutral
                        confidence = 0.60
                        print(f"  -> NEUTRAL (conf: {confidence:.2%}) [RANGE_BREAKOUT_PENDING - bearish]")
                        return Phase.NEUTRAL, confidence
                
                # Still ranging
                if is_balanced or choch_ratio >= self.config.ranging_choch_threshold:
                    confidence = 0.65 + (0.1 if is_balanced else 0)
                    print(f"  -> RANGING (conf: {confidence:.2%}) [CONTINUING]")
                    return Phase.RANGING, confidence
        
        # ====================================================================
        # FALLBACK: Standard detection (when neutral_transition disabled or no prior phase)
        # ====================================================================

        # UPTREND: Bullish dominance (more bullish events than bearish)
        if bullish_ratio >= self.config.uptrend_bos_ratio and bullish_ratio > bearish_ratio:
            confidence = min(1.0, bullish_ratio + (bos_ratio * 0.2))
            # Bonus for volume-momentum alignment
            if has_volume_spike and has_momentum_candles and candle_direction == "bullish":
                confidence = min(1.0, confidence + self.config.volume_momentum_alignment_bonus)
            note = " [VOL_MOM_ALIGNED]" if (has_volume_spike and candle_direction == "bullish") else ""
            print(f"  -> UPTREND (conf: {confidence:.2%}, method: events){note}")
            return Phase.UPTREND, confidence

        # DOWNTREND: Bearish dominance (more bearish events than bullish)
        if bearish_ratio >= self.config.downtrend_bos_ratio and bearish_ratio > bullish_ratio:
            confidence = min(1.0, bearish_ratio + (bos_ratio * 0.2))
            # Bonus for volume-momentum alignment
            if has_volume_spike and has_momentum_candles and candle_direction == "bearish":
                confidence = min(1.0, confidence + self.config.volume_momentum_alignment_bonus)
            note = " [VOL_MOM_ALIGNED]" if (has_volume_spike and candle_direction == "bearish") else ""
            print(f"  -> DOWNTREND (conf: {confidence:.2%}, method: events){note}")
            return Phase.DOWNTREND, confidence

        # ====================================================================
        # NOTE: Removed MOM_CANDLE_TRIGGER that could override event structure
        # Momentum candles should ENHANCE, not OVERRIDE structural signals
        # ====================================================================

        # ====================================================================
        # RANGING DETECTION - Critical for natural market cycle
        # ====================================================================
        
        has_high_reversals = choch_ratio >= self.config.ranging_choch_threshold
        
        # Standard ranging: balanced events or high reversal count
        if has_high_reversals or is_balanced:
            confidence = min(1.0, 0.55 + choch_ratio + (0.1 if is_balanced else 0))
            print(f"  -> RANGING (conf: {confidence:.2%}, method: events) [BALANCED/HIGH_CHOCH]")
            return Phase.RANGING, confidence

        # Exhaustion detection: trend losing steam -> ranging
        if self.config.detect_exhaustion:
            exhaustion_detected, exhaustion_type = self._detect_trend_exhaustion(
                window, bullish_ratio, bearish_ratio, volume_metrics, momentum_metrics
            )
            if exhaustion_detected:
                confidence = 0.7
                print(f"  -> RANGING (conf: {confidence:.2%}, method: events) [EXHAUSTION: {exhaustion_type}]")
                return Phase.RANGING, confidence

        # Weak directional bias -> still classify as trend but lower confidence
        if bullish_ratio > bearish_ratio:
            confidence = 0.55 + (bullish_ratio * 0.2)
            print(f"  -> UPTREND (conf: {confidence:.2%}, method: events) [WEAK_BIAS]")
            return Phase.UPTREND, confidence
        elif bearish_ratio > bullish_ratio:
            confidence = 0.55 + (bearish_ratio * 0.2)
            print(f"  -> DOWNTREND (conf: {confidence:.2%}, method: events) [WEAK_BIAS]")
            return Phase.DOWNTREND, confidence

        # Truly unknown - default to NEUTRAL (not ranging)
        return Phase.NEUTRAL, 0.5

    def _detect_trend_exhaustion(
        self,
        window: List[Any],
        bullish_ratio: float,
        bearish_ratio: float,
        volume_metrics: Dict[str, Any],
        momentum_metrics: Dict[str, Any]
    ) -> Tuple[bool, str]:
        """
        Detect if current trend is exhausted and likely to enter ranging

        Returns:
            Tuple of (is_exhausted, exhaustion_type)
        """
        if len(window) < self.config.exhaustion_no_new_event_periods:
            return False, ""

        # Determine current trend bias
        if bullish_ratio > bearish_ratio and bullish_ratio >= 0.5:
            trend_direction = "bullish"
        elif bearish_ratio > bullish_ratio and bearish_ratio >= 0.5:
            trend_direction = "bearish"
        else:
            return False, ""  # No clear trend to exhaust

        # Check for no new trend-confirming events recently
        recent_events = window[-self.config.exhaustion_no_new_event_periods:]
        if trend_direction == "bullish":
            recent_bullish_bos = sum(1 for e in recent_events if e.type == "BOS" and e.direction == "bullish")
            no_new_events = recent_bullish_bos == 0
        else:
            recent_bearish_bos = sum(1 for e in recent_events if e.type == "BOS" and e.direction == "bearish")
            no_new_events = recent_bearish_bos == 0

        # Extract metrics
        momentum_score = momentum_metrics.get("momentum_score", 0.5)
        momentum_direction = momentum_metrics.get("momentum_direction", "neutral")
        volume_ratio = volume_metrics.get("volume_ratio", 1.0)

        exhaustion_reasons = []

        # Check 1: No new trend events
        if no_new_events:
            exhaustion_reasons.append("NO_NEW_BOS")

        # Check 2: Momentum weakening or opposing
        if momentum_score < self.config.exhaustion_momentum_threshold:
            exhaustion_reasons.append("LOW_MOMENTUM")
        elif trend_direction == "bullish" and momentum_direction == "bearish":
            exhaustion_reasons.append("MOMENTUM_DIVERGENCE")
        elif trend_direction == "bearish" and momentum_direction == "bullish":
            exhaustion_reasons.append("MOMENTUM_DIVERGENCE")

        # Check 3: Volume dropping significantly
        if volume_ratio < self.config.exhaustion_volume_drop_threshold:
            exhaustion_reasons.append("VOLUME_DROP")

        # Exhaustion detected if 2+ signals present
        is_exhausted = len(exhaustion_reasons) >= 2

        return is_exhausted, "+".join(exhaustion_reasons) if is_exhausted else ""

    def _classify_phase_from_swings(
        self,
        swings: List[Dict[str, Any]],
        current_timestamp: int,
        tf: str,
        volume_metrics: Dict[str, Any],
        momentum_metrics: Dict[str, Any]
    ) -> Tuple[Phase, float]:
        """
        FALLBACK: Classify phase based on swing structure with volume/momentum

        Uses swing structure labels (HH, HL, LH, LL) to infer trend
        Now enhanced with volume spike + momentum candle detection for immediate triggers

        Args:
            swings: All swings for this timeframe
            current_timestamp: Current timestamp for recency filtering
            tf: Timeframe
            volume_metrics: Volume metrics dictionary
            momentum_metrics: Momentum metrics dictionary

        Returns:
            Tuple of (Phase, confidence_score)
        """
        if not swings:
            return Phase.NEUTRAL, 0.0

        # Get recent swings (within lookback window)
        recent_swings = sorted(swings, key=lambda s: s.get("timestamp", 0))
        recent_swings = recent_swings[-self.config.swing_lookback_window:]

        if len(recent_swings) < 3:
            return Phase.NEUTRAL, 0.3

        # Count structure types
        hh_count = sum(1 for s in recent_swings if s.get("structure") == "HH")
        hl_count = sum(1 for s in recent_swings if s.get("structure") == "HL")
        ll_count = sum(1 for s in recent_swings if s.get("structure") == "LL")
        lh_count = sum(1 for s in recent_swings if s.get("structure") == "LH")

        total = len(recent_swings)

        # Calculate trend indicators
        bullish_structures = hh_count + hl_count
        bearish_structures = ll_count + lh_count

        bullish_ratio = bullish_structures / total if total > 0 else 0
        bearish_ratio = bearish_structures / total if total > 0 else 0

        # Extract volume and momentum info
        volume_ratio = volume_metrics.get("volume_ratio", 1.0)
        volume_score = volume_metrics.get("volume_score", 0.5)
        has_volume_spike = volume_metrics.get("has_spike", False)
        has_extreme_spike = volume_ratio >= self.config.immediate_volume_spike_threshold

        momentum_score = momentum_metrics.get("momentum_score", 0.5)
        momentum_direction = momentum_metrics.get("momentum_direction", "neutral")
        
        # Get momentum candle analysis for enhanced detection
        candle_analysis = self.detect_momentum_candles(tf)
        candle_direction = candle_analysis.get("dominant_direction", "neutral")
        has_momentum_candles = candle_analysis.get("has_momentum_confirmation", False)

        print(f"  Swing analysis: HH:{hh_count} HL:{hl_count} LL:{ll_count} LH:{lh_count} | "
              f"Vol: {volume_ratio:.2f}x | Mom: {momentum_score:.2f} | "
              f"MomCandles: {candle_direction}")

        # ====================================================================
        # STRUCTURE-FIRST APPROACH
        # Volume/Momentum can ENHANCE but NOT override swing structure
        # The swing structure (HH/HL/LL/LH) is the primary signal
        # ====================================================================
        
        # UPTREND: Dominance of HH and HL (STRUCTURE-BASED)
        if bullish_ratio >= self.config.swing_uptrend_ratio:
            confidence = min(0.8, bullish_ratio)  # Lower confidence than events
            # Bonus for volume/momentum alignment
            if has_volume_spike and momentum_direction == "bullish":
                confidence = min(0.9, confidence + self.config.volume_momentum_alignment_bonus)
            note = " [VOL_SPIKE]" if has_volume_spike else ""
            print(f"  -> UPTREND (conf: {confidence:.2%}, method: swings){note}")
            return Phase.UPTREND, confidence

        # DOWNTREND: Dominance of LL and LH (ORIGINAL LOGIC)
        if bearish_ratio >= self.config.swing_downtrend_ratio:
            confidence = min(0.8, bearish_ratio)
            # Bonus for volume/momentum alignment
            if has_volume_spike and momentum_direction == "bearish":
                confidence = min(0.9, confidence + self.config.volume_momentum_alignment_bonus)
            note = " [VOL_SPIKE]" if has_volume_spike else ""
            print(f"  -> DOWNTREND (conf: {confidence:.2%}, method: swings){note}")
            return Phase.DOWNTREND, confidence

        # High volume + momentum can push uncertain structure to trend
        if volume_ratio >= self.config.high_volume_threshold and has_momentum_candles:
            if candle_direction == "bullish" and bullish_ratio > bearish_ratio:
                confidence = 0.65
                print(f"  -> UPTREND (conf: {confidence:.2%}, method: swings) [HIGH_VOL + MOM_CANDLES]")
                return Phase.UPTREND, confidence
            
            elif candle_direction == "bearish" and bearish_ratio > bullish_ratio:
                confidence = 0.65
                print(f"  -> DOWNTREND (conf: {confidence:.2%}, method: swings) [HIGH_VOL + MOM_CANDLES]")
                return Phase.DOWNTREND, confidence

        # ====================================================================
        # RANGING DETECTION (SWING-BASED)
        # ====================================================================
        range_balance = getattr(self.config, 'range_balance_threshold', 0.15)
        is_balanced = abs(bullish_ratio - bearish_ratio) < range_balance
        
        # Mixed signals (HH with LL, or HL with LH) = ranging
        has_mixed_signals = (hh_count > 0 and ll_count > 0) or (hl_count > 0 and lh_count > 0)
        
        if is_balanced or has_mixed_signals:
            confidence = 0.60 + (0.1 if has_mixed_signals else 0)
            reason = "BALANCED" if is_balanced else "MIXED_SIGNALS"
            print(f"  -> RANGING (conf: {confidence:.2%}, method: swings) [{reason}]")
            return Phase.RANGING, confidence
        
        # Directional bias -> trend
        if bullish_ratio > bearish_ratio:
            confidence = 0.55 + (bullish_ratio * 0.2)
            print(f"  -> UPTREND (conf: {confidence:.2%}, method: swings) [DIRECTIONAL_BIAS]")
            return Phase.UPTREND, confidence
        elif bearish_ratio > bullish_ratio:
            confidence = 0.55 + (bearish_ratio * 0.2)
            print(f"  -> DOWNTREND (conf: {confidence:.2%}, method: swings) [DIRECTIONAL_BIAS]")
            return Phase.DOWNTREND, confidence

        return Phase.RANGING, 0.5
    
    def _analyze_swings_only(
        self,
        swings_by_tf: Dict[str, List[Dict[str, Any]]],
        tf_filter: Optional[str] = None,
        chart_data_by_tf: Optional[Dict[str, Dict[str, Any]]] = None
    ) -> Dict[str, List[PhaseSegment]]:
        """
        Emergency fallback: Analyze using only swings (no events)

        This happens when event_scanner produces no events
        """
        print(f"\n[PHASE_ANALYZER] No events - using SWING-ONLY analysis")

        # Update candle cache if provided
        if chart_data_by_tf:
            for tf, chart_data in chart_data_by_tf.items():
                self.set_candle_data(tf, chart_data)

        for tf, swings in swings_by_tf.items():
            if tf_filter and tf != tf_filter:
                continue

            if not swings:
                continue

            # Use most recent timestamp as current
            sorted_swings = sorted(swings, key=lambda s: s.get("timestamp", 0))
            if not sorted_swings:
                continue

            # Get chart data start for this timeframe and normalize timestamp
            chart_data = self.candle_cache.get(tf) or (chart_data_by_tf.get(tf) if chart_data_by_tf else None)
            raw_chart_start = chart_data.get("x", [None])[0] if chart_data else None
            
            # Normalize chart_start_ts to integer
            if raw_chart_start is None:
                chart_start_ts = sorted_swings[0].get("timestamp", 0)
            elif isinstance(raw_chart_start, str):
                from datetime import datetime
                try:
                    dt = datetime.fromisoformat(raw_chart_start.replace('Z', '+00:00'))
                    chart_start_ts = int(dt.timestamp() * 1000)
                except:
                    chart_start_ts = sorted_swings[0].get("timestamp", 0)
            elif isinstance(raw_chart_start, (int, float)):
                chart_start_ts = int(raw_chart_start) if raw_chart_start > 1e12 else int(raw_chart_start * 1000)
            else:
                chart_start_ts = sorted_swings[0].get("timestamp", 0)
                
            current_timestamp = sorted_swings[-1].get("timestamp", 0)

            # Calculate volume and momentum for this timeframe
            volume_metrics = self.calculate_volume_metrics(swings, tf)
            momentum_metrics = self.calculate_momentum_metrics(swings, tf)

            # ====================================================================
            # DATA SUFFICIENCY CHECK - Require enough data before making decisions
            # If we don't have enough data, default to NEUTRAL phase
            # ====================================================================
            is_sufficient, missing_requirements = self.check_data_sufficiency(
                tf, [], swings, volume_metrics, momentum_metrics  # No events in swings-only mode
            )
            
            if not is_sufficient:
                print(f"  [{tf}] INSUFFICIENT DATA for phase decision (swings-only): {', '.join(missing_requirements)}")
                print(f"  [{tf}] -> NEUTRAL phase (confidence: {self.config.neutral_confidence:.0%})")
                
                # Calculate price bounds from actual candle data
                phase_high, phase_low = self._get_price_bounds_from_candles(tf)
                # Fallback to swings if candle data not available
                if phase_high is None or phase_low is None:
                    phase_high, phase_low = self._get_price_bounds_from_swings(sorted_swings)
                # Create NEUTRAL phase since we don't have enough data
                segment = PhaseSegment(
                    phase=Phase.NEUTRAL,
                    tf=tf,
                    start_timestamp=chart_start_ts if chart_start_ts else sorted_swings[0].get("timestamp", 0),
                    end_timestamp=None,  # Active phase
                    confidence=self.config.neutral_confidence,
                    highest_price=phase_high,
                    lowest_price=phase_low,
                    detection_method="insufficient_data"
                )
                self.phases[tf].append(segment)
                self.current_phases[tf] = segment
                continue  # Don't proceed with normal classification

            # Check for immediate volume-momentum trigger first
            immediate_phase, immediate_confidence = self.check_immediate_volume_trigger(
                tf, volume_metrics, momentum_metrics
            )
            
            if immediate_phase is not None and immediate_confidence >= self.config.confidence_threshold:
                # Calculate price bounds from actual candle data
                phase_high, phase_low = self._get_price_bounds_from_candles(tf)
                # Fallback to swings if candle data not available
                if phase_high is None or phase_low is None:
                    phase_high, phase_low = self._get_price_bounds_from_swings(sorted_swings)
                # Volume-momentum trigger takes priority - create phase from chart start
                segment = PhaseSegment(
                    phase=immediate_phase,
                    tf=tf,
                    start_timestamp=chart_start_ts if chart_start_ts else current_timestamp,
                    end_timestamp=None,  # Active phase
                    confidence=immediate_confidence,
                    highest_price=phase_high,
                    lowest_price=phase_low,
                    detection_method="volume_momentum"
                )
                self.phases[tf].append(segment)
                self.current_phases[tf] = segment
                print(f"  [{tf}] Volume-Momentum triggered {immediate_phase.value} (swings-only mode)")
                continue

            phase_type, confidence = self._classify_phase_from_swings(
                swings, current_timestamp, tf, volume_metrics, momentum_metrics
            )

            # Create phase covering the full chart data range
            if confidence >= self.config.confidence_threshold:
                # Calculate price bounds from actual candle data
                phase_high, phase_low = self._get_price_bounds_from_candles(tf)
                # Fallback to swings if candle data not available
                if phase_high is None or phase_low is None:
                    phase_high, phase_low = self._get_price_bounds_from_swings(sorted_swings)
                segment = PhaseSegment(
                    phase=phase_type,
                    tf=tf,
                    start_timestamp=chart_start_ts if chart_start_ts else sorted_swings[0].get("timestamp", 0),
                    end_timestamp=None,  # Active phase
                    confidence=confidence,
                    highest_price=phase_high,
                    lowest_price=phase_low,
                    detection_method="swings"
                )
                self.phases[tf].append(segment)
                self.current_phases[tf] = segment
                print(f"  [{tf}] Created swing-only phase {phase_type.value} from chart start")

        # Post-process: filter out phases that are too short
        self._filter_short_phases()
        
        return self.phases
    
    def _update_phase(
        self,
        tf: str,
        new_phase: Phase,
        confidence: float,
        timestamp: int,
        price: Optional[float],
        detection_method: str = "events",
        event_type: Optional[str] = None,
        event_direction: Optional[str] = None,
        origin_price: Optional[float] = None  # The price level that starts the phase (swing low for uptrend, swing high for downtrend)
    ) -> None:
        """Update phase state when phase changes
        
        Args:
            tf: Timeframe
            new_phase: The detected phase
            confidence: Confidence score
            timestamp: Event timestamp
            price: Price at event (trigger price)
            detection_method: "events" or "swings"
            event_type: "BOS" or "CHoCH" (optional, for event counting)
            event_direction: "bullish" or "bearish" (optional)
            origin_price: The swing low/high that starts the phase - used for invalidation
        """
        current = self.current_phases.get(tf)
        
        # Start new phase if none exists
        if current is None:
            if confidence >= self.config.confidence_threshold:
                # Determine origin prices for invalidation based on phase type:
                # - UPTREND: origin_low is where we'd invalidate if price drops below
                # - DOWNTREND: origin_high is where we'd invalidate if price rises above
                # 
                # The origin_price passed in is the broken_price from the event:
                # - For bullish events: broken_price is a swing HIGH (we broke above it)
                # - For bearish events: broken_price is a swing LOW (we broke below it)
                #
                # So for proper invalidation:
                # - UPTREND (from bullish event): use price as origin_low (the current low)
                # - DOWNTREND (from bearish event): use price as origin_high (the current high)
                
                if new_phase == Phase.UPTREND:
                    # Uptrend invalidates if price drops below the starting point
                    origin_low_val = origin_price if origin_price is not None else price
                    origin_high_val = price  # Not used for uptrend invalidation
                elif new_phase == Phase.DOWNTREND:
                    # Downtrend invalidates if price rises above the starting point
                    origin_high_val = price  # Use current trigger price as the high
                    origin_low_val = origin_price if origin_price is not None else price  # Not used for downtrend invalidation
                else:
                    # Ranging/Neutral - use current price for both
                    origin_high_val = price
                    origin_low_val = price
                
                segment = PhaseSegment(
                    phase=new_phase,
                    tf=tf,
                    start_timestamp=timestamp,
                    confidence=confidence,
                    highest_price=price,
                    lowest_price=price,
                    origin_high=origin_high_val,  # Fixed at phase start - invalidation level for downtrend
                    origin_low=origin_low_val,    # Fixed at phase start - invalidation level for uptrend
                    detection_method=detection_method,
                    bos_count=1 if event_type == "BOS" else 0,
                    choch_count=1 if event_type == "CHoCH" else 0,
                    bullish_events=1 if event_direction == "bullish" else 0,
                    bearish_events=1 if event_direction == "bearish" else 0
                )
                self.current_phases[tf] = segment
                self.phases[tf].append(segment)
                
                origin_str = f"high={origin_high_val:.2f}, low={origin_low_val:.2f}" if origin_high_val is not None else "N/A"
                print(f"  [{tf}] Started {new_phase.value} phase @ {timestamp} with origin={origin_str}")
                
                if self.config.verbose:
                    self.logger.info(
                        f"[{tf}] Started {new_phase.value} phase @ {timestamp} "
                        f"(method: {detection_method}, origin: {effective_origin})"
                    )
            return
        
        # Update event counts for current phase
        if event_type == "BOS":
            current.bos_count += 1
        elif event_type == "CHoCH":
            current.choch_count += 1
        if event_direction == "bullish":
            current.bullish_events += 1
        elif event_direction == "bearish":
            current.bearish_events += 1
        
        # ================================================================
        # CAPTURE RANGE BOUNDS BEFORE UPDATING
        # This is critical for range breakout detection - we need to check
        # against the PREVIOUS bounds, not the updated ones
        # ================================================================
        range_high_before_update = current.highest_price
        range_low_before_update = current.lowest_price
        
        # Update price range
        if price is not None:
            if current.highest_price is None or price > current.highest_price:
                current.highest_price = price
            if current.lowest_price is None or price < current.lowest_price:
                current.lowest_price = price

            # Update highest/lowest price tracking (for rendering the phase box)
            if current.highest_price is None or price > current.highest_price:
                current.highest_price = price
            if current.lowest_price is None or price < current.lowest_price:
                current.lowest_price = price

            # ================================================================
            # ORIGIN BOUNDS - FIXED at phase start, NOT updated
            # These are the invalidation levels:
            # - UPTREND: origin_low is the LOW at phase start - break below = invalid
            # - DOWNTREND: origin_high is the HIGH at phase start - break above = invalid
            # Origin should NOT be updated during the phase - it's the starting reference
            # ================================================================
            # Origins are set at phase creation and should NOT be modified here
            # We only track highest_price/lowest_price for phase box rendering

        # ================================================================
        # ORIGIN INVALIDATION CHECK
        # UPTREND is invalid if price drops below the starting low (origin_low)
        # DOWNTREND is invalid if price rises above the starting high (origin_high)
        # ================================================================
        origin_invalidated = False
        if price is not None:
            if current.phase == Phase.UPTREND and current.origin_low is not None:
                # Uptrend invalidated if price breaks below the phase start low
                if price < current.origin_low:
                    origin_invalidated = True
                    print(f"  [{tf}] [INVALIDATION] UPTREND invalid: price {price:.2f} dropped below phase start {current.origin_low:.2f}")

            elif current.phase == Phase.DOWNTREND and current.origin_high is not None:
                # Downtrend invalidated if price breaks above the phase start high
                if price > current.origin_high:
                    origin_invalidated = True
                    print(f"  [{tf}] [INVALIDATION] DOWNTREND invalid: price {price:.2f} rose above phase start {current.origin_high:.2f}")

        # If origin is invalidated, force end the current phase and start fresh
        if origin_invalidated:
            # End the current phase
            current.end_timestamp = timestamp

            # Normalize timestamps for duration calc
            start_ts_sec = current.start_timestamp // 1000 if current.start_timestamp > 1e12 else current.start_timestamp
            ts_sec = timestamp // 1000 if timestamp > 1e12 else timestamp
            duration = ts_sec - start_ts_sec
            total_events = current.bos_count + current.choch_count

            print(f"  [{tf}] [INVALIDATION] Ended {current.phase.value} phase due to origin break (dur: {duration}s, events: {total_events})")

            # Start a new NEUTRAL phase - we need to re-analyze to determine the new direction
            segment = PhaseSegment(
                phase=Phase.NEUTRAL,
                tf=tf,
                start_timestamp=timestamp,
                confidence=self.config.neutral_confidence,
                highest_price=price,
                lowest_price=price,
                origin_high=price,
                origin_low=price,
                detection_method="invalidation",
                bos_count=0,
                choch_count=0,
                bullish_events=0,
                bearish_events=0
            )
            self.current_phases[tf] = segment
            self.phases[tf].append(segment)

            print(f"  [{tf}] [INVALIDATION] Started NEUTRAL phase at {timestamp} - will re-analyze for new direction")
            return  # Exit early - don't process phase change logic

        # ================================================================
        # NEUTRAL PHASE ABSORPTION
        # When transitioning FROM NEUTRAL to an actual phase (UPTREND/DOWNTREND/RANGING),
        # absorb the NEUTRAL segment - remove it and extend the new phase back to NEUTRAL's start
        # This makes NEUTRAL truly temporary - it's just a placeholder until we identify the real phase
        # ================================================================
        is_from_neutral = current.phase == Phase.NEUTRAL
        is_to_actual_phase = new_phase in (Phase.UPTREND, Phase.DOWNTREND, Phase.RANGING)
        
        if is_from_neutral and is_to_actual_phase and confidence >= self.config.confidence_threshold:
            # Get NEUTRAL's start timestamp and price bounds to carry forward
            neutral_start = current.start_timestamp
            neutral_high = current.highest_price
            neutral_low = current.lowest_price
            
            # Remove the NEUTRAL segment from the phases list
            if self.phases[tf] and self.phases[tf][-1] == current:
                self.phases[tf].pop()
                print(f"  [{tf}] [NEUTRAL_ABSORBED] Removed temporary NEUTRAL phase")
            
            # Determine origin prices for invalidation based on phase type:
            # - UPTREND: origin_low is the low where we'd invalidate if price drops below
            # - DOWNTREND: origin_high is the high where we'd invalidate if price rises above
            #
            # Note: origin_price from event is broken_price which is:
            # - For bullish events: a swing HIGH (we broke above it)
            # - For bearish events: a swing LOW (we broke below it)
            #
            # So we need different logic per phase type:
            if new_phase == Phase.UPTREND:
                # Use origin_price (broken swing high) or neutral_low for origin_low
                origin_low_val = origin_price if origin_price is not None else neutral_low
                origin_high_val = neutral_high  # Not used for uptrend invalidation
            elif new_phase == Phase.DOWNTREND:
                # For downtrend invalidation, use neutral_high or current price (NOT broken_price which is a low)
                origin_high_val = neutral_high if neutral_high is not None else price
                origin_low_val = neutral_low  # Not used for downtrend invalidation
            else:
                # Ranging - use neutral bounds
                origin_high_val = neutral_high
                origin_low_val = neutral_low
            
            # Create the actual phase starting from when NEUTRAL started
            segment = PhaseSegment(
                phase=new_phase,
                tf=tf,
                start_timestamp=neutral_start,  # Start from NEUTRAL's start
                confidence=confidence,
                highest_price=max(neutral_high, price) if neutral_high and price else (neutral_high or price),
                lowest_price=min(neutral_low, price) if neutral_low and price else (neutral_low or price),
                origin_high=origin_high_val,  # Fixed at phase start - invalidation level for downtrend
                origin_low=origin_low_val,    # Fixed at phase start - invalidation level for uptrend
                detection_method=detection_method,
                bos_count=current.bos_count + (1 if event_type == "BOS" else 0),
                choch_count=current.choch_count + (1 if event_type == "CHoCH" else 0),
                bullish_events=current.bullish_events + (1 if event_direction == "bullish" else 0),
                bearish_events=current.bearish_events + (1 if event_direction == "bearish" else 0)
            )
            self.current_phases[tf] = segment
            self.phases[tf].append(segment)
            
            # Reset neutral counter
            self.neutral_event_count[tf] = 0
            
            origin_info = f"origin_high={origin_high_val:.2f}" if origin_high_val else "N/A"
            print(f"  [{tf}] [NEUTRAL_ABSORBED] Created {new_phase.value} phase from {neutral_start} ({origin_info})")
            return  # Exit early - we've handled the transition

        # Check if phase changed
        if new_phase != current.phase and confidence >= self.config.confidence_threshold:
            # Normalize timestamps - convert ms to seconds if needed
            start_ts_sec = current.start_timestamp // 1000 if current.start_timestamp > 1e12 else current.start_timestamp
            ts_sec = timestamp // 1000 if timestamp > 1e12 else timestamp
            duration = ts_sec - start_ts_sec
            total_events = current.bos_count + current.choch_count
            
            # Use timeframe-aware minimum duration
            min_duration = self.get_min_phase_duration_for_tf(tf)
            
            # Require BOTH minimum duration AND minimum events before changing phase
            min_events_met = total_events >= self.config.min_phase_events
            min_duration_met = duration >= min_duration
            
            # ================================================================
            # RANGE BREAKOUT VALIDATION
            # When transitioning FROM a RANGING phase to UPTREND/DOWNTREND,
            # require price to break AND close above/below the range bounds
            # Use the bounds BEFORE this price update to detect breakout
            # ================================================================
            range_breakout_valid = True  # Default: allow transition
            
            if current.phase == Phase.RANGING and new_phase in (Phase.UPTREND, Phase.DOWNTREND):
                range_high = range_high_before_update
                range_low = range_low_before_update
                
                if price is not None and range_high is not None and range_low is not None:
                    if new_phase == Phase.UPTREND:
                        # Must close ABOVE range high for uptrend breakout
                        range_breakout_valid = price > range_high
                        if range_breakout_valid:
                            print(f"  [{tf}] Range BREAKOUT confirmed: price {price:.2f} > range high {range_high:.2f} -> UPTREND")
                        elif self.config.verbose:
                            print(f"  [{tf}] Range breakout blocked: price {price} not above range high {range_high}")
                    elif new_phase == Phase.DOWNTREND:
                        # Must close BELOW range low for downtrend breakout
                        range_breakout_valid = price < range_low
                        if range_breakout_valid:
                            print(f"  [{tf}] Range BREAKDOWN confirmed: price {price:.2f} < range low {range_low:.2f} -> DOWNTREND")
                        elif self.config.verbose:
                            print(f"  [{tf}] Range breakout blocked: price {price} not below range low {range_low}")
                else:
                    # If we don't have price bounds, allow transition but log
                    if self.config.verbose:
                        print(f"  [{tf}] Range breakout check skipped: missing price data")
            
            if min_duration_met and min_events_met and range_breakout_valid:
                # End current phase
                current.end_timestamp = timestamp

                print(f"  [{tf}] [OK] Phase change: {current.phase.value} -> {new_phase.value} (dur: {duration}s >= {min_duration}s, events: {total_events})")

                if self.config.verbose:
                    self.logger.info(
                        f"[{tf}] Ended {current.phase.value} phase "
                        f"(duration: {duration}s, events: {total_events}, method: {current.detection_method})"
                    )

                # Determine origin prices for invalidation based on phase type
                if new_phase == Phase.UPTREND:
                    origin_low_val = origin_price if origin_price is not None else price
                    origin_high_val = price
                elif new_phase == Phase.DOWNTREND:
                    origin_high_val = price  # Use current trigger price as the high
                    origin_low_val = origin_price if origin_price is not None else price
                else:
                    origin_high_val = price
                    origin_low_val = price

                # Start new phase
                segment = PhaseSegment(
                    phase=new_phase,
                    tf=tf,
                    start_timestamp=timestamp,
                    confidence=confidence,
                    highest_price=price,
                    lowest_price=price,
                    origin_high=origin_high_val,  # Fixed at phase start - invalidation level for downtrend
                    origin_low=origin_low_val,    # Fixed at phase start - invalidation level for uptrend
                    detection_method=detection_method,
                    bos_count=1 if event_type == "BOS" else 0,
                    choch_count=1 if event_type == "CHoCH" else 0,
                    bullish_events=1 if event_direction == "bullish" else 0,
                    bearish_events=1 if event_direction == "bearish" else 0
                )
                self.current_phases[tf] = segment
                self.phases[tf].append(segment)

                origin_info = f"origin_high={origin_high_val:.2f}, origin_low={origin_low_val:.2f}" if origin_high_val else "origin=N/A"
                print(f"  [{tf}] Created new {new_phase.value} phase at {timestamp} ({origin_info})")

                if self.config.verbose:
                    self.logger.info(
                        f"[{tf}] Started {new_phase.value} phase @ {timestamp} "
                        f"(method: {detection_method})"
                    )
            else:
                # Not enough data to change - just update confidence
                # Don't change the phase type yet
                current.confidence = max(current.confidence, confidence)
                if self.config.verbose:
                    reason = []
                    if not min_duration_met:
                        reason.append(f"duration {duration}s < {min_duration}s")
                    if not min_events_met:
                        reason.append(f"events {total_events} < {self.config.min_phase_events}")
                    if not range_breakout_valid:
                        reason.append(f"range breakout not confirmed")
                    self.logger.info(f"[{tf}] Phase change blocked: {', '.join(reason)}")
    
    def get_current_phase(self, tf: str) -> Optional[PhaseSegment]:
        """Get the current active phase for a timeframe"""
        return self.current_phases.get(tf)
    
    def get_phases(
        self,
        tf: Optional[str] = None,
        phase_type: Optional[Phase] = None,
        active_only: bool = False
    ) -> List[PhaseSegment]:
        """Get phase segments with optional filtering"""
        if tf:
            phases = self.phases.get(tf, [])
        else:
            phases = []
            for tf_phases in self.phases.values():
                phases.extend(tf_phases)
        
        if phase_type:
            phases = [p for p in phases if p.phase == phase_type]
        
        if active_only:
            phases = [p for p in phases if p.is_active]
        
        return phases
    
    def export_phases(
        self,
        filepath: str = "market_phases.json",
        tf: Optional[str] = None
    ) -> None:
        """Export phases to JSON file"""
        phases = self.get_phases(tf=tf)
        phases_dict = [p.to_dict() for p in phases]
        
        import os
        os.makedirs(os.path.dirname(filepath) or '.', exist_ok=True)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(phases_dict, f, indent=2, ensure_ascii=False)
        
        self.logger.info(f"Exported {len(phases_dict)} phases to {filepath}")
    
    def print_statistics(self, title: str = "Phase Analysis Statistics") -> None:
        """Print comprehensive statistics"""
        all_phases = self.get_phases()
        
        if not all_phases:
            print(f"\n{'=' * 70}")
            print(f"{title:^70}")
            print(f"{'=' * 70}")
            print("No phases detected yet")
            print(f"{'=' * 70}\n")
            return
        
        total = len(all_phases)
        active_count = len([p for p in all_phases if p.is_active])
        
        # Detection method breakdown
        event_based = len([p for p in all_phases if p.detection_method == "events"])
        swing_based = len([p for p in all_phases if p.detection_method == "swings"])
        
        # Phase type breakdown
        phase_counts = defaultdict(int)
        for p in all_phases:
            phase_counts[p.phase.value] += 1
        
        # Timeframe breakdown
        tf_counts = defaultdict(int)
        for p in all_phases:
            tf_counts[p.tf] += 1
        
        # Duration and confidence
        completed = [p for p in all_phases if not p.is_active]
        if completed:
            durations = [p.duration for p in completed if p.duration]
            avg_duration = sum(durations) / len(durations) if durations else 0
        else:
            avg_duration = 0
        
        confidences = [p.confidence for p in all_phases]
        avg_confidence = sum(confidences) / len(confidences) if confidences else 0
        
        # Print
        print(f"\n{'=' * 70}")
        print(f"{title:^70}")
        print(f"{'=' * 70}")
        
        print(f"\n{'OVERVIEW':^70}")
        print(f"{'-' * 70}")
        print(f"  Total Phases:       {total:>6}")
        print(f"  Active Phases:      {active_count:>6}")
        print(f"  Completed Phases:   {len(completed):>6}")
        
        print(f"\n{'DETECTION METHOD':^70}")
        print(f"{'-' * 70}")
        print(f"  Event-Based:        {event_based:>6} ({event_based/total*100:.1f}%)")
        print(f"  Swing-Based:        {swing_based:>6} ({swing_based/total*100:.1f}%)")
        
        print(f"\n{'PHASE DISTRIBUTION':^70}")
        print(f"{'-' * 70}")
        for phase_name, count in sorted(phase_counts.items(), key=lambda x: x[1], reverse=True):
            print(f"  {phase_name.upper():15} {count:>6} ({count/total*100:.1f}%)")
        
        print(f"\n{'TIMEFRAME BREAKDOWN':^70}")
        print(f"{'-' * 70}")
        for tf, count in sorted(tf_counts.items()):
            print(f"  {tf:>6}: {count:>6} phases ({count/total*100:.1f}%)")
        
        if completed:
            print(f"\n{'METRICS':^70}")
            print(f"{'-' * 70}")
            print(f"  Avg Duration:       {avg_duration:>8.0f} seconds ({avg_duration/60:.1f} min)")
            print(f"  Avg Confidence:     {avg_confidence:>7.2%}")
        
        if self.current_phases:
            print(f"\n{'CURRENT ACTIVE PHASES':^70}")
            print(f"{'-' * 70}")
            for tf, phase in sorted(self.current_phases.items()):
                duration = int(datetime.now().timestamp()) - phase.start_timestamp
                print(f"  [{tf:>4}] {phase.phase.value.upper():12} "
                      f"(conf: {phase.confidence:.2%}, "
                      f"dur: {duration/60:.1f}min, "
                      f"method: {phase.detection_method})")
        
        print(f"\n{'=' * 70}\n")


def analyze_events(
    events: List[Any],
    config: Optional[PhaseAnalyzerConfig] = None,
    swings_by_tf: Optional[Dict[str, List[Dict[str, Any]]]] = None
) -> PhaseAnalyzer:
    """
    Convenience function to analyze events
    
    Args:
        events: List of StructureEvent objects
        config: Optional config
        swings_by_tf: Optional swings for fallback
    
    Returns:
        PhaseAnalyzer instance
    """
    analyzer = PhaseAnalyzer(config)
    analyzer.analyze(events, swings_by_tf=swings_by_tf)
    return analyzer


__all__ = [
    'PhaseAnalyzer',
    'PhaseAnalyzerConfig',
    'Phase',
    'PhaseSegment',
    'analyze_events',
]