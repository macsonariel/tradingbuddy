"""Price Action Narrative Printer - Console output for price action analysis.

Provides formatted console output with price action specific terminology.
"""
from typing import Optional

from backend.chart.engines.price_action_engine.engine.schemas import MarketSnapshot


def print_narrative(snapshot: MarketSnapshot) -> None:
    """Print a formatted price action narrative."""
    print()
    print("=" * 70)
    print(f"{'📈 PRICE ACTION ANALYSIS':^70}")
    print("=" * 70)
    
    # Chart Info
    print(f"\n{'📊 CHART INFO':-^70}")
    print(f"  Symbol:        {snapshot.symbol}")
    print(f"  Timeframe:     {snapshot.timeframe}")
    print(f"  Current Price: {snapshot.current_price:,.2f}")
    
    # Market Context
    print(f"\n{'🎯 MARKET CONTEXT':-^70}")
    print(f"  Value Zone:     {snapshot.value_zone or 'N/A'}")
    print(f"  Volatility:     {snapshot.volatility_state or 'N/A'}")
    print(f"  In Range:       {'Yes' if snapshot.in_range else 'No'}")
    
    # Swing Structure
    print(f"\n{'🔄 SWING STRUCTURE':-^70}")
    highs = [s for s in snapshot.swings if s.kind == "high"]
    lows = [s for s in snapshot.swings if s.kind == "low"]
    ext_h = [s for s in highs if s.degree == "external"]
    ext_l = [s for s in lows if s.degree == "external"]
    
    print(f"  Total Swings: {len(snapshot.swings)}")
    print(f"  Highs: {len(highs)} (External: {len(ext_h)})")
    print(f"  Lows:  {len(lows)} (External: {len(ext_l)})")
    
    if snapshot.swings:
        print("\n  All Swings:")
        for i, s in enumerate(snapshot.swings):
            deg = "EXT" if s.degree == "external" else "int"
            kind = "⬆️ HIGH" if s.kind == "high" else "⬇️ LOW "
            label = f"[{s.label}]" if s.label else ""
            print(f"    {i+1:2}. [{deg}] {kind} @ {s.price:>12,.2f} {label}")
    
    # Structure Breaks
    print(f"\n{'📐 STRUCTURE BREAKS':-^70}")
    print(f"  Total: {len(snapshot.structure_breaks)}")
    
    if snapshot.structure_breaks:
        bos_up = sum(1 for sb in snapshot.structure_breaks if sb.direction == "up")
        bos_down = sum(1 for sb in snapshot.structure_breaks if sb.direction == "down")
        print(f"  Bullish: {bos_up} | Bearish: {bos_down}")
        
        print("\n  All Breaks:")
        for sb in snapshot.structure_breaks:
            dir_emoji = "🟢 BULLISH" if sb.direction == "up" else "🔴 BEARISH"
            print(f"    {dir_emoji} BOS @ {sb.break_price:,.2f}")
    
    # Protected Levels
    print(f"\n{'🛡️ PROTECTED LEVELS':-^70}")
    active = [l for l in snapshot.protected_levels if not l.broken]
    broken = [l for l in snapshot.protected_levels if l.broken]
    print(f"  Active: {len(active)} | Broken: {len(broken)}")
    
    if snapshot.protected_levels:
        print("\n  All Protected Levels:")
        for pl in snapshot.protected_levels:
            status = "✅ ACTIVE" if not pl.broken else "❌ BROKEN"
            kind = "HIGH" if pl.kind == "high" else "LOW "
            print(f"    {kind} @ {pl.price:>12,.2f} {status}")
    
    # Fair Value Gaps
    print(f"\n{'📊 FAIR VALUE GAPS':-^70}")
    print(f"  Total: {len(snapshot.fair_value_gaps)}")
    
    unfilled = [g for g in snapshot.fair_value_gaps if not g.filled]
    filled = [g for g in snapshot.fair_value_gaps if g.filled]
    print(f"  Unfilled: {len(unfilled)} | Filled: {len(filled)}")
    
    if snapshot.fair_value_gaps:
        print("\n  All FVGs:")
        for fvg in snapshot.fair_value_gaps:
            status = "🔓 UNFILLED" if not fvg.filled else "🔒 FILLED"
            dir_emoji = "🟢" if fvg.direction == "bullish" else "🔴"
            size = fvg.high - fvg.low
            print(f"    {dir_emoji} {fvg.direction.upper():8} {fvg.low:>10,.2f} - {fvg.high:>10,.2f} (size: {size:,.2f}) {status}")
    
    # Liquidity Pools
    print(f"\n{'💧 LIQUIDITY POOLS':-^70}")
    print(f"  Total: {len(snapshot.liquidity_pools)}")
    print(f"  Recent Sweeps: {len(snapshot.recent_sweeps)}")
    
    if snapshot.liquidity_pools:
        print("\n  All Pools:")
        for lp in snapshot.liquidity_pools:
            status = "🔥 SWEPT" if lp.swept else "🎯 ACTIVE"
            liq_type = "BSL ↑" if lp.liquidity_type == "buy_side" else "SSL ↓"
            print(f"    {liq_type} @ {lp.price:>12,.2f} {status}")
    
    # Ranges
    print(f"\n{'📏 RANGES':-^70}")
    print(f"  Detected Ranges: {len(snapshot.ranges)}")
    
    if snapshot.active_range:
        r = snapshot.active_range
        print(f"\n  Active Range:")
        print(f"    High:        {r.high:,.2f}")
        print(f"    Low:         {r.low:,.2f}")
        print(f"    Equilibrium: {r.equilibrium:,.2f}")
        print(f"    Size:        {r.high - r.low:,.2f}")
    
    print()
    print("=" * 70)


async def print_price_action(
    symbol: str = "BTCUSDT",
    timeframe: str = "1h",
    periods: int = 100
) -> MarketSnapshot:
    """Fetch data and print price action analysis.
    
    Usage:
        import asyncio
        from backend.chart.engines.price_action_engine.printer import print_price_action
        asyncio.run(print_price_action("BTCUSDT", "1h", 100))
    """
    from backend.chart.engines.price_action_engine.engine.data.loaders.binance_adapter import fetch_and_convert
    from backend.chart.engines.price_action_engine.engine.orchestration import PriceActionAnalyzer
    
    candles = await fetch_and_convert(symbol, timeframe, periods)
    analyzer = PriceActionAnalyzer(symbol)
    is_htf = timeframe in ["4h", "1d", "1w", "1M"]
    snapshot = analyzer.analyze_timeframe(candles, timeframe, is_htf=is_htf)
    print_narrative(snapshot)
    return snapshot
