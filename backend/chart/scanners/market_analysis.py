"""
Market Analysis Aggregator
Combines results from all detection algorithms into a unified, AI-ready market analysis

Integrates:
- Events Detection (structure breaks, range breaks, momentum shifts, range states)
- Key Levels Detection (support/resistance, structural highs/lows)
- Momentum Detection
- Phase Detection
- Swing Detection
- Volatility Detection
- Volume Detection
"""

from typing import Dict, Any, Optional, List
from dataclasses import dataclass, asdict
import json
import logging
from datetime import datetime

from backend.chart.scanners.events_scanner import detect_events, EventsConfig
from backend.chart.scanners.key_levels_scanner import detect_key_levels, KeyLevelsConfig
from backend.chart.scanners.momentum_scanner import calculate_momentum
from backend.chart.scanners.phase_scanner import detect_market_phases
from backend.chart.scanners.swing_scanner_legacy import detect_swing_structure
from backend.chart.scanners.volatility_scanner import calculate_volatility_analysis, VolatilityConfig
from backend.chart.scanners.volume_scanner import calculate_volume_analysis, VolumeConfig

logger = logging.getLogger(__name__)


@dataclass
class MarketAnalysisConfig:
    """Configuration for Market Analysis Aggregator"""
    timeframe: str = "1h"
    # Events detection config
    events_recent_threshold: int = 3
    events_use_volume_for_range_confidence: bool = False
    # Key levels config
    key_levels_consolidation_distance_pct: float = 0.005
    key_levels_invalidate_broken_levels: bool = True
    key_levels_respect_bounce_bars: int = 3
    key_levels_respect_min_bounce_pct: float = 0.001
    key_levels_strength_decay_enabled: bool = True
    key_levels_strength_decay_period: int = 20
    key_levels_strength_decay_rate: float = 0.05
    key_levels_min_strength_threshold: float = 0.2
    # Momentum config
    momentum_lookback: int = 5
    # Volatility config
    volatility_vol_window: int = 20
    volatility_atr_window: int = 14
    volatility_regime_window: int = 100
    # Volume config
    volume_lookback: int = 5
    volume_average_period: int = 20


def aggregate_market_analysis(
    chart_data: Dict[str, Any],
    config: Optional[MarketAnalysisConfig] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Aggregate market analysis from all detection algorithms
    
    Args:
        chart_data: Chart data with x, open, high, low, close, volume arrays
        config: MarketAnalysisConfig object (optional)
        **kwargs: Override config values
    
    Returns:
        Dictionary with aggregated market analysis in AI-ready format
    """
    if config is None:
        config = MarketAnalysisConfig()
    
    # Allow kwargs to override config
    for key, value in kwargs.items():
        if hasattr(config, key):
            setattr(config, key, value)
    
    if not chart_data or not chart_data.get("close"):
        return {
            "error": "Invalid chart data",
            "timestamp": datetime.now().isoformat()
        }
    
    current_index = len(chart_data["close"]) - 1
    current_price = chart_data["close"][current_index] if current_index >= 0 else None
    current_timestamp = chart_data.get("x", [None])[current_index] if current_index < len(chart_data.get("x", [])) else None
    
    # Initialize aggregated result
    analysis = {
        "timestamp": current_timestamp or datetime.now().isoformat(),
        "currentIndex": current_index,
        "currentPrice": current_price,
        "timeframe": config.timeframe,
        "analysis": {}
    }
    
    # 1. Detect Swings (needed for other analyses)
    logger.info("Detecting swing structure...")
    try:
        swings = detect_swing_structure(
            chart_data,
            timeframe=config.timeframe,
            sensitivity_factor=1.0,
            detect_micro=True
        )
        analysis["analysis"]["swings"] = {
            "total": len(swings),
            "recent": [s for s in swings if s.get("index", -1) >= current_index - 10],
            "summary": {
                "macro_highs": len([s for s in swings if s.get("type") == "high" and s.get("swingType") == "macro"]),
                "macro_lows": len([s for s in swings if s.get("type") == "low" and s.get("swingType") == "macro"]),
                "micro_highs": len([s for s in swings if s.get("type") == "high" and s.get("swingType") == "micro"]),
                "micro_lows": len([s for s in swings if s.get("type") == "low" and s.get("swingType") == "micro"]),
                "recent_bos": len([s for s in swings if s.get("bos", False) and s.get("index", -1) >= current_index - 10]),
                "recent_choch": len([s for s in swings if s.get("choch", False) and s.get("index", -1) >= current_index - 10])
            }
        }
    except Exception as e:
        logger.error(f"Error detecting swings: {e}")
        analysis["analysis"]["swings"] = {"error": str(e)}
    
    # 2. Detect Market Phases
    logger.info("Detecting market phases...")
    try:
        phases = detect_market_phases(chart_data, None, None, None)
        if isinstance(phases, list):
            current_phase = None
            for phase in phases:
                start_idx = phase.get("startIndex", -1)
                end_idx = phase.get("endIndex", -1)
                if start_idx <= current_index <= end_idx:
                    current_phase = phase
                    break
            
            analysis["analysis"]["phases"] = {
                "current": current_phase,
                "total": len(phases),
                "recent": [p for p in phases if p.get("endIndex", -1) >= current_index - 20],
                "summary": {
                    "uptrend": len([p for p in phases if p.get("type", "").lower() == "uptrend"]),
                    "downtrend": len([p for p in phases if p.get("type", "").lower() == "downtrend"]),
                    "pre_uptrend": len([p for p in phases if p.get("type", "").lower() == "pre-uptrend"]),
                    "pre_downtrend": len([p for p in phases if p.get("type", "").lower() == "pre-downtrend"]),
                    "range": len([p for p in phases if p.get("type", "").lower() == "range"]),
                    "indecision": len([p for p in phases if p.get("type", "").lower() == "indecision"])
                }
            }
    except Exception as e:
        logger.error(f"Error detecting phases: {e}")
        analysis["analysis"]["phases"] = {"error": str(e)}
    
    # 3. Detect Events
    logger.info("Detecting trading events...")
    try:
        events_config = EventsConfig(
            timeframe=config.timeframe,
            recent_threshold=config.events_recent_threshold,
            use_volume_for_range_confidence=config.events_use_volume_for_range_confidence
        )
        events_result = detect_events(chart_data, events_config)
        
        analysis["analysis"]["events"] = {
            "has_structure_break": events_result.get("events", {}).get("structureBreak", False),
            "has_range_break_attempt": events_result.get("events", {}).get("rangeBreakAttempt", False),
            "has_momentum_shift": events_result.get("events", {}).get("momentumShift", False),
            "has_range_state": events_result.get("events", {}).get("rangeState", False),
            "recent_events": {
                "structure_breaks": [
                    {
                        "subtype": e.get("subtype"),
                        "bars_ago": e.get("barsAgo"),
                        "confidence": e.get("confidence"),
                        "strength": e.get("eventStrength"),
                        "price": e.get("price"),  # Price at which event occurred
                        "index": e.get("index"),  # Index where event occurred
                        "direction": e.get("metadata", {}).get("direction"),
                        "summary": e.get("metadata", {}).get("event_summary"),
                        "intent": e.get("metadata", {}).get("event_intent")
                    }
                    for e in events_result.get("eventDetails", {}).get("structureBreaks", [])
                    if e.get("isRecent", False)
                ],
                "range_break_attempts": [
                    {
                        "subtype": e.get("subtype"),
                        "bars_ago": e.get("barsAgo"),
                        "confidence": e.get("confidence"),
                        "strength": e.get("eventStrength"),
                        "price": e.get("price"),  # Price at which break occurred
                        "index": e.get("index"),  # Index where break occurred
                        "break_type": e.get("metadata", {}).get("break_type"),
                        "zone_high": e.get("metadata", {}).get("zone_high"),
                        "zone_low": e.get("metadata", {}).get("zone_low"),
                        "summary": e.get("metadata", {}).get("event_summary"),
                        "intent": e.get("metadata", {}).get("event_intent")
                    }
                    for e in events_result.get("eventDetails", {}).get("rangeBreakAttempts", [])
                    if e.get("isRecent", False)
                ],
                "momentum_shifts": [
                    {
                        "subtype": e.get("subtype"),
                        "bars_ago": e.get("barsAgo"),
                        "confidence": e.get("confidence"),
                        "strength": e.get("eventStrength"),
                        "price": e.get("price"),  # Price at which momentum shifted
                        "index": e.get("index"),  # Index where shift occurred
                        "from_direction": e.get("metadata", {}).get("from_direction"),
                        "to_direction": e.get("metadata", {}).get("to_direction"),
                        "summary": e.get("metadata", {}).get("event_summary"),
                        "intent": e.get("metadata", {}).get("event_intent")
                    }
                    for e in events_result.get("eventDetails", {}).get("momentumShifts", [])
                    if e.get("isRecent", False)
                ],
                "range_states": [
                    {
                        "subtype": e.get("subtype"),
                        "bars_ago": e.get("barsAgo"),
                        "confidence": e.get("confidence"),
                        "strength": e.get("eventStrength"),
                        "price": e.get("price"),  # Current price in range
                        "index": e.get("index"),  # Current index
                        "range_duration": e.get("metadata", {}).get("range_duration"),
                        "range_high": e.get("metadata", {}).get("range_high"),
                        "range_low": e.get("metadata", {}).get("range_low"),
                        "compression_strength": e.get("metadata", {}).get("compression_strength"),
                        "summary": e.get("metadata", {}).get("event_summary"),
                        "intent": e.get("metadata", {}).get("event_intent")
                    }
                    for e in events_result.get("eventDetails", {}).get("rangeStates", [])
                    if e.get("isRecent", False)
                ]
            },
            "all_events_count": {
                "structure_breaks": len(events_result.get("eventDetails", {}).get("structureBreaks", [])),
                "range_break_attempts": len(events_result.get("eventDetails", {}).get("rangeBreakAttempts", [])),
                "momentum_shifts": len(events_result.get("eventDetails", {}).get("momentumShifts", [])),
                "range_states": len(events_result.get("eventDetails", {}).get("rangeStates", []))
            }
        }
    except Exception as e:
        logger.error(f"Error detecting events: {e}")
        analysis["analysis"]["events"] = {"error": str(e)}
    
    # 4. Detect Key Levels
    logger.info("Detecting key levels...")
    try:
        key_levels_config = KeyLevelsConfig(
            timeframe=config.timeframe,
            consolidation_distance_pct=config.key_levels_consolidation_distance_pct,
            invalidate_broken_levels=config.key_levels_invalidate_broken_levels,
            respect_bounce_bars=config.key_levels_respect_bounce_bars,
            respect_min_bounce_pct=config.key_levels_respect_min_bounce_pct,
            strength_decay_enabled=config.key_levels_strength_decay_enabled,
            strength_decay_period=config.key_levels_strength_decay_period,
            strength_decay_rate=config.key_levels_strength_decay_rate,
            min_strength_threshold=config.key_levels_min_strength_threshold
        )
        key_levels_result = detect_key_levels(chart_data, key_levels_config)
        
        key_levels = key_levels_result.get("keyLevels", {})
        
        # Find nearest levels to current price
        immediate_resistance = key_levels.get("immediateResistance", [])
        immediate_support = key_levels.get("immediateSupport", [])
        structural_highs = key_levels.get("structuralHigh", [])
        structural_lows = key_levels.get("structuralLow", [])
        
        # Find closest levels
        closest_resistance = min(immediate_resistance, key=lambda x: abs(x.get("price", float('inf')) - current_price), default=None) if immediate_resistance else None
        closest_support = min(immediate_support, key=lambda x: abs(x.get("price", float('inf')) - current_price), default=None) if immediate_support else None
        
        analysis["analysis"]["key_levels"] = {
            "current_price": current_price,
            "nearest_resistance": {
                "price": closest_resistance.get("price") if closest_resistance else None,
                "distance_pct": ((closest_resistance.get("price") - current_price) / current_price * 100) if closest_resistance and current_price else None,
                "strength": closest_resistance.get("strength") if closest_resistance else None,
                "touches": closest_resistance.get("touches") if closest_resistance else None
            },
            "nearest_support": {
                "price": closest_support.get("price") if closest_support else None,
                "distance_pct": ((current_price - closest_support.get("price")) / current_price * 100) if closest_support and current_price else None,
                "strength": closest_support.get("strength") if closest_support else None,
                "touches": closest_support.get("touches") if closest_support else None
            },
            "summary": {
                "immediate_resistance_count": len(immediate_resistance),
                "immediate_support_count": len(immediate_support),
                "structural_highs_count": len(structural_highs),
                "structural_lows_count": len(structural_lows)
            },
            "all_levels": {
                "immediate_resistance": immediate_resistance[:5],  # Top 5
                "immediate_support": immediate_support[:5],  # Top 5
                "structural_highs": structural_highs[:3],  # Top 3
                "structural_lows": structural_lows[:3]  # Top 3
            }
        }
    except Exception as e:
        logger.error(f"Error detecting key levels: {e}")
        analysis["analysis"]["key_levels"] = {"error": str(e)}
    
    # 5. Calculate Momentum
    logger.info("Calculating momentum...")
    try:
        momentum_results = calculate_momentum(
            chart_data,
            lookback=config.momentum_lookback,
            use_swings=False,  # Use candlestick data
            chart_data=chart_data
        )
        
        if momentum_results:
            recent_momentum = momentum_results[-10:] if len(momentum_results) >= 10 else momentum_results
            current_momentum = momentum_results[-1] if momentum_results else None
            
            analysis["analysis"]["momentum"] = {
                "current": {
                    "direction": current_momentum.get("direction") if current_momentum else None,
                    "normalized_momentum": current_momentum.get("normalizedMomentum") if current_momentum else None,
                    "score": current_momentum.get("score") if current_momentum else None
                } if current_momentum else None,
                "recent_trend": {
                    "increasing": len([m for m in recent_momentum if m.get("direction") == "bullish"]),
                    "decreasing": len([m for m in recent_momentum if m.get("direction") == "bearish"]),
                    "neutral": len([m for m in recent_momentum if m.get("direction") == "neutral"])
                },
                "average_score": sum(m.get("score", 0) for m in recent_momentum) / len(recent_momentum) if recent_momentum else 0.0
            }
    except Exception as e:
        logger.error(f"Error calculating momentum: {e}")
        analysis["analysis"]["momentum"] = {"error": str(e)}
    
    # 6. Detect Volatility
    logger.info("Detecting volatility...")
    try:
        volatility_config = VolatilityConfig(
            vol_window=config.volatility_vol_window,
            atr_window=config.volatility_atr_window,
            regime_window=config.volatility_regime_window
        )
        volatility_results = calculate_volatility_analysis(chart_data, volatility_config)
        
        if volatility_results:
            current_vol = volatility_results[-1] if volatility_results else None
            recent_vol = volatility_results[-20:] if len(volatility_results) >= 20 else volatility_results
            
            analysis["analysis"]["volatility"] = {
                "current": {
                    "regime": current_vol.get("volRegime") if current_vol else None,
                    "realized_vol": current_vol.get("realizedVol") if current_vol else None,
                    "atr_pct": current_vol.get("atrPct") if current_vol else None,
                    "vol_ratio": current_vol.get("volRatio") if current_vol else None,
                    "compression": current_vol.get("volCompression") if current_vol else None,
                    "expansion": current_vol.get("volExpansion") if current_vol else None,
                    "breakout": current_vol.get("volatilityBreakout") if current_vol else None
                } if current_vol else None,
                "recent_regime_distribution": {
                    "low_vol": len([v for v in recent_vol if v.get("volRegime") == "LOW_VOL"]),
                    "normal_vol": len([v for v in recent_vol if v.get("volRegime") == "NORMAL_VOL"]),
                    "high_vol": len([v for v in recent_vol if v.get("volRegime") == "HIGH_VOL"])
                },
                "average_vol_ratio": sum(v.get("volRatio", 0) for v in recent_vol) / len(recent_vol) if recent_vol else 0.0
            }
    except Exception as e:
        logger.error(f"Error detecting volatility: {e}")
        analysis["analysis"]["volatility"] = {"error": str(e)}
    
    # 7. Calculate Volume Analysis
    logger.info("Calculating volume analysis...")
    try:
        volume_config = VolumeConfig(
            lookback=config.volume_lookback,
            average_period=config.volume_average_period
        )
        volume_results = calculate_volume_analysis(chart_data, volume_config)
        
        if volume_results:
            current_volume = volume_results[-1] if volume_results else None
            recent_volume = volume_results[-10:] if len(volume_results) >= 10 else volume_results
            
            analysis["analysis"]["volume"] = {
                "current": {
                    "direction": current_volume.get("direction") if current_volume else None,
                    "volume_ratio": current_volume.get("volumeRatio") if current_volume else None,
                    "score": current_volume.get("score") if current_volume else None,
                    "normalized_change": current_volume.get("normalizedVolumeChange") if current_volume else None
                } if current_volume else None,
                "recent_trend": {
                    "increasing": len([v for v in recent_volume if v.get("direction") == "increasing"]),
                    "decreasing": len([v for v in recent_volume if v.get("direction") == "decreasing"]),
                    "neutral": len([v for v in recent_volume if v.get("direction") == "neutral"])
                },
                "average_score": sum(v.get("score", 0) for v in recent_volume) / len(recent_volume) if recent_volume else 0.0,
                "average_volume_ratio": sum(v.get("volumeRatio", 0) for v in recent_volume) / len(recent_volume) if recent_volume else 0.0
            }
    except Exception as e:
        logger.error(f"Error calculating volume: {e}")
        analysis["analysis"]["volume"] = {"error": str(e)}
    
    # 8. Generate AI-Ready Summary with detailed market insights
    analysis["ai_summary"] = generate_ai_summary(analysis["analysis"])
    analysis["detailed_insights"] = generate_detailed_market_insights(analysis["analysis"], chart_data, current_index, current_price)
    
    return analysis


def generate_ai_summary(analysis: Dict[str, Any]) -> Dict[str, Any]:
    """
    Generate AI-ready summary from aggregated analysis
    
    Args:
        analysis: Dictionary with all analysis results
    
    Returns:
        Dictionary with AI-ready summary
    """
    summary = {
        "market_context": {},
        "key_signals": [],
        "risk_assessment": {},
        "trading_opportunities": []
    }
    
    # Market Context
    phases = analysis.get("phases", {})
    current_phase = phases.get("current", {})
    phase_type = current_phase.get("type", "unknown") if current_phase else "unknown"
    
    summary["market_context"] = {
        "current_phase": phase_type.lower(),
        "phase_confidence": current_phase.get("confidence") if current_phase else None,
        "trend": "bullish" if phase_type.lower() in ["uptrend", "pre-uptrend"] else "bearish" if phase_type.lower() in ["downtrend", "pre-downtrend"] else "neutral",
        "volatility_regime": analysis.get("volatility", {}).get("current", {}).get("regime", "unknown"),
        "momentum_direction": analysis.get("momentum", {}).get("current", {}).get("direction", "unknown"),
        "volume_direction": analysis.get("volume", {}).get("current", {}).get("direction", "unknown")
    }
    
    # Key Signals
    events = analysis.get("events", {})
    if events.get("has_structure_break"):
        summary["key_signals"].append({
            "type": "structure_break",
            "priority": "high",
            "description": "Market structure has broken, indicating potential trend change"
        })
    
    if events.get("has_range_break_attempt"):
        summary["key_signals"].append({
            "type": "range_break",
            "priority": "medium",
            "description": "Price attempting to break out of consolidation range"
        })
    
    if events.get("has_momentum_shift"):
        summary["key_signals"].append({
            "type": "momentum_shift",
            "priority": "medium",
            "description": "Momentum direction has shifted"
        })
    
    volatility = analysis.get("volatility", {})
    vol_current = volatility.get("current", {})
    if vol_current.get("breakout"):
        summary["key_signals"].append({
            "type": "volatility_breakout",
            "priority": "high",
            "description": "Volatility expanding after compression - potential strong move"
        })
    
    # Risk Assessment
    key_levels = analysis.get("key_levels", {})
    nearest_resistance = key_levels.get("nearest_resistance", {})
    nearest_support = key_levels.get("nearest_support", {})
    
    summary["risk_assessment"] = {
        "nearest_resistance_distance": nearest_resistance.get("distance_pct"),
        "nearest_support_distance": nearest_support.get("distance_pct"),
        "volatility_level": vol_current.get("regime", "unknown"),
        "current_phase_risk": "low" if phase_type.lower() in ["uptrend", "downtrend"] else "medium" if phase_type.lower() in ["pre-uptrend", "pre-downtrend"] else "high"
    }
    
    # Trading Opportunities
    if events.get("recent_events", {}).get("structure_breaks"):
        for event in events["recent_events"]["structure_breaks"]:
            if event.get("confidence", 0) > 0.7:
                summary["trading_opportunities"].append({
                    "type": "structure_break",
                    "subtype": event.get("subtype"),
                    "confidence": event.get("confidence"),
                    "intent": event.get("intent"),
                    "summary": event.get("summary")
                })
    
    if events.get("recent_events", {}).get("range_break_attempts"):
        for event in events["recent_events"]["range_break_attempts"]:
            if event.get("break_type") == "acceptance" and event.get("confidence", 0) > 0.6:
                summary["trading_opportunities"].append({
                    "type": "range_break",
                    "subtype": event.get("subtype"),
                    "confidence": event.get("confidence"),
                    "intent": event.get("intent"),
                    "summary": event.get("summary")
                })
    
    return summary


def generate_detailed_market_insights(
    analysis: Dict[str, Any],
    chart_data: Dict[str, Any],
    current_index: int,
    current_price: float
) -> Dict[str, Any]:
    """
    Generate detailed market insights with price context about what the market is doing
    
    Args:
        analysis: Dictionary with all analysis results
        chart_data: Chart data with OHLC arrays
        current_index: Current bar index
        current_price: Current price
    
    Returns:
        Dictionary with detailed market insights including price movements, structure, and narrative
    """
    insights = {
        "market_narrative": "",
        "price_movement": {},
        "market_structure": {},
        "price_context": {},
        "detection_zones": []
    }
    
    closes = chart_data.get("close", [])
    highs = chart_data.get("high", [])
    lows = chart_data.get("low", [])
    
    # Price Movement Analysis
    price_change_1h = 0.0
    price_change_5h = 0.0
    price_change_24h = 0.0
    
    if current_index >= 1 and len(closes) > 1:
        price_change_1h = ((current_price - closes[current_index - 1]) / closes[current_index - 1] * 100) if closes[current_index - 1] > 0 else 0.0
    
    if current_index >= 5 and len(closes) > 5:
        price_change_5h = ((current_price - closes[current_index - 5]) / closes[current_index - 5] * 100) if closes[current_index - 5] > 0 else 0.0
    
    if current_index >= 24 and len(closes) > 24:
        price_change_24h = ((current_price - closes[current_index - 24]) / closes[current_index - 24] * 100) if closes[current_index - 24] > 0 else 0.0
    
    # Recent price range
    recent_high = max(highs[max(0, current_index - 20):current_index + 1]) if len(highs) > 0 else current_price
    recent_low = min(lows[max(0, current_index - 20):current_index + 1]) if len(lows) > 0 else current_price
    
    insights["price_movement"] = {
        "current_price": current_price,
        "recent_high": recent_high,
        "recent_low": recent_low,
        "price_range_pct": ((recent_high - recent_low) / recent_low * 100) if recent_low > 0 else 0.0,
        "change_1h_pct": price_change_1h,
        "change_5h_pct": price_change_5h,
        "change_24h_pct": price_change_24h,
        "position_in_range": ((current_price - recent_low) / (recent_high - recent_low) * 100) if (recent_high - recent_low) > 0 else 50.0
    }
    
    # Market Structure Analysis
    swings = analysis.get("swings", {})
    swing_summary = swings.get("summary", {})
    
    recent_swings = swings.get("recent", [])
    recent_macro_highs = [s for s in recent_swings if s.get("type") == "high" and s.get("swingType") == "macro"]
    recent_macro_lows = [s for s in recent_swings if s.get("type") == "low" and s.get("swingType") == "macro"]
    
    # Analyze swing progression
    swing_structure = "neutral"
    if len(recent_macro_highs) >= 2 and len(recent_macro_lows) >= 2:
        # Check for Higher Highs and Higher Lows (bullish) or Lower Highs and Lower Lows (bearish)
        highs_sorted = sorted(recent_macro_highs, key=lambda x: x.get("index", 0))
        lows_sorted = sorted(recent_macro_lows, key=lambda x: x.get("index", 0))
        
        if len(highs_sorted) >= 2 and len(lows_sorted) >= 2:
            recent_high_price = highs_sorted[-1].get("price", 0)
            prev_high_price = highs_sorted[-2].get("price", 0)
            recent_low_price = lows_sorted[-1].get("price", 0)
            prev_low_price = lows_sorted[-2].get("price", 0)
            
            if recent_high_price > prev_high_price and recent_low_price > prev_low_price:
                swing_structure = "bullish"  # Higher Highs + Higher Lows
            elif recent_high_price < prev_high_price and recent_low_price < prev_low_price:
                swing_structure = "bearish"  # Lower Highs + Lower Lows
    
    insights["market_structure"] = {
        "swing_structure": swing_structure,
        "recent_bos_count": swing_summary.get("recent_bos", 0),
        "recent_choch_count": swing_summary.get("recent_choch", 0),
        "macro_highs_count": swing_summary.get("macro_highs", 0),
        "macro_lows_count": swing_summary.get("macro_lows", 0),
        "structure_break_imminent": swing_summary.get("recent_bos", 0) > 0 or swing_summary.get("recent_choch", 0) > 0
    }
    
    # Price Context - Where price is relative to key levels and phases
    phases = analysis.get("phases", {})
    current_phase = phases.get("current", {})
    key_levels = analysis.get("key_levels", {})
    nearest_resistance = key_levels.get("nearest_resistance", {})
    nearest_support = key_levels.get("nearest_support", {})
    
    phase_high = current_phase.get("high", 0) if current_phase else 0
    phase_low = current_phase.get("low", 0) if current_phase else 0
    phase_start_price = current_phase.get("startPrice", 0) if current_phase else 0
    phase_end_price = current_phase.get("endPrice", 0) if current_phase else 0
    
    insights["price_context"] = {
        "current_price": current_price,
        "in_phase_range": (phase_low <= current_price <= phase_high) if (phase_low > 0 and phase_high > 0) else None,
        "phase_price_range": {
            "high": phase_high,
            "low": phase_low,
            "start": phase_start_price,
            "end": phase_end_price
        },
        "distance_to_resistance_pct": nearest_resistance.get("distance_pct"),
        "distance_to_support_pct": nearest_support.get("distance_pct"),
        "nearest_resistance_price": nearest_resistance.get("price"),
        "nearest_support_price": nearest_support.get("price")
    }
    
    # Detection Zones - All price points where detections occurred
    detection_zones = []
    
    # Swing detection zones
    for swing in recent_swings:
        detection_zones.append({
            "type": "swing",
            "subtype": swing.get("type", "unknown"),
            "swing_type": swing.get("swingType", "unknown"),
            "price": swing.get("price"),
            "index": swing.get("index"),
            "timestamp": swing.get("timestamp"),
            "structure": swing.get("structure"),
            "is_bos": swing.get("bos", False),
            "is_choch": swing.get("choch", False)
        })
    
    # Phase detection zones
    recent_phases = phases.get("recent", [])
    for phase in recent_phases:
        detection_zones.append({
            "type": "phase",
            "subtype": phase.get("type", "unknown"),
            "price_range": {
                "high": phase.get("high", 0),
                "low": phase.get("low", 0),
                "start": phase.get("startPrice", 0),
                "end": phase.get("endPrice", 0)
            },
            "start_index": phase.get("startIndex"),
            "end_index": phase.get("endIndex"),
            "confidence": phase.get("confidence")
        })
    
    # Event detection zones
    events = analysis.get("events", {})
    recent_events = events.get("recent_events", {})
    for event_type, event_list in recent_events.items():
        for event in event_list:
            # Events already have price in their metadata, but we'll add it explicitly
            detection_zones.append({
                "type": "event",
                "event_type": event_type,
                "subtype": event.get("subtype"),
                "price": event.get("price"),  # May need to get from original event
                "bars_ago": event.get("bars_ago"),
                "confidence": event.get("confidence"),
                "summary": event.get("summary")
            })
    
    insights["detection_zones"] = detection_zones
    
    # Market Narrative - Plain language description of what's happening
    narrative_parts = []
    
    # Price movement narrative
    if abs(price_change_1h) > 0.5:
        direction = "up" if price_change_1h > 0 else "down"
        narrative_parts.append(f"Price is moving {direction} {abs(price_change_1h):.2f}% in the last hour")
    
    # Phase narrative
    if current_phase:
        phase_type = current_phase.get("type", "unknown")
        phase_confidence = current_phase.get("confidence", 0)
        narrative_parts.append(f"Market is in {phase_type} phase (confidence: {phase_confidence:.0%})")
        
        if phase_high > 0 and phase_low > 0:
            narrative_parts.append(f"Phase price range: {phase_low:.2f} - {phase_high:.2f}")
    
    # Structure narrative
    if swing_structure != "neutral":
        narrative_parts.append(f"Market structure is {swing_structure} (Higher/Lower Highs and Lows)")
    
    # Key levels narrative
    if nearest_resistance.get("price") and nearest_support.get("price"):
        narrative_parts.append(f"Price is between support at {nearest_support.get('price'):.2f} and resistance at {nearest_resistance.get('price'):.2f}")
    
    # Events narrative
    if events.get("has_structure_break"):
        narrative_parts.append("Market structure has broken - potential trend change")
    if events.get("has_range_break_attempt"):
        narrative_parts.append("Price is attempting to break out of consolidation")
    
    insights["market_narrative"] = ". ".join(narrative_parts) if narrative_parts else "Market is in a neutral state with no significant movements detected."
    
    return insights


def print_market_analysis(analysis: Dict[str, Any], format: str = "detailed"):
    """
    Print market analysis to console in a readable format
    
    Args:
        analysis: Market analysis dictionary
        format: Output format ("detailed", "summary", "json")
    """
    if format == "json":
        print(json.dumps(analysis, indent=2, default=str))
        return
    
    print("\n" + "="*80)
    print("MARKET ANALYSIS REPORT")
    print("="*80)
    print(f"Timestamp: {analysis.get('timestamp')}")
    print(f"Current Price: {analysis.get('currentPrice')}")
    print(f"Timeframe: {analysis.get('timeframe')}")
    print(f"Current Index: {analysis.get('currentIndex')}")
    print("\n" + "-"*80)
    
    # AI Summary
    ai_summary = analysis.get("ai_summary", {})
    market_context = ai_summary.get("market_context", {})
    
    print("\n📊 MARKET CONTEXT")
    print("-"*80)
    print(f"Current Phase: {market_context.get('current_phase', 'unknown').upper()}")
    print(f"Trend: {market_context.get('trend', 'unknown').upper()}")
    print(f"Volatility Regime: {market_context.get('volatility_regime', 'unknown')}")
    print(f"Momentum: {market_context.get('momentum_direction', 'unknown').upper()}")
    print(f"Volume: {market_context.get('volume_direction', 'unknown').upper()}")
    
    # Key Signals
    key_signals = ai_summary.get("key_signals", [])
    if key_signals:
        print("\n🚨 KEY SIGNALS")
        print("-"*80)
        for signal in key_signals:
            priority_icon = "🔴" if signal.get("priority") == "high" else "🟡" if signal.get("priority") == "medium" else "🟢"
            print(f"{priority_icon} [{signal.get('priority', 'unknown').upper()}] {signal.get('type', 'unknown')}: {signal.get('description', '')}")
    
    # Risk Assessment
    risk = ai_summary.get("risk_assessment", {})
    print("\n⚠️  RISK ASSESSMENT")
    print("-"*80)
    print(f"Nearest Resistance: {risk.get('nearest_resistance_distance', 0):.2f}% away")
    print(f"Nearest Support: {risk.get('nearest_support_distance', 0):.2f}% away")
    print(f"Volatility Level: {risk.get('volatility_level', 'unknown')}")
    print(f"Phase Risk: {risk.get('current_phase_risk', 'unknown').upper()}")
    
    # Trading Opportunities
    opportunities = ai_summary.get("trading_opportunities", [])
    if opportunities:
        print("\n💡 TRADING OPPORTUNITIES")
        print("-"*80)
        for opp in opportunities:
            print(f"• {opp.get('type', 'unknown').upper()} ({opp.get('subtype', 'unknown')})")
            print(f"  Confidence: {opp.get('confidence', 0):.2%}")
            print(f"  Intent: {opp.get('intent', 'unknown')}")
            print(f"  Summary: {opp.get('summary', 'N/A')}")
            print()
    
    # Detailed Market Insights
    detailed_insights = analysis.get("detailed_insights", {})
    if detailed_insights and format == "detailed":
        print("\n" + "="*80)
        print("DETAILED MARKET INSIGHTS")
        print("="*80)
        
        # Market Narrative
        narrative = detailed_insights.get("market_narrative", "")
        if narrative:
            print("\n📖 MARKET NARRATIVE")
            print("-"*80)
            print(narrative)
        
        # Price Movement
        price_movement = detailed_insights.get("price_movement", {})
        if price_movement:
            print("\n💰 PRICE MOVEMENT")
            print("-"*80)
            print(f"Current Price: {price_movement.get('current_price', 0):.2f}")
            print(f"Recent High: {price_movement.get('recent_high', 0):.2f}")
            print(f"Recent Low: {price_movement.get('recent_low', 0):.2f}")
            print(f"Price Range: {price_movement.get('price_range_pct', 0):.2f}%")
            print(f"Position in Range: {price_movement.get('position_in_range', 0):.1f}%")
            print(f"1h Change: {price_movement.get('change_1h_pct', 0):+.2f}%")
            print(f"5h Change: {price_movement.get('change_5h_pct', 0):+.2f}%")
            print(f"24h Change: {price_movement.get('change_24h_pct', 0):+.2f}%")
        
        # Market Structure
        market_structure = detailed_insights.get("market_structure", {})
        if market_structure:
            print("\n🏗️  MARKET STRUCTURE")
            print("-"*80)
            print(f"Swing Structure: {market_structure.get('swing_structure', 'unknown').upper()}")
            print(f"Recent BOS: {market_structure.get('recent_bos_count', 0)}")
            print(f"Recent CHOCH: {market_structure.get('recent_choch_count', 0)}")
            print(f"Structure Break Imminent: {market_structure.get('structure_break_imminent', False)}")
        
        # Price Context
        price_context = detailed_insights.get("price_context", {})
        if price_context:
            print("\n📍 PRICE CONTEXT")
            print("-"*80)
            print(f"In Phase Range: {price_context.get('in_phase_range', 'unknown')}")
            phase_range = price_context.get("phase_price_range", {})
            if phase_range:
                print(f"Phase Range: {phase_range.get('low', 0):.2f} - {phase_range.get('high', 0):.2f}")
                print(f"Phase Start: {phase_range.get('start', 0):.2f}")
                print(f"Phase End: {phase_range.get('end', 0):.2f}")
            print(f"Distance to Resistance: {price_context.get('distance_to_resistance_pct', 0):.2f}%")
            print(f"Distance to Support: {price_context.get('distance_to_support_pct', 0):.2f}%")
        
        # Detection Zones Summary
        detection_zones = detailed_insights.get("detection_zones", [])
        if detection_zones:
            print("\n🎯 DETECTION ZONES")
            print("-"*80)
            print(f"Total Detection Points: {len(detection_zones)}")
            swing_zones = [z for z in detection_zones if z.get("type") == "swing"]
            phase_zones = [z for z in detection_zones if z.get("type") == "phase"]
            event_zones = [z for z in detection_zones if z.get("type") == "event"]
            print(f"  - Swings: {len(swing_zones)}")
            print(f"  - Phases: {len(phase_zones)}")
            print(f"  - Events: {len(event_zones)}")
            
            # Show recent swing prices
            if swing_zones:
                print("\n  Recent Swing Points:")
                for swing in swing_zones[-5:]:  # Last 5 swings
                    swing_type = swing.get("subtype", "unknown")
                    price = swing.get("price", 0)
                    structure = swing.get("structure", "")
                    bos = " [BOS]" if swing.get("is_bos") else ""
                    choch = " [CHOCH]" if swing.get("is_choch") else ""
                    print(f"    {swing_type.upper()} at {price:.2f} {structure}{bos}{choch}")
    
    if format == "detailed":
        # Detailed breakdown
        print("\n" + "="*80)
        print("DETAILED BREAKDOWN")
        print("="*80)
        
        # Events
        events = analysis.get("analysis", {}).get("events", {})
        if events and "error" not in events:
            print("\n📈 EVENTS")
            print("-"*80)
            print(f"Structure Breaks: {events.get('all_events_count', {}).get('structure_breaks', 0)}")
            print(f"Range Break Attempts: {events.get('all_events_count', {}).get('range_break_attempts', 0)}")
            print(f"Momentum Shifts: {events.get('all_events_count', {}).get('momentum_shifts', 0)}")
            print(f"Range States: {events.get('all_events_count', {}).get('range_states', 0)}")
        
        # Key Levels
        key_levels = analysis.get("analysis", {}).get("key_levels", {})
        if key_levels and "error" not in key_levels:
            print("\n🎯 KEY LEVELS")
            print("-"*80)
            summary = key_levels.get("summary", {})
            print(f"Immediate Resistance: {summary.get('immediate_resistance_count', 0)}")
            print(f"Immediate Support: {summary.get('immediate_support_count', 0)}")
            print(f"Structural Highs: {summary.get('structural_highs_count', 0)}")
            print(f"Structural Lows: {summary.get('structural_lows_count', 0)}")
        
        # Momentum
        momentum = analysis.get("analysis", {}).get("momentum", {})
        if momentum and "error" not in momentum:
            print("\n⚡ MOMENTUM")
            print("-"*80)
            current = momentum.get("current", {})
            if current:
                print(f"Direction: {current.get('direction', 'unknown').upper()}")
                print(f"Normalized Momentum: {current.get('normalized_momentum', 0):.4f}")
                print(f"Score: {current.get('score', 0):.2%}")
        
        # Volatility
        volatility = analysis.get("analysis", {}).get("volatility", {})
        if volatility and "error" not in volatility:
            print("\n📉 VOLATILITY")
            print("-"*80)
            current = volatility.get("current", {})
            if current:
                print(f"Regime: {current.get('regime', 'unknown')}")
                print(f"ATR %: {current.get('atr_pct', 0):.4f}")
                print(f"Vol Ratio: {current.get('vol_ratio', 0):.2f}")
                print(f"Compression: {current.get('compression', False)}")
                print(f"Expansion: {current.get('expansion', False)}")
                print(f"Breakout: {current.get('breakout', False)}")
        
        # Volume
        volume = analysis.get("analysis", {}).get("volume", {})
        if volume and "error" not in volume:
            print("\n📊 VOLUME")
            print("-"*80)
            current = volume.get("current", {})
            if current:
                print(f"Direction: {current.get('direction', 'unknown').upper()}")
                print(f"Volume Ratio: {current.get('volume_ratio', 0):.2f}")
                print(f"Score: {current.get('score', 0):.2%}")
    
    print("\n" + "="*80 + "\n")


if __name__ == "__main__":
    # Example usage
    import sys
    
    # This would typically be called from an API endpoint
    # For now, this is a placeholder
    print("Market Analysis Aggregator")
    print("This module should be called from the API or test script with chart data")

