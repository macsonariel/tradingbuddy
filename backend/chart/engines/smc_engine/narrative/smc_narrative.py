"""SMC Narrative - Human-friendly Smart Money Concepts analysis.

Uses ICT/SMC terminology:
- Order Blocks (Demand/Supply Zones)
- Breaker Blocks
- OTE Zones (Optimal Trade Entry)
- Kill Zones (Session Times)
- Buy-Side / Sell-Side Liquidity
- Inducement
"""
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Optional, Any


class SMCScenario(Enum):
    """SMC market scenarios."""
    BULLISH_PD_ARRAY = "bullish_pd_array"      # Premium/Discount bullish
    BEARISH_PD_ARRAY = "bearish_pd_array"      # Premium/Discount bearish
    ACCUMULATION = "accumulation"              # Smart money accumulating
    DISTRIBUTION = "distribution"              # Smart money distributing
    LIQUIDITY_HUNT = "liquidity_hunt"          # Sweeping stops
    OTE_LONG = "ote_long"                      # OTE for longs
    OTE_SHORT = "ote_short"                    # OTE for shorts
    CONSOLIDATION = "consolidation"            # No clear direction
    UNKNOWN = "unknown"


@dataclass
class SMCInsight:
    """An SMC trading insight."""
    priority: str  # high, medium, low
    type: str  # order_block, ote, liquidity, kill_zone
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
class SMCNarrative:
    """Complete SMC narrative."""
    symbol: str
    timeframe: str
    scenario: str
    bias: str  # bullish, bearish, neutral
    confidence: float
    
    # Text sections
    summary: str
    institutional: str   # Smart money activity
    zones: str           # Order blocks, OTE zones
    execution: str       # Trade execution plan
    price_context: str = ""  # What price is doing now
    
    # Data
    key_zones: Dict[str, Any] = field(default_factory=dict)
    insights: List[SMCInsight] = field(default_factory=list)
    
    def to_dict(self):
        return {
            "symbol": self.symbol,
            "timeframe": self.timeframe,
            "scenario": self.scenario,
            "bias": self.bias,
            "confidence": self.confidence,
            "summary": self.summary,
            "institutional": self.institutional,
            "zones": self.zones,
            "execution": self.execution,
            "price_context": self.price_context,
            "key_zones": self.key_zones,
            "insights": [i.to_dict() for i in self.insights],
        }


class SMCNarrativeBuilder:
    """Builds SMC narratives from analysis data."""
    
    def build(self, data: Dict[str, Any], symbol: str, timeframe: str) -> SMCNarrative:
        """Build narrative from SMC analysis data."""
        
        # Extract data
        order_blocks = data.get('order_blocks', [])
        breaker_blocks = data.get('breaker_blocks', [])
        ote_zones = data.get('ote_zones', [])
        inducements = data.get('inducements', [])
        kill_zones = data.get('kill_zones', [])
        current_price = data.get('current_price', 0)
        
        # Determine scenario
        scenario, bias, confidence = self._classify_scenario(
            order_blocks, ote_zones, inducements, current_price
        )
        
        # Build text sections
        summary = self._build_summary(symbol, timeframe, current_price, scenario, bias)
        institutional = self._build_institutional_analysis(order_blocks, breaker_blocks, inducements)
        zones = self._build_zones_analysis(order_blocks, ote_zones, kill_zones, current_price)
        execution = self._build_execution_plan(scenario, bias, order_blocks, ote_zones, current_price)
        price_context = self._build_price_context(data, current_price, bias)
        
        # Extract key zones
        key_zones = self._extract_key_zones(order_blocks, ote_zones, current_price)
        
        # Generate insights
        insights = self._generate_insights(
            order_blocks, ote_zones, inducements, kill_zones, current_price
        )
        
        return SMCNarrative(
            symbol=symbol,
            timeframe=timeframe,
            scenario=scenario.value,
            bias=bias,
            confidence=confidence,
            summary=summary,
            institutional=institutional,
            zones=zones,
            execution=execution,
            price_context=price_context,
            key_zones=key_zones,
            insights=insights,
        )
    
    def _classify_scenario(self, order_blocks, ote_zones, inducements, current_price) -> tuple:
        """Classify the SMC scenario."""
        bullish_score = 0
        bearish_score = 0
        
        # Order blocks direction
        for ob in order_blocks:
            if not ob.get('mitigated'):
                if ob.get('direction') == 'bullish':
                    bullish_score += 20
                else:
                    bearish_score += 20
        
        # Active OTE zones
        active_ote = [o for o in ote_zones if o.get('active')]
        for ote in active_ote:
            if ote.get('direction') == 'bullish':
                bullish_score += 30
            else:
                bearish_score += 30
        
        # Active inducements
        active_ind = [i for i in inducements if not i.get('swept')]
        for ind in active_ind:
            if ind.get('direction') == 'above':  # Buy-side liquidity
                bearish_score += 10  # Target for shorts
            else:  # Sell-side liquidity
                bullish_score += 10  # Target for longs
        
        # Determine bias
        total = max(bullish_score + bearish_score, 1)
        
        if bullish_score > bearish_score * 1.3:
            bias = "bullish"
        elif bearish_score > bullish_score * 1.3:
            bias = "bearish"
        else:
            bias = "neutral"
        
        # Determine scenario
        if active_ote:
            scenario = SMCScenario.OTE_LONG if bias == "bullish" else SMCScenario.OTE_SHORT
        elif bias == "bullish":
            scenario = SMCScenario.BULLISH_PD_ARRAY
        elif bias == "bearish":
            scenario = SMCScenario.BEARISH_PD_ARRAY
        else:
            scenario = SMCScenario.CONSOLIDATION
        
        confidence = min(100, max(bullish_score, bearish_score) / total * 100) if total > 0 else 0
        
        return scenario, bias, confidence
    
    def _build_summary(self, symbol, timeframe, price, scenario, bias) -> str:
        """Build summary text with SMC terminology."""
        bias_desc = {
            "bullish": "showing **bullish institutional activity** with demand zones in play",
            "bearish": "showing **bearish institutional activity** with supply zones dominating",
            "neutral": "in **consolidation** - smart money may be accumulating or distributing",
        }
        
        scenario_desc = {
            SMCScenario.BULLISH_PD_ARRAY: "Price is in discount territory - look for longs.",
            SMCScenario.BEARISH_PD_ARRAY: "Price is in premium territory - look for shorts.",
            SMCScenario.OTE_LONG: "An **Optimal Trade Entry** zone for longs is active!",
            SMCScenario.OTE_SHORT: "An **Optimal Trade Entry** zone for shorts is active!",
            SMCScenario.LIQUIDITY_HUNT: "Smart money is hunting liquidity stops.",
            SMCScenario.CONSOLIDATION: "Wait for clear order block reaction.",
        }
        
        return f"""{symbol} on {timeframe} is {bias_desc.get(bias, 'unclear')}.
Current price: {price:,.2f}. {scenario_desc.get(scenario, '')}"""
    
    def _build_institutional_analysis(self, order_blocks, breakers, inducements) -> str:
        """Analyze institutional (smart money) activity."""
        fresh_demand = [ob for ob in order_blocks if not ob.get('mitigated') and ob.get('direction') == 'bullish']
        fresh_supply = [ob for ob in order_blocks if not ob.get('mitigated') and ob.get('direction') == 'bearish']
        active_ind = [i for i in inducements if not i.get('swept')]
        
        lines = [
            "**Institutional Activity:**",
            f"• {len(fresh_demand)} fresh **Demand Zones** (bullish order blocks)",
            f"• {len(fresh_supply)} fresh **Supply Zones** (bearish order blocks)",
            f"• {len(breakers)} **Breaker Blocks** (mitigated OBs turned support/resistance)",
            f"• {len(active_ind)} **Inducement Levels** (stop hunts pending)",
        ]
        
        if len(fresh_demand) > len(fresh_supply):
            lines.append("• Smart money appears to be **accumulating** (bullish intent)")
        elif len(fresh_supply) > len(fresh_demand):
            lines.append("• Smart money appears to be **distributing** (bearish intent)")
        
        return "\n".join(lines)
    
    def _build_zones_analysis(self, order_blocks, ote_zones, kill_zones, current_price) -> str:
        """Analyze key SMC zones."""
        fresh_obs = [ob for ob in order_blocks if not ob.get('mitigated')]
        active_ote = [o for o in ote_zones if o.get('active')]
        active_kz = [k for k in kill_zones if k.get('active')]
        
        lines = ["**Key SMC Zones:**"]
        
        # Order blocks
        if fresh_obs:
            for ob in fresh_obs[:3]:
                zone_type = "DEMAND" if ob.get('direction') == 'bullish' else "SUPPLY"
                lines.append(f"• {zone_type} Zone: {ob.get('low', 0):,.2f} - {ob.get('high', 0):,.2f}")
        
        # OTE zones
        if active_ote:
            for ote in active_ote[:2]:
                direction = "LONG" if ote.get('direction') == 'bullish' else "SHORT"
                lines.append(f"• OTE {direction}: {ote.get('low', 0):,.2f} - {ote.get('high', 0):,.2f}")
        
        # Kill zones
        if active_kz:
            kz_names = [k.get('display_name', k.get('name', '')) for k in active_kz]
            lines.append(f"• Active Session: {', '.join(kz_names)}")
        
        if not (fresh_obs or active_ote):
            lines.append("• No fresh zones at current price level")
        
        return "\n".join(lines)
    
    def _build_execution_plan(self, scenario, bias, order_blocks, ote_zones, current_price) -> str:
        """Build execution plan with SMC terminology."""
        active_ote = [o for o in ote_zones if o.get('active')]
        fresh_demand = [ob for ob in order_blocks if not ob.get('mitigated') and ob.get('direction') == 'bullish']
        fresh_supply = [ob for ob in order_blocks if not ob.get('mitigated') and ob.get('direction') == 'bearish']
        
        if bias == "bullish":
            lines = [
                "**Execution Plan (Bullish Bias):**",
                "• Wait for price to pull back to Demand Zone or OTE",
                "• Look for bullish reaction (rejection wick, engulfing candle)",
                "• Entry: At or near order block high",
                "• Stop: Below order block low (with buffer)",
                "• Target: Previous swing high or buy-side liquidity",
            ]
            if active_ote:
                ote = active_ote[0]
                lines.append(f"\n🎯 OTE Entry Zone: {ote.get('low', 0):,.2f} - {ote.get('high', 0):,.2f}")
            elif fresh_demand:
                ob = fresh_demand[0]
                lines.append(f"\n📦 Demand Zone: {ob.get('low', 0):,.2f} - {ob.get('high', 0):,.2f}")
        
        elif bias == "bearish":
            lines = [
                "**Execution Plan (Bearish Bias):**",
                "• Wait for price to rally into Supply Zone or OTE",
                "• Look for bearish reaction (rejection wick, engulfing candle)",
                "• Entry: At or near order block low",
                "• Stop: Above order block high (with buffer)",
                "• Target: Previous swing low or sell-side liquidity",
            ]
            if active_ote:
                ote = active_ote[0]
                lines.append(f"\n🎯 OTE Entry Zone: {ote.get('low', 0):,.2f} - {ote.get('high', 0):,.2f}")
            elif fresh_supply:
                ob = fresh_supply[0]
                lines.append(f"\n📦 Supply Zone: {ob.get('low', 0):,.2f} - {ob.get('high', 0):,.2f}")
        
        else:
            lines = [
                "**Execution Plan (Neutral):**",
                "• Wait for clear break of structure (CHoCH or BOS)",
                "• Watch for order block to form on the break",
                "• Don't force trades in choppy conditions",
                "• Monitor kill zones for increased volatility",
            ]
        
        return "\n".join(lines)
    
    def _extract_key_zones(self, order_blocks, ote_zones, current_price) -> Dict[str, Any]:
        """Extract key zone data."""
        result = {}
        
        fresh = [ob for ob in order_blocks if not ob.get('mitigated')]
        demand = [ob for ob in fresh if ob.get('direction') == 'bullish']
        supply = [ob for ob in fresh if ob.get('direction') == 'bearish']
        
        if demand:
            nearest = max(demand, key=lambda x: x.get('high', 0))
            result['nearest_demand'] = {
                'low': nearest.get('low'),
                'high': nearest.get('high'),
            }
        
        if supply:
            nearest = min(supply, key=lambda x: x.get('low', 0))
            result['nearest_supply'] = {
                'low': nearest.get('low'),
                'high': nearest.get('high'),
            }
        
        active_ote = [o for o in ote_zones if o.get('active')]
        if active_ote:
            ote = active_ote[0]
            result['active_ote'] = {
                'low': ote.get('low'),
                'high': ote.get('high'),
                'direction': ote.get('direction'),
            }
        
        return result
    
    def _generate_insights(self, order_blocks, ote_zones, inducements, kill_zones, current_price) -> List[SMCInsight]:
        """Generate SMC trading insights."""
        insights = []
        
        # Active OTE (highest priority)
        active_ote = [o for o in ote_zones if o.get('active')]
        if active_ote:
            ote = active_ote[0]
            direction = "LONG" if ote.get('direction') == 'bullish' else "SHORT"
            insights.append(SMCInsight(
                priority="high",
                type="ote",
                message=f"Active OTE for {direction} @ {ote.get('low', 0):,.2f}-{ote.get('high', 0):,.2f}",
                level=ote.get('midpoint', ote.get('low', 0)),
                direction=ote.get('direction'),
            ))
        
        # Fresh order blocks near price
        if current_price:
            fresh = [ob for ob in order_blocks if not ob.get('mitigated')]
            for ob in fresh[:3]:
                distance = abs(ob.get('high', 0) - current_price) / current_price * 100
                if distance < 2:
                    zone_type = "Demand" if ob.get('direction') == 'bullish' else "Supply"
                    insights.append(SMCInsight(
                        priority="high",
                        type="order_block",
                        message=f"{zone_type} Zone @ {ob.get('low', 0):,.2f}-{ob.get('high', 0):,.2f}",
                        level=ob.get('high', 0) if ob.get('direction') == 'bullish' else ob.get('low', 0),
                        direction=ob.get('direction'),
                    ))
        
        # Active kill zones
        active_kz = [k for k in kill_zones if k.get('active')]
        if active_kz:
            for kz in active_kz:
                insights.append(SMCInsight(
                    priority="medium",
                    type="kill_zone",
                    message=f"In {kz.get('display_name', kz.get('name', ''))} - high volatility session",
                ))
        
        # Inducement levels
        active_ind = [i for i in inducements if not i.get('swept')]
        if active_ind:
            bsl = [i for i in active_ind if i.get('direction') == 'above']
            ssl = [i for i in active_ind if i.get('direction') == 'below']
            if bsl:
                insights.append(SMCInsight(
                    priority="medium",
                    type="liquidity",
                    message=f"{len(bsl)} Buy-Side Liquidity levels above price",
                    direction="bearish",
                ))
            if ssl:
                insights.append(SMCInsight(
                    priority="medium",
                    type="liquidity",
                    message=f"{len(ssl)} Sell-Side Liquidity levels below price",
                    direction="bullish",
                ))
        
        return insights
    
    def _build_price_context(self, data: Dict[str, Any], current_price: float, bias: str) -> str:
        """Build contextual analysis of what price is doing relative to SMC zones."""
        if not current_price:
            return "Current price data not available."
        
        lines = []
        order_blocks = data.get('order_blocks', [])
        ote_zones = data.get('ote_zones', [])
        inducements = data.get('inducements', [])
        kill_zones = data.get('kill_zones', [])
        
        # Order Block proximity
        fresh_obs = [ob for ob in order_blocks if not ob.get('mitigated')]
        demand_zones = [ob for ob in fresh_obs if ob.get('direction') == 'bullish']
        supply_zones = [ob for ob in fresh_obs if ob.get('direction') == 'bearish']
        
        # Check if price is inside any Order Block
        inside_ob = None
        for ob in fresh_obs:
            if ob.get('low', 0) <= current_price <= ob.get('high', float('inf')):
                inside_ob = ob
                break
        
        if inside_ob:
            zone_type = "DEMAND (bullish)" if inside_ob.get('direction') == 'bullish' else "SUPPLY (bearish)"
            lines.append(f"📦 Price is **INSIDE** {zone_type} ORDER BLOCK!")
            lines.append(f"   Zone: {inside_ob.get('low', 0):,.2f} - {inside_ob.get('high', 0):,.2f}")
            if inside_ob.get('direction') == 'bullish':
                lines.append("   🟢 Watch for bullish reaction - potential long entry")
            else:
                lines.append("   🔴 Watch for bearish reaction - potential short entry")
        else:
            # Find nearest Order Block
            if fresh_obs:
                nearest = min(fresh_obs, key=lambda ob: min(
                    abs(ob.get('low', 0) - current_price),
                    abs(ob.get('high', 0) - current_price)
                ))
                zone_type = "Demand" if nearest.get('direction') == 'bullish' else "Supply"
                dist = min(
                    abs(nearest.get('low', 0) - current_price),
                    abs(nearest.get('high', 0) - current_price)
                ) / current_price * 100
                
                position = "below" if current_price > nearest.get('high', 0) else "above"
                lines.append(f"📦 Nearest {zone_type} Zone: {dist:.1f}% {position}")
                lines.append(f"   {nearest.get('low', 0):,.2f} - {nearest.get('high', 0):,.2f}")
        
        # OTE Zone proximity
        active_ote = [o for o in ote_zones if o.get('active')]
        if active_ote:
            ote = active_ote[0]
            direction = "LONG" if ote.get('direction') == 'bullish' else "SHORT"
            
            if ote.get('low', 0) <= current_price <= ote.get('high', float('inf')):
                lines.append(f"\n🎯 Price is **INSIDE** OTE ZONE for {direction}!")
                lines.append(f"   OTE: {ote.get('low', 0):,.2f} - {ote.get('high', 0):,.2f}")
                lines.append("   ⚡ PRIME ENTRY LOCATION - look for confirmation!")
            else:
                dist = min(
                    abs(ote.get('low', 0) - current_price),
                    abs(ote.get('high', 0) - current_price)
                ) / current_price * 100
                if dist < 2:
                    lines.append(f"\n🎯 OTE Zone for {direction} is {dist:.1f}% away")
                    lines.append("   Approaching optimal entry zone")
        
        # Liquidity (Inducement) proximity
        active_ind = [i for i in inducements if not i.get('swept')]
        if active_ind:
            bsl = [i for i in active_ind if i.get('direction') == 'above']
            ssl = [i for i in active_ind if i.get('direction') == 'below']
            
            if bsl:
                nearest_bsl = min(bsl, key=lambda i: abs(i.get('price', 0) - current_price))
                dist = abs(nearest_bsl.get('price', 0) - current_price) / current_price * 100
                if dist < 2:
                    lines.append(f"\n💰 Buy-Side Liquidity @ {nearest_bsl.get('price', 0):,.2f} ({dist:.1f}% above)")
                    lines.append("   Stop hunt target for shorts / resistance for longs")
            
            if ssl:
                nearest_ssl = min(ssl, key=lambda i: abs(i.get('price', 0) - current_price))
                dist = abs(nearest_ssl.get('price', 0) - current_price) / current_price * 100
                if dist < 2:
                    lines.append(f"\n💰 Sell-Side Liquidity @ {nearest_ssl.get('price', 0):,.2f} ({dist:.1f}% below)")
                    lines.append("   Stop hunt target for longs / support for shorts")
        
        # Kill Zone status
        active_kz = [k for k in kill_zones if k.get('active')]
        if active_kz:
            kz_names = [k.get('display_name', k.get('name', '')) for k in active_kz]
            lines.append(f"\n⏰ Active Kill Zone: {', '.join(kz_names)}")
            lines.append("   High volatility session - institutional activity likely")
        
        if not lines:
            lines.append(f"Price at {current_price:,.2f} - monitoring SMC zones...")
        
        return "\n".join(lines)


def build_smc_narrative(data: Dict[str, Any], symbol: str, timeframe: str) -> SMCNarrative:
    """Convenience function to build SMC narrative."""
    builder = SMCNarrativeBuilder()
    return builder.build(data, symbol, timeframe)

