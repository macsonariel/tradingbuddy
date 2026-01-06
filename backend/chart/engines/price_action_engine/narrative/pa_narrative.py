"""Price Action Narrative - Human-friendly PA analysis.

Uses neutral technical analysis terminology:
- Higher Highs / Lower Lows
- Structure Breaks / BOS
- Protected Levels
- Fair Value Gaps
- Liquidity
"""
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Optional, Any


class PAScenario(Enum):
    """Price Action scenarios."""
    UPTREND = "uptrend"
    DOWNTREND = "downtrend"
    RANGING = "ranging"
    BULLISH_REVERSAL = "bullish_reversal"
    BEARISH_REVERSAL = "bearish_reversal"
    BREAKOUT_UP = "breakout_up"
    BREAKDOWN = "breakdown"
    ACCUMULATION = "accumulation"
    DISTRIBUTION = "distribution"
    UNKNOWN = "unknown"


@dataclass
class PAInsight:
    """A price action insight."""
    priority: str  # high, medium, low
    type: str  # entry, exit, stop, level, signal
    message: str
    level: Optional[float] = None
    direction: Optional[str] = None
    
    def to_dict(self):
        return {
            "priority": self.priority,
            "type": self.type,
            "message": self.message,
            "level": self.level,
            "direction": self.direction,
        }


@dataclass 
class PANarrative:
    """Complete Price Action narrative."""
    symbol: str
    timeframe: str
    scenario: str
    trend: str  # bullish, bearish, neutral
    confidence: float
    
    # Text sections
    summary: str
    structure: str
    levels: str
    action: str
    price_context: str = ""  # What price is doing now
    
    # Data
    key_levels: Dict[str, float] = field(default_factory=dict)
    insights: List[PAInsight] = field(default_factory=list)
    
    def to_dict(self):
        return {
            "symbol": self.symbol,
            "timeframe": self.timeframe,
            "scenario": self.scenario,
            "trend": self.trend,
            "confidence": self.confidence,
            "summary": self.summary,
            "structure": self.structure,
            "levels": self.levels,
            "action": self.action,
            "price_context": self.price_context,
            "key_levels": self.key_levels,
            "insights": [i.to_dict() for i in self.insights],
        }


class PANarrativeBuilder:
    """Builds Price Action narratives from analysis data."""
    
    def build(self, data: Dict[str, Any], symbol: str, timeframe: str, current_price: float) -> PANarrative:
        """Build narrative from price action analysis data."""
        
        # Analyze structure
        swings = data.get('swings', [])
        structure_breaks = data.get('structure_breaks', [])
        protected_levels = data.get('protected_levels', [])
        fvgs = data.get('fvgs', [])
        liquidity = data.get('liquidity_pools', [])
        
        # Determine scenario
        scenario, trend, confidence = self._classify_scenario(
            swings, structure_breaks, protected_levels
        )
        
        # Build text sections
        summary = self._build_summary(symbol, timeframe, current_price, scenario, trend)
        structure = self._build_structure_analysis(swings, structure_breaks)
        levels = self._build_levels_analysis(protected_levels, fvgs, current_price)
        action = self._build_action_plan(scenario, trend, fvgs, protected_levels, current_price)
        price_context = self._build_price_context(data, current_price, trend)
        
        # Extract key levels
        key_levels = self._extract_key_levels(swings, protected_levels, fvgs, current_price)
        
        # Generate insights
        insights = self._generate_insights(
            structure_breaks, protected_levels, fvgs, liquidity, current_price
        )
        
        return PANarrative(
            symbol=symbol,
            timeframe=timeframe,
            scenario=scenario.value,
            trend=trend,
            confidence=confidence,
            summary=summary,
            structure=structure,
            levels=levels,
            action=action,
            price_context=price_context,
            key_levels=key_levels,
            insights=insights,
        )
    
    def _classify_scenario(self, swings, structure_breaks, levels) -> tuple:
        """Classify the price action scenario."""
        bullish_score = 0
        bearish_score = 0
        
        # Count structure breaks
        for sb in structure_breaks:
            if sb.get('direction') == 'up':
                bullish_score += 25
            else:
                bearish_score += 25
        
        # Analyze swings
        ext_swings = [s for s in swings if s.get('degree') == 'external']
        highs = [s for s in ext_swings if s.get('kind') == 'high']
        lows = [s for s in ext_swings if s.get('kind') == 'low']
        
        # HH/HL = bullish, LH/LL = bearish
        if len(highs) >= 2:
            if highs[-1].get('price', 0) > highs[-2].get('price', 0):
                bullish_score += 15
            else:
                bearish_score += 15
        
        if len(lows) >= 2:
            if lows[-1].get('price', 0) > lows[-2].get('price', 0):
                bullish_score += 15
            else:
                bearish_score += 15
        
        # Active protected levels
        active = [l for l in levels if not l.get('broken')]
        for l in active:
            if l.get('kind') == 'low':
                bullish_score += 5
            else:
                bearish_score += 5
        
        # Determine trend and scenario
        total = max(bullish_score + bearish_score, 1)
        
        if bullish_score > bearish_score * 1.3:
            trend = "bullish"
            scenario = PAScenario.UPTREND
        elif bearish_score > bullish_score * 1.3:
            trend = "bearish"
            scenario = PAScenario.DOWNTREND
        else:
            trend = "neutral"
            scenario = PAScenario.RANGING
        
        # Check for reversal signals
        if structure_breaks:
            recent = structure_breaks[-1]
            if recent.get('event_type') == 'choch':
                if recent.get('direction') == 'up':
                    scenario = PAScenario.BULLISH_REVERSAL
                    trend = "bullish"
                else:
                    scenario = PAScenario.BEARISH_REVERSAL
                    trend = "bearish"
        
        confidence = min(100, max(bullish_score, bearish_score) / total * 100)
        
        return scenario, trend, confidence
    
    def _build_summary(self, symbol, timeframe, price, scenario, trend) -> str:
        """Build summary text."""
        trend_desc = {
            "bullish": "in an **uptrend**, making higher highs and higher lows",
            "bearish": "in a **downtrend**, making lower highs and lower lows",
            "neutral": "**consolidating** with no clear directional bias",
        }
        
        scenario_desc = {
            PAScenario.UPTREND: "Bullish momentum is intact.",
            PAScenario.DOWNTREND: "Bearish momentum dominates.",
            PAScenario.RANGING: "Price is ranging between key levels.",
            PAScenario.BULLISH_REVERSAL: "A potential bullish reversal is forming.",
            PAScenario.BEARISH_REVERSAL: "A potential bearish reversal is forming.",
            PAScenario.BREAKOUT_UP: "Price is breaking out to the upside.",
            PAScenario.BREAKDOWN: "Price is breaking down to the downside.",
        }
        
        return f"""{symbol} on {timeframe} is {trend_desc.get(trend, 'unclear')}.
Current price: {price:,.2f}. {scenario_desc.get(scenario, '')}"""
    
    def _build_structure_analysis(self, swings, structure_breaks) -> str:
        """Build structure analysis text."""
        ext = [s for s in swings if s.get('degree') == 'external']
        bos_up = sum(1 for sb in structure_breaks if sb.get('direction') == 'up')
        bos_down = sum(1 for sb in structure_breaks if sb.get('direction') == 'down')
        
        lines = [
            f"**Structure Analysis:**",
            f"• {len(ext)} external swings define the market structure",
            f"• {bos_up} bullish BOS (structure breaks up)",
            f"• {bos_down} bearish BOS (structure breaks down)",
        ]
        
        if bos_up > bos_down:
            lines.append("• Structure is currently bullish - look for longs")
        elif bos_down > bos_up:
            lines.append("• Structure is currently bearish - look for shorts")
        else:
            lines.append("• Structure is mixed - wait for clarity")
        
        return "\n".join(lines)
    
    def _build_levels_analysis(self, protected, fvgs, current_price) -> str:
        """Build levels analysis text."""
        active = [l for l in protected if not l.get('broken')]
        unfilled = [f for f in fvgs if not f.get('filled')]
        
        above = [l for l in active if l.get('price', 0) > current_price]
        below = [l for l in active if l.get('price', 0) < current_price]
        
        lines = [
            f"**Key Levels:**",
            f"• {len(active)} protected levels active ({len(above)} above, {len(below)} below)",
            f"• {len(unfilled)} unfilled Fair Value Gaps",
        ]
        
        if below:
            nearest_support = max(l.get('price', 0) for l in below)
            lines.append(f"• Nearest support: {nearest_support:,.2f}")
        
        if above:
            nearest_resistance = min(l.get('price', 0) for l in above)
            lines.append(f"• Nearest resistance: {nearest_resistance:,.2f}")
        
        return "\n".join(lines)
    
    def _build_action_plan(self, scenario, trend, fvgs, levels, current_price) -> str:
        """Build action plan text."""
        unfilled = [f for f in fvgs if not f.get('filled')]
        active = [l for l in levels if not l.get('broken')]
        
        if trend == "bullish":
            action = """**Action Plan (Bullish Bias):**
• Look for pullbacks to FVG or protected lows for long entries
• Protected lows are stop loss invalidation points
• Target previous highs or extension levels"""
        elif trend == "bearish":
            action = """**Action Plan (Bearish Bias):**
• Look for rallies into FVG or protected highs for short entries
• Protected highs are stop loss invalidation points
• Target previous lows or extension levels"""
        else:
            action = """**Action Plan (Neutral):**
• Wait for structure break to confirm direction
• Trade range boundaries with tight stops
• Watch for accumulation (bullish) or distribution (bearish) patterns"""
        
        # Add specific levels
        if unfilled:
            bull_fvg = [f for f in unfilled if f.get('direction') == 'bullish']
            bear_fvg = [f for f in unfilled if f.get('direction') == 'bearish']
            if trend == "bullish" and bull_fvg:
                nearest = min(bull_fvg, key=lambda f: abs(f.get('low', 0) - current_price))
                action += f"\n• Entry zone: FVG @ {nearest.get('low', 0):,.2f}-{nearest.get('high', 0):,.2f}"
            elif trend == "bearish" and bear_fvg:
                nearest = min(bear_fvg, key=lambda f: abs(f.get('high', 0) - current_price))
                action += f"\n• Entry zone: FVG @ {nearest.get('low', 0):,.2f}-{nearest.get('high', 0):,.2f}"
        
        return action
    
    def _extract_key_levels(self, swings, levels, fvgs, current_price) -> Dict[str, float]:
        """Extract key price levels."""
        result = {}
        
        ext = [s for s in swings if s.get('degree') == 'external']
        highs = [s.get('price', 0) for s in ext if s.get('kind') == 'high']
        lows = [s.get('price', 0) for s in ext if s.get('kind') == 'low']
        
        if highs:
            result['external_high'] = max(highs)
        if lows:
            result['external_low'] = min(lows)
        
        active = [l for l in levels if not l.get('broken')]
        active_lows = [l.get('price', 0) for l in active if l.get('kind') == 'low']
        active_highs = [l.get('price', 0) for l in active if l.get('kind') == 'high']
        
        if active_lows:
            result['protected_low'] = max(active_lows)
        if active_highs:
            result['protected_high'] = min(active_highs)
        
        unfilled = [f for f in fvgs if not f.get('filled')]
        if unfilled and current_price:
            nearest = min(unfilled, key=lambda f: abs(f.get('low', 0) - current_price))
            result['nearest_fvg'] = nearest.get('low', 0)
        
        return result
    
    def _generate_insights(self, structure_breaks, levels, fvgs, liquidity, current_price) -> List[PAInsight]:
        """Generate trading insights."""
        insights = []
        
        # Recent structure break
        if structure_breaks:
            recent = structure_breaks[-1]
            direction = "bullish" if recent.get('direction') == 'up' else "bearish"
            price = recent.get('break_price') or recent.get('level', 0)
            insights.append(PAInsight(
                priority="high",
                type="signal",
                message=f"Recent {direction} BOS @ {price:,.2f} confirms trend",
                level=price,
                direction=direction,
            ))
        
        # Protected levels near price
        if current_price:
            active = [l for l in levels if not l.get('broken')]
            for l in active:
                distance = abs(l.get('price', 0) - current_price) / current_price * 100
                if distance < 1:
                    kind = "support" if l.get('kind') == 'low' else "resistance"
                    insights.append(PAInsight(
                        priority="high",
                        type="level",
                        message=f"Protected {kind} @ {l.get('price', 0):,.2f} - CRITICAL level",
                        level=l.get('price', 0),
                        direction="bullish" if kind == "support" else "bearish",
                    ))
        
        # FVG opportunities
        unfilled = [f for f in fvgs if not f.get('filled')]
        if unfilled and current_price:
            nearest = min(unfilled, key=lambda f: abs(f.get('low', 0) - current_price))
            distance = abs(nearest.get('low', 0) - current_price) / current_price * 100
            if distance < 2:
                insights.append(PAInsight(
                    priority="high",
                    type="entry",
                    message=f"Price near FVG @ {nearest.get('low', 0):,.2f} - potential entry",
                    level=nearest.get('low', 0),
                    direction=nearest.get('direction'),
                ))
        
        # Liquidity targets
        if liquidity:
            active_liq = [l for l in liquidity if not l.get('swept')]
            if active_liq:
                insights.append(PAInsight(
                    priority="medium",
                    type="level",
                    message=f"{len(active_liq)} liquidity pools as potential targets",
                ))
        
        return insights
    
    def _build_price_context(self, data: Dict[str, Any], current_price: float, trend: str) -> str:
        """Build contextual analysis of what price is currently doing."""
        if not current_price:
            return "Current price data not available."
        
        lines = []
        swings = data.get('swings', [])
        structure_breaks = data.get('structure_breaks', [])
        protected_levels = data.get('protected_levels', [])
        fvgs = data.get('fvgs', [])
        
        # External swings for range calculation
        ext = [s for s in swings if s.get('degree') == 'external']
        highs = [s.get('price', 0) for s in ext if s.get('kind') == 'high']
        lows = [s.get('price', 0) for s in ext if s.get('kind') == 'low']
        
        if highs and lows:
            high = max(highs)
            low = min(lows)
            range_size = high - low
            position = (current_price - low) / range_size if range_size > 0 else 0.5
            
            if position > 0.75:
                lines.append(f"📍 Price at {current_price:,.2f} is in **PREMIUM** (top 25%)")
                lines.append(f"   Bearish reaction zone - watch for shorts if bearish bias")
            elif position < 0.25:
                lines.append(f"📍 Price at {current_price:,.2f} is in **DISCOUNT** (bottom 25%)")
                lines.append(f"   Bullish reaction zone - watch for longs if bullish bias")
            else:
                lines.append(f"📍 Price at {current_price:,.2f} is near **EQUILIBRIUM**")
                lines.append(f"   Wait for price to reach premium/discount for better entries")
        
        # Recent structure break context
        if structure_breaks:
            recent = structure_breaks[-1]
            break_price = recent.get('break_price') or recent.get('level', 0)
            if break_price:
                dist = abs(break_price - current_price) / current_price * 100
                direction = "bullish ↑" if recent.get('direction') == 'up' else "bearish ↓"
                
                if dist < 0.5:
                    lines.append(f"\n⚡ JUST broke structure {direction} @ {break_price:,.2f}")
                    lines.append("   Fresh break - momentum is active!")
                elif dist < 2:
                    lines.append(f"\n⚡ Recent {direction} BOS @ {break_price:,.2f} ({dist:.1f}% away)")
                    if recent.get('direction') == 'up':
                        lines.append("   May pull back to retest break level")
                    else:
                        lines.append("   May rally to retest break level")
        
        # Protected level proximity
        active_levels = [l for l in protected_levels if not l.get('broken')]
        nearby = []
        for l in active_levels:
            dist = abs(l.get('price', 0) - current_price) / current_price * 100
            if dist < 2:
                nearby.append((l, dist))
        
        if nearby:
            lines.append("\n**Nearby Critical Levels:**")
            for l, dist in sorted(nearby, key=lambda x: x[1])[:3]:
                kind = "🛡️ Support" if l.get('kind') == 'low' else "🎯 Resistance"
                status = "TOUCHING!" if dist < 0.5 else f"{dist:.1f}% away"
                lines.append(f"   {kind} @ {l.get('price', 0):,.2f} - {status}")
        
        # FVG proximity
        unfilled = [f for f in fvgs if not f.get('filled')]
        if unfilled:
            nearest = min(unfilled, key=lambda f: abs(f.get('low', 0) - current_price))
            fvg_mid = (nearest.get('low', 0) + nearest.get('high', 0)) / 2
            dist = abs(fvg_mid - current_price) / current_price * 100
            
            if dist < 0.5:
                lines.append(f"\n🎯 Price is **INSIDE** FVG @ {nearest.get('low', 0):,.2f}-{nearest.get('high', 0):,.2f}")
                lines.append(f"   {nearest.get('direction', 'unknown').upper()} gap - watch for reaction!")
            elif dist < 2:
                lines.append(f"\n📦 Nearest FVG {dist:.1f}% away @ {nearest.get('low', 0):,.2f}-{nearest.get('high', 0):,.2f}")
        
        if not lines:
            lines.append(f"Price at {current_price:,.2f} - no immediate levels being tested")
        
        return "\n".join(lines)


def build_pa_narrative(data: Dict[str, Any], symbol: str, timeframe: str, current_price: float) -> PANarrative:
    """Convenience function to build PA narrative."""
    builder = PANarrativeBuilder()
    return builder.build(data, symbol, timeframe, current_price)
