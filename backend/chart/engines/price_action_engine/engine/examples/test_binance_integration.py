"""Test Binance Integration - standalone test script.

Run this to verify the price action engine works with live Binance data.

Usage:
    python -m backend.chart.engines.price_action_engine.examples.test_binance_integration
    
Or from project root:
    python backend/chart/engines/price_action_engine/examples/test_binance_integration.py
"""
import asyncio
import sys
import os

# Add project root to path
script_dir = os.path.dirname(os.path.abspath(__file__))
engine_dir = os.path.dirname(script_dir)
chart_dir = os.path.dirname(os.path.dirname(engine_dir))
backend_dir = os.path.dirname(chart_dir)
project_root = os.path.dirname(backend_dir)
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from backend.chart.engines.price_action_engine.data.loaders.binance_adapter import fetch_and_convert
from backend.chart.engines.price_action_engine.orchestration import PriceActionAnalyzer


async def test_single_timeframe():
    """Test single timeframe analysis."""
    print("\n" + "="*60)
    print("SINGLE TIMEFRAME ANALYSIS")
    print("="*60)
    
    symbol = "BTCUSDT"
    timeframe = "1h"
    periods = 100
    
    print(f"\nFetching {periods} {timeframe} candles for {symbol}...")
    candles = await fetch_and_convert(symbol, timeframe, periods)
    print(f"✓ Loaded {len(candles)} candles")
    
    # Analyze
    analyzer = PriceActionAnalyzer(symbol)
    snapshot = analyzer.analyze_timeframe(candles, timeframe, is_htf=False)
    
    # Print results
    print(f"\n--- Results ---")
    print(f"Symbol: {snapshot.symbol}")
    print(f"Timeframe: {snapshot.timeframe}")
    print(f"Current Price: {snapshot.current_price:.2f}")
    print(f"")
    print(f"Swings: {len(snapshot.swings)}")
    print(f"  - Highs: {len([s for s in snapshot.swings if s.kind == 'high'])}")
    print(f"  - Lows: {len([s for s in snapshot.swings if s.kind == 'low'])}")
    print(f"  - External: {len([s for s in snapshot.swings if s.degree == 'external'])}")
    print(f"  - Internal: {len([s for s in snapshot.swings if s.degree == 'internal'])}")
    print(f"")
    print(f"Structure Breaks: {len(snapshot.structure_breaks)}")
    if snapshot.structure_breaks:
        last_break = snapshot.structure_breaks[-1]
        print(f"  - Last: {last_break.type} {last_break.direction} @ {last_break.level:.2f}")
    print(f"")
    print(f"Protected Levels: {len(snapshot.protected_levels)}")
    print(f"  - Unbroken: {len([l for l in snapshot.protected_levels if not l.broken])}")
    print(f"")
    print(f"Ranges: {len(snapshot.ranges)}")
    print(f"  - Active: {snapshot.active_range is not None}")
    print(f"")
    print(f"Liquidity Pools: {len(snapshot.liquidity_pools)}")
    print(f"  - Equal Highs: {len([p for p in snapshot.liquidity_pools if p.type == 'equal_highs'])}")
    print(f"  - Equal Lows: {len([p for p in snapshot.liquidity_pools if p.type == 'equal_lows'])}")
    print(f"")
    print(f"FVGs: {len(snapshot.fair_value_gaps)}")
    print(f"  - Bullish: {len([f for f in snapshot.fair_value_gaps if f.direction == 'bullish'])}")
    print(f"  - Bearish: {len([f for f in snapshot.fair_value_gaps if f.direction == 'bearish'])}")
    print(f"")
    print(f"Market State:")
    print(f"  - In Range: {snapshot.in_range}")
    print(f"  - Value Zone: {snapshot.value_zone}")
    print(f"  - Volatility: {snapshot.volatility_state}")
    
    return snapshot


async def test_multi_timeframe():
    """Test multi-timeframe analysis."""
    print("\n" + "="*60)
    print("MULTI-TIMEFRAME ANALYSIS")
    print("="*60)
    
    symbol = "BTCUSDT"
    htf = "4h"
    ltf = "15m"
    
    print(f"\nFetching HTF ({htf}) candles...")
    htf_candles = await fetch_and_convert(symbol, htf, 100)
    print(f"✓ Loaded {len(htf_candles)} HTF candles")
    
    print(f"Fetching LTF ({ltf}) candles...")
    ltf_candles = await fetch_and_convert(symbol, ltf, 200)
    print(f"✓ Loaded {len(ltf_candles)} LTF candles")
    
    # Analyze
    analyzer = PriceActionAnalyzer(symbol)
    mtf = analyzer.analyze_multi_timeframe(
        htf_candles=htf_candles,
        htf_timeframe=htf,
        ltf_candles=ltf_candles,
        ltf_timeframe=ltf
    )
    
    # Print results
    print(f"\n--- HTF ({mtf.htf.timeframe}) ---")
    print(f"Swings: {len(mtf.htf.swings)}")
    print(f"Structure Breaks: {len(mtf.htf.structure_breaks)}")
    print(f"Ranges: {len(mtf.htf.ranges)}")
    
    print(f"\n--- LTF ({mtf.ltf.timeframe}) ---")
    print(f"Swings: {len(mtf.ltf.swings)}")
    print(f"Structure Breaks: {len(mtf.ltf.structure_breaks)}")
    print(f"Liquidity Pools: {len(mtf.ltf.liquidity_pools)}")
    
    print(f"\n--- Alignment ---")
    print(f"HTF/LTF Alignment: {mtf.alignment}")
    
    # Determine bias
    htf_bias = "neutral"
    if mtf.htf.structure_breaks:
        htf_bias = "bullish" if mtf.htf.structure_breaks[-1].direction == "up" else "bearish"
    
    ltf_bias = "neutral"
    if mtf.ltf.structure_breaks:
        ltf_bias = "bullish" if mtf.ltf.structure_breaks[-1].direction == "up" else "bearish"
    
    print(f"HTF Bias: {htf_bias}")
    print(f"LTF Bias: {ltf_bias}")
    
    return mtf


async def main():
    """Run all tests."""
    print("\n" + "="*60)
    print("  PRICE ACTION ENGINE - BINANCE INTEGRATION TEST")
    print("="*60)
    
    try:
        # Test single timeframe
        await test_single_timeframe()
        
        # Test multi-timeframe
        await test_multi_timeframe()
        
        print("\n" + "="*60)
        print("  ✓ ALL TESTS PASSED!")
        print("="*60 + "\n")
        
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
