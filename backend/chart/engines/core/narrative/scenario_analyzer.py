"""Scenario Analyzer - Classifies market state into actionable scenarios.

Takes a MarketSnapshot and determines the market scenario:
- TRENDING_UP / TRENDING_DOWN
- RANGING
- REVERSAL_UP / REVERSAL_DOWN
- BREAKOUT_UP / BREAKOUT_DOWN
- ACCUMULATION / DISTRIBUTION
"""
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional, Dict, Any

from backend.chart.engines.core.schemas import MarketSnapshot


class MarketScenario(Enum):
    """Possible market scenarios."""
    TRENDING_UP = "trending_up"
    TRENDING_DOWN = "trending_down"
    RANGING = "ranging"
    REVERSAL_UP = "reversal_up"          # Bearish to bullish
    REVERSAL_DOWN = "reversal_down"      # Bullish to bearish
    BREAKOUT_UP = "breakout_up"
    BREAKOUT_DOWN = "breakout_down"
    ACCUMULATION = "accumulation"        # Range before up move
    DISTRIBUTION = "distribution"        # Range before down move
    UNKNOWN = "unknown"


@dataclass
class ScenarioFactor:
    """A factor contributing to scenario classification."""
    name: str
    weight: float
    bullish: bool
    description: str


@dataclass
class ScenarioResult:
    """Result of scenario analysis."""
    scenario: MarketScenario
    confidence: float  # 0-100
    bias: str  # bullish, bearish, neutral
    factors: List[ScenarioFactor] = field(default_factory=list)
    key_levels: Dict[str, float] = field(default_factory=dict)
    summary: str = ""
    
    @property
    def is_bullish(self) -> bool:
        return self.bias == "bullish"
    
    @property
    def is_bearish(self) -> bool:
        return self.bias == "bearish"


class ScenarioAnalyzer:
    """Analyzes market snapshot to classify scenario."""
    
    def __init__(self):
        self.weights = {
            "structure_break": 25,
            "character_change": 30,
            "swing_pattern": 15,
            "fvg_presence": 10,
            "protected_levels": 10,
            "bias": 10,
        }
    
    def analyze(self, snapshot: MarketSnapshot) -> ScenarioResult:
        """Analyze snapshot and return classified scenario."""
        factors = []
        bullish_score = 0
        bearish_score = 0
        
        # Factor 1: Structure Breaks
        sb_factor = self._analyze_structure_breaks(snapshot)
        if sb_factor:
            factors.append(sb_factor)
            if sb_factor.bullish:
                bullish_score += sb_factor.weight
            else:
                bearish_score += sb_factor.weight
        
        # Factor 2: Character Changes
        cc_factor = self._analyze_character_changes(snapshot)
        if cc_factor:
            factors.append(cc_factor)
            if cc_factor.bullish:
                bullish_score += cc_factor.weight
            else:
                bearish_score += cc_factor.weight
        
        # Factor 3: Swing Pattern
        swing_factor = self._analyze_swings(snapshot)
        if swing_factor:
            factors.append(swing_factor)
            if swing_factor.bullish:
                bullish_score += swing_factor.weight
            else:
                bearish_score += swing_factor.weight
        
        # Factor 4: FVG Presence
        fvg_factor = self._analyze_fvgs(snapshot)
        if fvg_factor:
            factors.append(fvg_factor)
            if fvg_factor.bullish:
                bullish_score += fvg_factor.weight
            else:
                bearish_score += fvg_factor.weight
        
        # Factor 5: Protected Levels
        level_factor = self._analyze_protected_levels(snapshot)
        if level_factor:
            factors.append(level_factor)
            if level_factor.bullish:
                bullish_score += level_factor.weight
            else:
                bearish_score += level_factor.weight
        
        # Determine bias
        total_score = bullish_score + bearish_score
        if total_score > 0:
            if bullish_score > bearish_score * 1.3:
                bias = "bullish"
            elif bearish_score > bullish_score * 1.3:
                bias = "bearish"
            else:
                bias = "neutral"
        else:
            bias = "neutral"
        
        # Classify scenario
        scenario = self._classify_scenario(snapshot, factors, bias)
        
        # Calculate confidence
        confidence = self._calculate_confidence(factors, bullish_score, bearish_score)
        
        # Extract key levels
        key_levels = self._extract_key_levels(snapshot)
        
        # Generate summary
        summary = self._generate_summary(scenario, bias, factors)
        
        return ScenarioResult(
            scenario=scenario,
            confidence=confidence,
            bias=bias,
            factors=factors,
            key_levels=key_levels,
            summary=summary,
        )
    
    def _analyze_structure_breaks(self, snapshot: MarketSnapshot) -> Optional[ScenarioFactor]:
        """Analyze structure breaks for direction."""
        if not snapshot.structure_breaks:
            return None
        
        bullish = sum(1 for sb in snapshot.structure_breaks if sb.direction == "up")
        bearish = sum(1 for sb in snapshot.structure_breaks if sb.direction == "down")
        
        if bullish > bearish:
            return ScenarioFactor(
                name="Structure Breaks",
                weight=self.weights["structure_break"] * (bullish / (bullish + bearish)),
                bullish=True,
                description=f"{bullish} bullish BOS vs {bearish} bearish"
            )
        elif bearish > bullish:
            return ScenarioFactor(
                name="Structure Breaks",
                weight=self.weights["structure_break"] * (bearish / (bullish + bearish)),
                bullish=False,
                description=f"{bearish} bearish BOS vs {bullish} bullish"
            )
        return None
    
    def _analyze_character_changes(self, snapshot: MarketSnapshot) -> Optional[ScenarioFactor]:
        """Analyze character changes for reversal signals."""
        if not snapshot.character_changes:
            return None
        
        # Recent CHoCH is more significant
        recent = snapshot.character_changes[-1] if snapshot.character_changes else None
        if recent:
            is_bullish = recent.direction == "up"
            return ScenarioFactor(
                name="Character Change",
                weight=self.weights["character_change"],
                bullish=is_bullish,
                description=f"Recent CHoCH {'bullish' if is_bullish else 'bearish'}"
            )
        return None
    
    def _analyze_swings(self, snapshot: MarketSnapshot) -> Optional[ScenarioFactor]:
        """Analyze swing pattern for trend direction."""
        ext_swings = [s for s in snapshot.swings if s.degree == "external"]
        if len(ext_swings) < 2:
            return None
        
        # Check for HH/HL pattern (bullish) or LH/LL pattern (bearish)
        highs = [s for s in ext_swings if s.kind == "high"]
        lows = [s for s in ext_swings if s.kind == "low"]
        
        hh_count = 0
        ll_count = 0
        
        for i in range(1, len(highs)):
            if highs[i].price > highs[i-1].price:
                hh_count += 1
        
        for i in range(1, len(lows)):
            if lows[i].price < lows[i-1].price:
                ll_count += 1
        
        if hh_count > ll_count:
            return ScenarioFactor(
                name="Swing Pattern",
                weight=self.weights["swing_pattern"],
                bullish=True,
                description=f"Higher highs pattern ({hh_count} HH)"
            )
        elif ll_count > hh_count:
            return ScenarioFactor(
                name="Swing Pattern",
                weight=self.weights["swing_pattern"],
                bullish=False,
                description=f"Lower lows pattern ({ll_count} LL)"
            )
        return None
    
    def _analyze_fvgs(self, snapshot: MarketSnapshot) -> Optional[ScenarioFactor]:
        """Analyze FVGs for imbalance direction."""
        unfilled = [f for f in snapshot.fair_value_gaps if not f.filled]
        if not unfilled:
            return None
        
        bullish = sum(1 for f in unfilled if f.direction == "bullish")
        bearish = sum(1 for f in unfilled if f.direction == "bearish")
        
        if bullish > bearish:
            return ScenarioFactor(
                name="Fair Value Gaps",
                weight=self.weights["fvg_presence"],
                bullish=True,
                description=f"{bullish} unfilled bullish FVGs"
            )
        elif bearish > bullish:
            return ScenarioFactor(
                name="Fair Value Gaps",
                weight=self.weights["fvg_presence"],
                bullish=False,
                description=f"{bearish} unfilled bearish FVGs"
            )
        return None
    
    def _analyze_protected_levels(self, snapshot: MarketSnapshot) -> Optional[ScenarioFactor]:
        """Analyze protected levels relative to current price."""
        active = [l for l in snapshot.protected_levels if not l.broken]
        if not active or not snapshot.current_price:
            return None
        
        above = sum(1 for l in active if l.price > snapshot.current_price)
        below = sum(1 for l in active if l.price < snapshot.current_price)
        
        # More levels below = bullish support, more above = bearish resistance
        if below > above:
            return ScenarioFactor(
                name="Protected Levels",
                weight=self.weights["protected_levels"],
                bullish=True,
                description=f"{below} support levels below price"
            )
        elif above > below:
            return ScenarioFactor(
                name="Protected Levels",
                weight=self.weights["protected_levels"],
                bullish=False,
                description=f"{above} resistance levels above price"
            )
        return None
    
    def _classify_scenario(
        self, 
        snapshot: MarketSnapshot, 
        factors: List[ScenarioFactor],
        bias: str
    ) -> MarketScenario:
        """Classify the overall market scenario."""
        
        # Check for reversal (CHoCH present)
        has_choch = any(f.name == "Character Change" for f in factors)
        
        if has_choch:
            if bias == "bullish":
                return MarketScenario.REVERSAL_UP
            elif bias == "bearish":
                return MarketScenario.REVERSAL_DOWN
        
        # Check for trending
        if bias == "bullish":
            return MarketScenario.TRENDING_UP
        elif bias == "bearish":
            return MarketScenario.TRENDING_DOWN
        
        # Check for ranging (no clear direction)
        if len(factors) < 2 or bias == "neutral":
            return MarketScenario.RANGING
        
        return MarketScenario.UNKNOWN
    
    def _calculate_confidence(
        self, 
        factors: List[ScenarioFactor],
        bullish_score: float,
        bearish_score: float
    ) -> float:
        """Calculate confidence score 0-100."""
        if not factors:
            return 0.0
        
        total_weight = sum(f.weight for f in factors)
        max_possible = sum(self.weights.values())
        
        # Base confidence on factor alignment
        alignment = abs(bullish_score - bearish_score) / max(bullish_score + bearish_score, 1)
        
        confidence = (total_weight / max_possible) * 100 * (0.5 + alignment * 0.5)
        return min(100.0, max(0.0, confidence))
    
    def _extract_key_levels(self, snapshot: MarketSnapshot) -> Dict[str, float]:
        """Extract key price levels."""
        levels = {}
        
        if snapshot.external_high:
            levels["resistance"] = snapshot.external_high.price
        if snapshot.external_low:
            levels["support"] = snapshot.external_low.price
        
        # Nearest unfilled FVG
        unfilled = [f for f in snapshot.fair_value_gaps if not f.filled]
        if unfilled:
            # Closest to current price
            if snapshot.current_price:
                closest = min(unfilled, key=lambda f: abs(f.low - snapshot.current_price))
                levels["fvg_entry"] = closest.low
                levels["fvg_target"] = closest.high
        
        # Protected levels
        active = [l for l in snapshot.protected_levels if not l.broken]
        highs = [l for l in active if l.kind == "high"]
        lows = [l for l in active if l.kind == "low"]
        
        if highs:
            levels["protected_high"] = max(h.price for h in highs)
        if lows:
            levels["protected_low"] = min(l.price for l in lows)
        
        return levels
    
    def _generate_summary(
        self, 
        scenario: MarketScenario,
        bias: str,
        factors: List[ScenarioFactor]
    ) -> str:
        """Generate a brief summary."""
        scenario_names = {
            MarketScenario.TRENDING_UP: "bullish trending",
            MarketScenario.TRENDING_DOWN: "bearish trending",
            MarketScenario.RANGING: "ranging/consolidating",
            MarketScenario.REVERSAL_UP: "reversing to bullish",
            MarketScenario.REVERSAL_DOWN: "reversing to bearish",
            MarketScenario.BREAKOUT_UP: "breaking out bullish",
            MarketScenario.BREAKOUT_DOWN: "breaking down bearish",
            MarketScenario.ACCUMULATION: "in accumulation phase",
            MarketScenario.DISTRIBUTION: "in distribution phase",
            MarketScenario.UNKNOWN: "unclear",
        }
        
        factor_reasons = [f.description for f in factors[:3]]
        reasons = ". ".join(factor_reasons) if factor_reasons else "No strong signals"
        
        return f"Market is {scenario_names.get(scenario, 'unknown')}. {reasons}."
