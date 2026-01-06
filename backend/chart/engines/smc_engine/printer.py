"""SMC Narrative Printer - Console output for SMC analysis.

Provides formatted console output with SMC-specific terminology:
- Order Blocks (Demand/Supply)
- Breaker Blocks
- Mitigation Blocks
- Inducement
- Kill Zones
- OTE (Optimal Trade Entry) Zones
"""
from typing import Optional

from backend.chart.engines.smc_engine.engine.schemas import SMCSnapshot


def print_smc_narrative(snapshot: SMCSnapshot) -> None:
    """Print a formatted SMC narrative."""
    print()
    print("=" * 70)
    print(f"{'🔷 SMC ANALYSIS':^70}")
    print("=" * 70)
    
    # Chart Info
    print(f"\n{'📊 CHART INFO':-^70}")
    print(f"  Symbol:        {snapshot.symbol}")
    print(f"  Timeframe:     {snapshot.timeframe}")
    print(f"  Current Price: {snapshot.current_price:,.2f}")
    
    # Kill Zones
    print(f"\n{'⏰ KILL ZONES':-^70}")
    if snapshot.active_kill_zone:
        kz = snapshot.active_kill_zone
        print(f"  🔥 ACTIVE: {kz.name}")
        print(f"     Session: {kz.session}")
        print(f"     High Probability Window Active!")
    else:
        print(f"  ⚪ No active kill zone")
    print(f"  Total Kill Zones Today: {len(snapshot.kill_zones)}")
    
    # Order Blocks
    print(f"\n{'📦 ORDER BLOCKS':-^70}")
    bullish = snapshot.bullish_obs
    bearish = snapshot.bearish_obs
    fresh = snapshot.fresh_order_blocks
    print(f"  Total: {len(snapshot.order_blocks)} | Bullish: {len(bullish)} | Bearish: {len(bearish)}")
    print(f"  Fresh (Unmitigated): {len(fresh)}")
    
    if snapshot.order_blocks:
        print("\n  All Order Blocks:")
        for ob in snapshot.order_blocks:
            dir_emoji = "🟢 DEMAND" if ob.direction == "bullish" else "🔴 SUPPLY"
            status = "💎 FRESH" if not ob.mitigated else "✅ MITIGATED"
            print(f"    {dir_emoji} {ob.high:>10,.2f} - {ob.low:>10,.2f} {status}")
    
    # Breaker Blocks
    print(f"\n{'⚡ BREAKER BLOCKS':-^70}")
    print(f"  Total: {len(snapshot.breaker_blocks)}")
    
    if snapshot.breaker_blocks:
        print("\n  All Breaker Blocks:")
        for bb in snapshot.breaker_blocks:
            dir_emoji = "🟢 BULLISH" if bb.direction == "bullish" else "🔴 BEARISH"
            print(f"    {dir_emoji} {bb.high:>10,.2f} - {bb.low:>10,.2f}")
    
    # Mitigation Blocks
    print(f"\n{'🛡️ MITIGATION BLOCKS':-^70}")
    print(f"  Total: {len(snapshot.mitigation_blocks)}")
    
    if snapshot.mitigation_blocks:
        print("\n  All Mitigation Blocks:")
        for mb in snapshot.mitigation_blocks:
            print(f"    @ {mb.price:>12,.2f}")
    
    # Inducement
    print(f"\n{'🎣 INDUCEMENT':-^70}")
    print(f"  Total: {len(snapshot.inducements)}")
    print(f"  Active: {len(snapshot.active_inducements)}")
    
    if snapshot.active_inducements:
        print("\n  Active Inducement Levels:")
        for ind in snapshot.active_inducements:
            kind = "↑" if ind.kind == "high" else "↓"
            print(f"    {kind} @ {ind.price:>12,.2f} (Liquidity Trap)")
    
    # OTE Zones
    print(f"\n{'🎯 OTE ZONES (Optimal Trade Entry)':-^70}")
    print(f"  Total: {len(snapshot.ote_zones)}")
    
    if snapshot.active_ote:
        ote = snapshot.active_ote
        print(f"\n  🔥 ACTIVE OTE:")
        print(f"     Direction: {'🟢 BULLISH' if ote.direction == 'bullish' else '🔴 BEARISH'}")
        print(f"     0.618 Level: {ote.fib_618:,.2f}")
        print(f"     0.705 Level: {ote.fib_705:,.2f}")
        print(f"     0.786 Level: {ote.fib_786:,.2f}")
        print(f"     Zone: {ote.low:,.2f} - {ote.high:,.2f}")
    
    if snapshot.ote_zones and not snapshot.active_ote:
        print("\n  All OTE Zones:")
        for ote in snapshot.ote_zones[-3:]:
            dir_emoji = "🟢" if ote.direction == "bullish" else "🔴"
            status = "🎯 ACTIVE" if not ote.invalidated else "❌ INVALIDATED"
            print(f"    {dir_emoji} {ote.direction.upper()}: {ote.low:,.2f} - {ote.high:,.2f} {status}")
    
    # Summary
    print(f"\n{'📝 SMC SUMMARY':-^70}")
    summary_lines = []
    if fresh:
        summary_lines.append(f"  • {len(fresh)} fresh order blocks waiting for mitigation")
    if snapshot.active_inducements:
        summary_lines.append(f"  • {len(snapshot.active_inducements)} inducement levels (liquidity targets)")
    if snapshot.active_kill_zone:
        summary_lines.append(f"  • In {snapshot.active_kill_zone.name} - high probability window")
    if snapshot.active_ote:
        summary_lines.append(f"  • Active OTE zone for {snapshot.active_ote.direction} entries")
    
    if summary_lines:
        for line in summary_lines:
            print(line)
    else:
        print("  • No active setups detected")
    
    print()
    print("=" * 70)


async def print_smc_analysis(
    symbol: str = "BTCUSDT",
    timeframe: str = "1h",
    periods: int = 100
) -> SMCSnapshot:
    """Fetch data and print SMC analysis.
    
    Usage:
        import asyncio
        from backend.chart.engines.smc_engine.printer import print_smc_analysis
        asyncio.run(print_smc_analysis("BTCUSDT", "1h", 100))
    """
    from backend.chart.engines.price_action_engine.engine.data.loaders.binance_adapter import fetch_and_convert
    from backend.chart.engines.smc_engine.engine.orchestration import SMCAnalyzer
    
    candles = await fetch_and_convert(symbol, timeframe, periods)
    analyzer = SMCAnalyzer()
    snapshot = analyzer.analyze(candles, symbol, timeframe)
    print_smc_narrative(snapshot)
    return snapshot
