"""
Chart Narrator Module
Generates step-by-step narrative explanations of chart patterns

This module analyzes detected swings, BOS, CHoCH, momentum, volume, 
and range data to produce human-readable explanations that can be
displayed as popup cards on the chart.

Each narration step includes:
- A title describing what's happening
- A detailed explanation in plain English
- The chart elements to highlight
- The timestamp/index range for the event
- The category of the insight (structure, momentum, volume, range)
"""

from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field, asdict
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class NarrationCategory(str, Enum):
    """Categories of chart narration"""
    STRUCTURE = "structure"      # Market structure (swings, BOS, CHoCH)
    MOMENTUM = "momentum"        # Momentum shifts and divergences
    VOLUME = "volume"           # Volume patterns and confirmations
    RANGE = "range"             # Consolidation and range analysis
    PHASE = "phase"             # Market phase transitions
    OVERVIEW = "overview"       # General market overview


class HighlightType(str, Enum):
    """Types of chart elements to highlight"""
    SWING_HIGH = "swing_high"
    SWING_LOW = "swing_low"
    BOS_LINE = "bos_line"
    CHOCH_LINE = "choch_line"
    RANGE_ZONE = "range_zone"
    MOMENTUM_ZONE = "momentum_zone"
    VOLUME_BAR = "volume_bar"
    PRICE_RANGE = "price_range"


@dataclass
class ChartHighlight:
    """Describes what to highlight on the chart"""
    type: str                           # HighlightType value
    indices: List[int] = field(default_factory=list)  # Bar indices to highlight
    price_levels: List[float] = field(default_factory=list)  # Price levels
    color: str = "#FFD700"             # Highlight color
    duration_ms: int = 2000            # How long to show highlight
    pulse: bool = True                  # Whether to pulse/glow
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass 
class NarrationStep:
    """A single step in the chart narration"""
    id: int                             # Step number
    title: str                          # Short title for the step
    description: str                    # Detailed explanation
    category: str                       # NarrationCategory value
    highlights: List[ChartHighlight] = field(default_factory=list)
    index_start: int = 0               # Start index on chart
    index_end: int = 0                 # End index on chart
    timestamp_start: Optional[int] = None  # Start timestamp (Unix)
    timestamp_end: Optional[int] = None    # End timestamp (Unix)
    importance: str = "normal"         # "critical", "high", "normal", "low"
    
    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d['highlights'] = [h.to_dict() if isinstance(h, ChartHighlight) else h for h in self.highlights]
        return d


class ChartNarrator:
    """
    Generates narrative explanations for chart patterns
    
    Takes data from various scanners and produces a sequence of
    NarrationSteps that explain what's happening on the chart.
    """
    
    def __init__(self, chart_data: Dict[str, Any], timeframe: str = "1h"):
        """
        Initialize the narrator with chart data
        
        Args:
            chart_data: OHLCV data with x, open, high, low, close, volume arrays
            timeframe: Current chart timeframe
        """
        self.chart_data = chart_data
        self.timeframe = timeframe
        self.steps: List[NarrationStep] = []
        self.step_counter = 0
        
    def _next_step_id(self) -> int:
        self.step_counter += 1
        return self.step_counter
    
    def _get_timestamp(self, index: int) -> Optional[int]:
        """Get timestamp for a given bar index"""
        try:
            xs = self.chart_data.get("x", [])
            if 0 <= index < len(xs):
                return xs[index]
        except Exception:
            pass
        return None
    
    def generate_overview(self, 
                          macro_swings: List[Dict[str, Any]],
                          phases: Optional[List[Dict[str, Any]]] = None) -> NarrationStep:
        """
        Generate an overview step describing the general market condition
        
        Args:
            macro_swings: List of detected macro swings with structure labels
            phases: Optional list of detected market phases
            
        Returns:
            NarrationStep with market overview
        """
        if not macro_swings:
            return NarrationStep(
                id=self._next_step_id(),
                title="Market Overview",
                description="Insufficient data to analyze market structure. "
                           "Wait for more price action to develop clear swing points.",
                category=NarrationCategory.OVERVIEW.value,
                importance="low"
            )
        
        # Analyze recent swings to determine trend
        recent_swings = macro_swings[-6:] if len(macro_swings) >= 6 else macro_swings
        
        highs = [s for s in recent_swings if s.get("type") == "high"]
        lows = [s for s in recent_swings if s.get("type") == "low"]
        
        # Count structure patterns
        hh_count = sum(1 for h in highs if h.get("structure") == "HH")
        lh_count = sum(1 for h in highs if h.get("structure") == "LH")
        hl_count = sum(1 for l in lows if l.get("structure") == "HL")
        ll_count = sum(1 for l in lows if l.get("structure") == "LL")
        
        # Determine overall trend
        if hh_count > lh_count and hl_count > ll_count:
            trend = "bullish"
            trend_desc = "making Higher Highs and Higher Lows"
            color = "#00C853"
        elif ll_count > hl_count and lh_count > hh_count:
            trend = "bearish"
            trend_desc = "making Lower Lows and Lower Highs"
            color = "#FF5252"
        else:
            trend = "ranging"
            trend_desc = "moving sideways without clear direction"
            color = "#FFD700"
        
        # Get price range
        first_idx = macro_swings[0].get("index", 0)
        last_idx = macro_swings[-1].get("index", len(self.chart_data.get("x", [])) - 1)
        
        description = (
            f"The market is currently in a **{trend.upper()}** structure, "
            f"{trend_desc}. "
            f"Over the visible range, we see {len(highs)} swing highs and {len(lows)} swing lows. "
        )
        
        if trend == "bullish":
            description += "This indicates sustained buying pressure with demand outpacing supply."
        elif trend == "bearish":
            description += "This indicates sustained selling pressure with supply outpacing demand."
        else:
            description += "This suggests a balance between buyers and sellers, often preceding a significant move."
        
        # Add highlights for all swing points
        highlights = []
        for swing in recent_swings:
            hl_type = HighlightType.SWING_HIGH.value if swing.get("type") == "high" else HighlightType.SWING_LOW.value
            highlights.append(ChartHighlight(
                type=hl_type,
                indices=[swing.get("index", 0)],
                price_levels=[swing.get("price", 0)],
                color=color,
                duration_ms=1500,
                pulse=True
            ))
        
        return NarrationStep(
            id=self._next_step_id(),
            title="Market Overview",
            description=description,
            category=NarrationCategory.OVERVIEW.value,
            highlights=highlights,
            index_start=first_idx,
            index_end=last_idx,
            timestamp_start=self._get_timestamp(first_idx),
            timestamp_end=self._get_timestamp(last_idx),
            importance="high"
        )
    
    def generate_bos_narrations(self, swings: List[Dict[str, Any]]) -> List[NarrationStep]:
        """
        Generate narration steps for BOS (Break of Structure) events
        
        Args:
            swings: List of swings with bos flags
            
        Returns:
            List of NarrationSteps for each BOS event
        """
        steps = []
        bos_swings = [s for s in swings if s.get("bos") is True]
        
        for swing in bos_swings:
            swing_type = swing.get("type", "")
            structure = swing.get("structure", "")
            index = swing.get("index", 0)
            price = swing.get("price", 0)
            broken_idx = swing.get("brokenSwingIndex")
            break_level = swing.get("breakLevel", 0)
            
            if swing_type == "high" and structure == "HH":
                # Bullish BOS
                title = "Bullish Break of Structure (BOS)"
                description = (
                    f"**Continuation Signal**: Price broke above the previous swing high at "
                    f"**{break_level:.2f}**, creating a new Higher High at **{price:.2f}**. "
                    f"This confirms the uptrend is intact as buyers pushed price to new highs. "
                    f"The broken level now acts as support."
                )
                color = "#00C853"
                importance = "high"
            elif swing_type == "low" and structure == "LL":
                # Bearish BOS
                title = "Bearish Break of Structure (BOS)"
                description = (
                    f"**Continuation Signal**: Price broke below the previous swing low at "
                    f"**{break_level:.2f}**, creating a new Lower Low at **{price:.2f}**. "
                    f"This confirms the downtrend is intact as sellers pushed price to new lows. "
                    f"The broken level now acts as resistance."
                )
                color = "#FF5252"
                importance = "high"
            else:
                continue
            
            # Highlight both the broken swing and the new swing
            highlights = [
                ChartHighlight(
                    type=HighlightType.BOS_LINE.value,
                    indices=[broken_idx, index] if broken_idx is not None else [index],
                    price_levels=[break_level, price],
                    color=color,
                    duration_ms=2500,
                    pulse=True
                ),
                ChartHighlight(
                    type=HighlightType.SWING_HIGH.value if swing_type == "high" else HighlightType.SWING_LOW.value,
                    indices=[index],
                    price_levels=[price],
                    color=color,
                    duration_ms=2000,
                    pulse=True
                )
            ]
            
            step = NarrationStep(
                id=self._next_step_id(),
                title=title,
                description=description,
                category=NarrationCategory.STRUCTURE.value,
                highlights=highlights,
                index_start=broken_idx or index,
                index_end=index,
                timestamp_start=self._get_timestamp(broken_idx or index),
                timestamp_end=self._get_timestamp(index),
                importance=importance
            )
            steps.append(step)
        
        return steps
    
    def generate_choch_narrations(self, swings: List[Dict[str, Any]]) -> List[NarrationStep]:
        """
        Generate narration steps for CHoCH (Change of Character) events
        
        Args:
            swings: List of swings with choch flags
            
        Returns:
            List of NarrationSteps for each CHoCH event
        """
        steps = []
        choch_swings = [s for s in swings if s.get("choch") is True]
        
        for swing in choch_swings:
            swing_type = swing.get("type", "")
            structure = swing.get("structure", "")
            index = swing.get("index", 0)
            price = swing.get("price", 0)
            broken_idx = swing.get("chochBrokenSwingIndex")
            break_level = swing.get("chochBreakLevel", 0)
            
            if swing_type == "high" and structure == "HH":
                # Bullish CHoCH (reversing from downtrend)
                title = "🔄 Bullish Change of Character (CHoCH)"
                description = (
                    f"**Potential Trend Reversal**: After a series of Lower Highs and Lower Lows, "
                    f"price has now broken above the previous Lower High at **{break_level:.2f}**, "
                    f"creating a Higher High at **{price:.2f}**. "
                    f"This is a significant shift indicating the downtrend may be ending. "
                    f"Watch for follow-through with a Higher Low to confirm the new uptrend."
                )
                color = "#00E676"
                importance = "critical"
            elif swing_type == "low" and structure == "LL":
                # Bearish CHoCH (reversing from uptrend)
                title = "🔄 Bearish Change of Character (CHoCH)"
                description = (
                    f"**Potential Trend Reversal**: After a series of Higher Highs and Higher Lows, "
                    f"price has now broken below the previous Higher Low at **{break_level:.2f}**, "
                    f"creating a Lower Low at **{price:.2f}**. "
                    f"This is a significant shift indicating the uptrend may be ending. "
                    f"Watch for follow-through with a Lower High to confirm the new downtrend."
                )
                color = "#FF1744"
                importance = "critical"
            else:
                continue
            
            # Highlight the CHoCH event
            highlights = [
                ChartHighlight(
                    type=HighlightType.CHOCH_LINE.value,
                    indices=[broken_idx, index] if broken_idx is not None else [index],
                    price_levels=[break_level, price],
                    color=color,
                    duration_ms=3000,
                    pulse=True
                ),
                ChartHighlight(
                    type=HighlightType.SWING_HIGH.value if swing_type == "high" else HighlightType.SWING_LOW.value,
                    indices=[index],
                    price_levels=[price],
                    color=color,
                    duration_ms=2500,
                    pulse=True
                )
            ]
            
            step = NarrationStep(
                id=self._next_step_id(),
                title=title,
                description=description,
                category=NarrationCategory.STRUCTURE.value,
                highlights=highlights,
                index_start=broken_idx or index,
                index_end=index,
                timestamp_start=self._get_timestamp(broken_idx or index),
                timestamp_end=self._get_timestamp(index),
                importance=importance
            )
            steps.append(step)
        
        return steps
    
    def generate_momentum_narrations(self, 
                                      momentum_data: List[Dict[str, Any]],
                                      swings: Optional[List[Dict[str, Any]]] = None) -> List[NarrationStep]:
        """
        Generate narration steps for momentum patterns
        
        Args:
            momentum_data: Momentum analysis results
            swings: Optional swings for correlation
            
        Returns:
            List of NarrationSteps for momentum insights
        """
        steps = []
        
        if not momentum_data:
            return steps
        
        # Look for significant momentum shifts
        prev_direction = None
        shift_points = []
        
        for i, m in enumerate(momentum_data):
            direction = m.get("direction", "neutral")
            strength = m.get("strength", 0)
            
            # Detect direction changes with strength
            if prev_direction and direction != prev_direction and strength > 0.5:
                shift_points.append({
                    "index": m.get("index", i),
                    "from_direction": prev_direction,
                    "to_direction": direction,
                    "strength": strength
                })
            prev_direction = direction
        
        # Generate steps for significant shifts
        for shift in shift_points[-3:]:  # Last 3 shifts
            idx = shift["index"]
            from_dir = shift["from_direction"]
            to_dir = shift["to_direction"]
            strength = shift["strength"]
            
            if to_dir == "bullish":
                title = "📈 Bullish Momentum Shift"
                description = (
                    f"Momentum has shifted from **{from_dir}** to **bullish** "
                    f"with strength at **{strength*100:.0f}%**. "
                    f"This suggests increasing buying pressure. "
                    f"When momentum aligns with structure (Higher Highs/Higher Lows), "
                    f"it provides stronger confirmation of the move."
                )
                color = "#00C853"
            elif to_dir == "bearish":
                title = "📉 Bearish Momentum Shift"
                description = (
                    f"Momentum has shifted from **{from_dir}** to **bearish** "
                    f"with strength at **{strength*100:.0f}%**. "
                    f"This suggests increasing selling pressure. "
                    f"When momentum aligns with structure (Lower Lows/Lower Highs), "
                    f"it provides stronger confirmation of the move."
                )
                color = "#FF5252"
            else:
                continue
            
            highlights = [
                ChartHighlight(
                    type=HighlightType.MOMENTUM_ZONE.value,
                    indices=[idx],
                    price_levels=[],
                    color=color,
                    duration_ms=2000,
                    pulse=True
                )
            ]
            
            step = NarrationStep(
                id=self._next_step_id(),
                title=title,
                description=description,
                category=NarrationCategory.MOMENTUM.value,
                highlights=highlights,
                index_start=idx,
                index_end=idx,
                timestamp_start=self._get_timestamp(idx),
                timestamp_end=self._get_timestamp(idx),
                importance="normal"
            )
            steps.append(step)
        
        return steps
    
    def generate_volume_narrations(self, volume_data: List[Dict[str, Any]]) -> List[NarrationStep]:
        """
        Generate narration steps for volume patterns
        
        Args:
            volume_data: Volume analysis results
            
        Returns:
            List of NarrationSteps for volume insights
        """
        steps = []
        
        if not volume_data:
            return steps
        
        # Find significant volume spikes
        spikes = [v for v in volume_data if v.get("score", 0) > 0.7]
        
        for spike in spikes[-3:]:  # Last 3 significant spikes
            idx = spike.get("index", 0)
            direction = spike.get("direction", "neutral")
            score = spike.get("score", 0)
            volume = spike.get("volume", 0)
            avg_volume = spike.get("averageVolume", volume)
            
            ratio = volume / avg_volume if avg_volume > 0 else 1
            
            if direction == "increasing":
                title = "📊 High Volume Spike"
                description = (
                    f"Volume spiked to **{ratio:.1f}x** the average with a strength score of "
                    f"**{score*100:.0f}%**. High volume often signals institutional interest. "
                    f"If this occurs at a key level (support/resistance), it may indicate "
                    f"accumulation or distribution happening at this price."
                )
                color = "#2196F3"
                importance = "high" if score > 0.85 else "normal"
            else:
                continue
            
            highlights = [
                ChartHighlight(
                    type=HighlightType.VOLUME_BAR.value,
                    indices=[idx],
                    price_levels=[],
                    color=color,
                    duration_ms=2000,
                    pulse=True
                )
            ]
            
            step = NarrationStep(
                id=self._next_step_id(),
                title=title,
                description=description,
                category=NarrationCategory.VOLUME.value,
                highlights=highlights,
                index_start=idx,
                index_end=idx,
                timestamp_start=self._get_timestamp(idx),
                timestamp_end=self._get_timestamp(idx),
                importance=importance
            )
            steps.append(step)
        
        return steps
    
    def generate_range_narrations(self, 
                                   range_zones: List[Dict[str, Any]],
                                   current_index: int) -> List[NarrationStep]:
        """
        Generate narration steps for consolidation/range patterns
        
        Args:
            range_zones: Consolidation zone data
            current_index: Current bar index
            
        Returns:
            List of NarrationSteps for range insights
        """
        steps = []
        
        if not range_zones:
            return steps
        
        for zone in range_zones[-2:]:  # Last 2 zones
            start_idx = zone.get("startIndex", 0)
            end_idx = zone.get("endIndex", start_idx)
            high = zone.get("high", 0)
            low = zone.get("low", 0)
            breakout_up = zone.get("breakoutUp", False)
            breakout_down = zone.get("breakoutDown", False)
            
            range_size = high - low
            range_bars = end_idx - start_idx
            
            if breakout_up:
                title = "🚀 Range Breakout (Bullish)"
                description = (
                    f"Price consolidated between **{low:.2f}** and **{high:.2f}** "
                    f"for **{range_bars}** bars before breaking out to the upside. "
                    f"The range size was **{range_size:.2f}**. "
                    f"A measured move target would be around **{high + range_size:.2f}**. "
                    f"Watch for retests of the broken range high as new support."
                )
                color = "#00C853"
                importance = "high"
            elif breakout_down:
                title = "📉 Range Breakdown (Bearish)"
                description = (
                    f"Price consolidated between **{low:.2f}** and **{high:.2f}** "
                    f"for **{range_bars}** bars before breaking down. "
                    f"The range size was **{range_size:.2f}**. "
                    f"A measured move target would be around **{low - range_size:.2f}**. "
                    f"Watch for retests of the broken range low as new resistance."
                )
                color = "#FF5252"
                importance = "high"
            elif end_idx >= current_index - 5:
                # Currently in range
                title = "📦 Consolidation Zone (Active)"
                description = (
                    f"Price is currently consolidating between **{low:.2f}** and **{high:.2f}**, "
                    f"spanning **{range_bars}** bars so far. "
                    f"Consolidation often precedes significant moves. "
                    f"A break above **{high:.2f}** suggests bullish continuation, "
                    f"while a break below **{low:.2f}** suggests bearish continuation."
                )
                color = "#FFD700"
                importance = "normal"
            else:
                continue
            
            highlights = [
                ChartHighlight(
                    type=HighlightType.RANGE_ZONE.value,
                    indices=[start_idx, end_idx],
                    price_levels=[high, low],
                    color=color,
                    duration_ms=2500,
                    pulse=True
                )
            ]
            
            step = NarrationStep(
                id=self._next_step_id(),
                title=title,
                description=description,
                category=NarrationCategory.RANGE.value,
                highlights=highlights,
                index_start=start_idx,
                index_end=end_idx,
                timestamp_start=self._get_timestamp(start_idx),
                timestamp_end=self._get_timestamp(end_idx),
                importance=importance
            )
            steps.append(step)
        
        return steps
    
    def generate_phase_narrations(self, phases: List[Dict[str, Any]]) -> List[NarrationStep]:
        """
        Generate narration steps for market phase transitions
        
        Args:
            phases: Market phase data
            
        Returns:
            List of NarrationSteps for phase insights
        """
        steps = []
        
        if not phases:
            return steps
        
        # Find recent phase transitions
        prev_phase = None
        for phase in phases[-5:]:  # Last 5 phases
            phase_type = phase.get("type", "Indecision")
            start_idx = phase.get("startIndex", 0)
            end_idx = phase.get("endIndex", start_idx)
            confidence = phase.get("confidence", 0)
            
            if prev_phase and prev_phase.get("type") != phase_type:
                from_phase = prev_phase.get("type", "Unknown")
                
                # Describe the transition
                if phase_type == "Uptrend":
                    title = "↗️ Entering Uptrend Phase"
                    description = (
                        f"Market has transitioned from **{from_phase}** to **Uptrend** "
                        f"with **{confidence*100:.0f}%** confidence. "
                        f"Price is now trading above key EMAs, suggesting bullish momentum. "
                        f"Look for pullbacks to EMA support for potential long entries."
                    )
                    color = "#00C853"
                elif phase_type == "Downtrend":
                    title = "↘️ Entering Downtrend Phase"
                    description = (
                        f"Market has transitioned from **{from_phase}** to **Downtrend** "
                        f"with **{confidence*100:.0f}%** confidence. "
                        f"Price is now trading below key EMAs, suggesting bearish momentum. "
                        f"Look for rallies to EMA resistance for potential short entries."
                    )
                    color = "#FF5252"
                elif phase_type == "Range":
                    title = "↔️ Entering Range Phase"
                    description = (
                        f"Market has transitioned from **{from_phase}** to **Range** "
                        f"with **{confidence*100:.0f}%** confidence. "
                        f"Price is consolidating without clear direction. "
                        f"Consider range-bound strategies or wait for a breakout."
                    )
                    color = "#FFD700"
                else:
                    prev_phase = phase
                    continue
                
                highlights = [
                    ChartHighlight(
                        type=HighlightType.PRICE_RANGE.value,
                        indices=[start_idx, end_idx],
                        price_levels=[],
                        color=color,
                        duration_ms=2000,
                        pulse=True
                    )
                ]
                
                step = NarrationStep(
                    id=self._next_step_id(),
                    title=title,
                    description=description,
                    category=NarrationCategory.PHASE.value,
                    highlights=highlights,
                    index_start=start_idx,
                    index_end=end_idx,
                    timestamp_start=self._get_timestamp(start_idx),
                    timestamp_end=self._get_timestamp(end_idx),
                    importance="normal"
                )
                steps.append(step)
            
            prev_phase = phase
        
        return steps
    
    def generate_swing_narration(self,
                                  macro_swings: List[Dict[str, Any]],
                                  visible_start_ts: Optional[int] = None,
                                  visible_end_ts: Optional[int] = None,
                                  max_steps: int = 10) -> List[Dict[str, Any]]:
        """
        Generate narration ONLY for swing structure (BOS/CHoCH)
        Optionally filtered to visible viewport range by timestamp
        
        Args:
            macro_swings: Macro swing data with BOS/CHoCH
            visible_start_ts: Start of visible range (Unix timestamp in seconds)
            visible_end_ts: End of visible range (Unix timestamp in seconds)
            max_steps: Maximum number of steps
            
        Returns:
            List of narration steps as dictionaries
        """
        logger.info(f"🎬 generate_swing_narration called with {len(macro_swings)} swings")
        logger.info(f"   Visible timestamp range: {visible_start_ts} to {visible_end_ts}")
        
        self.steps = []
        self.step_counter = 0
        
        # Filter swings to visible range by timestamp if specified
        if (visible_start_ts is not None and visible_start_ts > 0 and 
            visible_end_ts is not None and visible_end_ts > 0 and
            visible_end_ts >= visible_start_ts):
            logger.info(f"   Filtering swings by timestamp range...")
            visible_swings = [
                s for s in macro_swings
                if visible_start_ts <= s.get("timestamp", 0) <= visible_end_ts
            ]
            logger.info(f"   Found {len(visible_swings)} visible swings")
        else:
            logger.info(f"   Using all {len(macro_swings)} swings (no valid visible range)")
            visible_swings = macro_swings
        
        if not visible_swings:
            logger.warning("⚠️ No visible swings to narrate!")
            return []
        
        # Log some swing data
        logger.info(f"   First swing: {visible_swings[0] if visible_swings else 'none'}")
        logger.info(f"   Total visible swings to analyze: {len(visible_swings)}")
        
        # PHASE 1: Only generate BOS and CHoCH narrations (structure breaks)
        # No overview, no other analysis - just the important structure breaks
        
        # Generate CHoCH narrations (reversals - most important)
        logger.info("   🔄 Generating CHoCH (Change of Character) narrations...")
        choch_steps = self.generate_choch_narrations(visible_swings)
        self.steps.extend(choch_steps)
        logger.info(f"   ✅ Created {len(choch_steps)} CHoCH steps")
        
        # Generate BOS narrations (continuations)
        logger.info("   📈 Generating BOS (Break of Structure) narrations...")
        bos_steps = self.generate_bos_narrations(visible_swings)
        self.steps.extend(bos_steps)
        logger.info(f"   ✅ Created {len(bos_steps)} BOS steps")
        
        # Sort chronologically by index_start
        self.steps.sort(key=lambda s: (s.index_start, s.id))
        
        # Limit steps
        limited_steps = self.steps[:max_steps]
        
        # Renumber steps
        for i, step in enumerate(limited_steps):
            step.id = i + 1
        
        logger.info(f"🎉 Generated {len(limited_steps)} structure break narrations (BOS/CHoCH only)")
        
        return [step.to_dict() for step in limited_steps]
    
    def generate_full_narration(self,
                                 macro_swings: List[Dict[str, Any]],
                                 momentum_data: Optional[List[Dict[str, Any]]] = None,
                                 volume_data: Optional[List[Dict[str, Any]]] = None,
                                 range_zones: Optional[List[Dict[str, Any]]] = None,
                                 phases: Optional[List[Dict[str, Any]]] = None,
                                 sort_by_importance: bool = False,
                                 max_steps: int = 15,
                                 visible_start_index: Optional[int] = None,
                                 visible_end_index: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Generate a complete step-by-step narration of the chart
        
        Args:
            macro_swings: Macro swing data with BOS/CHoCH
            momentum_data: Momentum analysis
            volume_data: Volume analysis
            range_zones: Consolidation zones
            phases: Market phases
            sort_by_importance: If True, sort by importance instead of chronology
            max_steps: Maximum number of steps to return
            
        Returns:
            List of narration steps as dictionaries
        
        Args:
            macro_swings: Macro swing data with BOS/CHoCH
            momentum_data: Momentum analysis
            volume_data: Volume analysis
            range_zones: Consolidation zones
            phases: Market phases
            sort_by_importance: If True, sort by importance instead of chronology
            max_steps: Maximum number of steps to return
            visible_start_index: Filter to visible range start
            visible_end_index: Filter to visible range end
            
        Returns:
            List of narration steps as dictionaries
        """
        self.steps = []
        self.step_counter = 0
        
        # Filter to visible range if specified
        if visible_start_index is not None and visible_end_index is not None:
            macro_swings = [
                s for s in macro_swings
                if visible_start_index <= s.get("index", 0) <= visible_end_index
            ]
        
        # 1. Generate overview first
        overview = self.generate_overview(macro_swings, phases)
        self.steps.append(overview)
        
        # 2. Generate CHoCH narrations (most important - reversals)
        choch_steps = self.generate_choch_narrations(macro_swings)
        self.steps.extend(choch_steps)
        
        # 3. Generate BOS narrations
        bos_steps = self.generate_bos_narrations(macro_swings)
        self.steps.extend(bos_steps)
        
        # 4. Generate range narrations
        if range_zones:
            current_idx = len(self.chart_data.get("x", [])) - 1
            range_steps = self.generate_range_narrations(range_zones, current_idx)
            self.steps.extend(range_steps)
        
        # 5. Generate momentum narrations
        if momentum_data:
            momentum_steps = self.generate_momentum_narrations(momentum_data, macro_swings)
            self.steps.extend(momentum_steps)
        
        # 6. Generate volume narrations
        if volume_data:
            volume_steps = self.generate_volume_narrations(volume_data)
            self.steps.extend(volume_steps)
        
        # 7. Generate phase narrations
        if phases:
            phase_steps = self.generate_phase_narrations(phases)
            self.steps.extend(phase_steps)
        
        # Sort steps
        if sort_by_importance:
            importance_order = {"critical": 0, "high": 1, "normal": 2, "low": 3}
            self.steps.sort(key=lambda s: importance_order.get(s.importance, 3))
        else:
            # Sort chronologically by index_start
            self.steps.sort(key=lambda s: (s.index_start, s.id))
        
        # Limit steps
        limited_steps = self.steps[:max_steps]
        
        # Renumber steps
        for i, step in enumerate(limited_steps):
            step.id = i + 1
        
        logger.info(f"Generated {len(limited_steps)} narration steps")
        
        return [step.to_dict() for step in limited_steps]


def generate_chart_narration(
    chart_data: Dict[str, Any],
    macro_swings: List[Dict[str, Any]],
    timeframe: str = "1h",
    momentum_data: Optional[List[Dict[str, Any]]] = None,
    volume_data: Optional[List[Dict[str, Any]]] = None,
    range_zones: Optional[List[Dict[str, Any]]] = None,
    phases: Optional[List[Dict[str, Any]]] = None,
    max_steps: int = 15,
    swing_only: bool = False,
    visible_start_ts: Optional[int] = None,
    visible_end_ts: Optional[int] = None
) -> Dict[str, Any]:
    """
    Convenience function to generate chart narration
    
    Args:
        chart_data: OHLCV chart data
        macro_swings: Detected macro swings
        timeframe: Chart timeframe
        momentum_data: Optional momentum data
        volume_data: Optional volume data
        range_zones: Optional range/consolidation zones
        phases: Optional market phases
        max_steps: Maximum narration steps
        swing_only: If True, only narrate swings (BOS/CHoCH)
        visible_start_ts: Filter to visible range start (Unix timestamp seconds)
        visible_end_ts: Filter to visible range end (Unix timestamp seconds)
        
    Returns:
        Dictionary with 'steps' array and metadata
    """
    narrator = ChartNarrator(chart_data, timeframe)
    
    if swing_only:
        steps = narrator.generate_swing_narration(
            macro_swings=macro_swings,
            visible_start_ts=visible_start_ts,
            visible_end_ts=visible_end_ts,
            max_steps=max_steps
        )
    else:
        steps = narrator.generate_full_narration(
            macro_swings=macro_swings,
            momentum_data=momentum_data,
            volume_data=volume_data,
            range_zones=range_zones,
            phases=phases,
            max_steps=max_steps,
            visible_start_index=visible_start_index,
            visible_end_index=visible_end_index
        )
    
    return {
        "timeframe": timeframe,
        "total_steps": len(steps),
        "steps": steps,
        "categories": list(set(s.get("category", "") for s in steps)),
        "swing_only": swing_only,
        "visible_range": {
            "start_ts": visible_start_ts,
            "end_ts": visible_end_ts
        } if visible_start_ts is not None else None
    }
