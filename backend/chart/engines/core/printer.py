"""Core Narrative Printer - Console output for core analysis.

Provides formatted console output for the core pipeline results.
"""
from typing import List, Optional
from dataclasses import asdict

from backend.chart.engines.core.schemas import MarketSnapshot


def print_snapshot(snapshot: MarketSnapshot) -> None:
    """Print a formatted narrative of the market snapshot."""
    print()
    print("=" * 70)
    print(f"{'📊 CORE MARKET STRUCTURE':^70}")
    print("=" * 70)
    
    # Chart Info
    print(f"\n{'📈 CHART INFO':-^70}")
    print(f"  Symbol:        {snapshot.symbol}")
    print(f"  Timeframe:     {snapshot.timeframe}")
    print(f"  Current Price: {snapshot.current_price:,.2f}")
    print(f"  Bias:          {_bias_emoji(snapshot.bias)} {snapshot.bias.upper()}")
    
    # Structural Box
    print(f"\n{'📦 STRUCTURAL BOX':-^70}")
    if snapshot.external_high:
        print(f"  External High: {snapshot.external_high.price:,.2f}")
    else:
        print(f"  External High: Not detected")
    if snapshot.external_low:
        print(f"  External Low:  {snapshot.external_low.price:,.2f}")
    else:
        print(f"  External Low:  Not detected")
    
    # Swings Summary
    print(f"\n{'🔄 SWING STRUCTURE':-^70}")
    ext_count = len(snapshot.external_swings)
    int_count = len(snapshot.internal_swings)
    print(f"  Total: {len(snapshot.swings)} | External: {ext_count} | Internal: {int_count}")
    
    if snapshot.swings:
        print("\n  Recent Swings:")
        for s in snapshot.swings[-8:]:
            deg = "EXT" if s.degree == "external" else "int"
            kind = "⬆️ H" if s.kind == "high" else "⬇️ L"
            label = s.label or ""
            print(f"    [{deg}] {kind} @ {s.price:>12,.2f} {label}")
    
    # Structure Events
    print(f"\n{'📐 STRUCTURE EVENTS':-^70}")
    print(f"  Structure Breaks: {len(snapshot.structure_breaks)}")
    print(f"  Character Changes: {len(snapshot.character_changes)}")
    
    if snapshot.structure_breaks:
        print("\n  Recent Breaks:")
        for sb in snapshot.structure_breaks[-5:]:
            dir_emoji = "🟢" if sb.direction == "up" else "🔴"
            print(f"    {dir_emoji} {sb.type} @ {sb.break_price:,.2f}")
    
    if snapshot.character_changes:
        print("\n  Character Changes:")
        for cc in snapshot.character_changes[-3:]:
            dir_emoji = "🟢" if cc.direction == "up" else "🔴"
            print(f"    {dir_emoji} CHoCH @ {cc.break_price:,.2f}")
    
    # Legs
    print(f"\n{'🦵 LEGS':-^70}")
    print(f"  Total Legs: {len(snapshot.legs)}")
    impulse = sum(1 for l in snapshot.legs if l.leg_type == "impulse")
    corrective = sum(1 for l in snapshot.legs if l.leg_type == "corrective")
    print(f"  Impulse: {impulse} | Corrective: {corrective}")
    
    # Protected Levels
    print(f"\n{'🛡️ PROTECTED LEVELS':-^70}")
    active = [l for l in snapshot.protected_levels if not l.broken]
    broken = [l for l in snapshot.protected_levels if l.broken]
    print(f"  Active: {len(active)} | Broken: {len(broken)}")
    
    if active:
        print("\n  Active Levels:")
        for pl in active[-5:]:
            kind = "↑" if pl.kind == "high" else "↓"
            print(f"    {kind} @ {pl.price:,.2f}")
    
    # Liquidity
    print(f"\n{'💧 LIQUIDITY':-^70}")
    print(f"  Pools: {len(snapshot.liquidity_pools)}")
    print(f"  Recent Sweeps: {len(snapshot.recent_sweeps)}")
    
    # FVGs
    print(f"\n{'📊 FAIR VALUE GAPS':-^70}")
    unfilled = [g for g in snapshot.fair_value_gaps if not g.filled]
    filled = [g for g in snapshot.fair_value_gaps if g.filled]
    print(f"  Unfilled: {len(unfilled)} | Filled: {len(filled)}")
    
    if unfilled:
        print("\n  Unfilled Gaps:")
        for fvg in unfilled[-3:]:
            dir_emoji = "🟢" if fvg.direction == "bullish" else "🔴"
            print(f"    {dir_emoji} {fvg.direction.upper()} {fvg.low:,.2f} - {fvg.high:,.2f}")
    
    # Ranges
    print(f"\n{'📏 RANGES':-^70}")
    print(f"  Detected Ranges: {len(snapshot.ranges)}")
    
    print()
    print("=" * 70)


def _bias_emoji(bias: str) -> str:
    """Get emoji for bias."""
    if bias == "bullish":
        return "🟢"
    elif bias == "bearish":
        return "🔴"
    return "⚪"


async def print_core_analysis(
    symbol: str = "BTCUSDT",
    timeframe: str = "1h",
    periods: int = 100
) -> MarketSnapshot:
    """Fetch data and print core analysis.
    
    Usage:
        import asyncio
        from backend.chart.engines.core.printer import print_core_analysis
        asyncio.run(print_core_analysis("BTCUSDT", "1h", 100))
    """
    from backend.chart.engines.price_action_engine.engine.data.loaders.binance_adapter import fetch_and_convert
    from backend.chart.engines.core import run_pipeline
    
    candles = await fetch_and_convert(symbol, timeframe, periods)
    snapshot = run_pipeline(candles, symbol, timeframe)
    print_snapshot(snapshot)
    return snapshot
