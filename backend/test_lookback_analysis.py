"""
Test to understand lookback periods and their impact on analysis
"""

import sys
import os

# Add project root to path
backend_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(backend_dir)
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from backend.chart.analyzer.universal_market_analyzer import UniversalMarketAnalyzer
from backend import dummy_analysis

def test_different_lookbacks():
    """Test analyzer with different lookback periods"""

    print("\n" + "="*80)
    print("LOOKBACK PERIOD ANALYSIS TEST")
    print("="*80 + "\n")

    lookback_periods = [50, 100, 200, 500, 1000]

    for periods in lookback_periods:
        print(f"\n{'='*80}")
        print(f"Testing with {periods} candles lookback")
        print(f"{'='*80}\n")

        # Generate data
        timeframes = ['4h', '1h']
        chart_data_by_timeframe = {}

        for tf in timeframes:
            ohlcv = dummy_analysis.generate_dummy_ohlcv(
                symbol="BTCUSDT",
                periods=periods,
                timeframe=tf
            )

            chart_data_by_timeframe[tf] = {
                "x": [candle["timestamp"] for candle in ohlcv],
                "open": [float(candle["open"]) for candle in ohlcv],
                "high": [float(candle["high"]) for candle in ohlcv],
                "low": [float(candle["low"]) for candle in ohlcv],
                "close": [float(candle["close"]) for candle in ohlcv],
                "volume": [float(candle.get("volume", 0.0)) for candle in ohlcv],
            }

        # Analyze
        analyzer = UniversalMarketAnalyzer()
        analysis = analyzer.analyze(
            chart_data_by_timeframe=chart_data_by_timeframe,
            current_timeframe='1h',
            symbol='BTCUSDT',
            verbose=False,
            print_summary=False
        )

        # Check results
        current = analysis.get_current_timeframe()
        if current:
            print(f"Candles Analyzed: {periods}")
            print(f"Swings Detected: {current.swings_count}")
            print(f"Phases Detected: {len(current.phases)}")
            print(f"Trend Direction: {current.trend_direction}")
            print(f"Trend Strength: {current.trend_strength:.0f}/100")
            print(f"Structure Quality: {current.structure_quality:.0f}/100")

            # Show how trend is calculated
            if current.swings and len(current.swings) >= 4:
                # Calculate adaptive lookback (matching the analyzer logic)
                total_swings = current.swings_count
                if total_swings < 10:
                    lookback = total_swings
                elif total_swings < 20:
                    lookback = 8
                else:
                    lookback = 12

                recent_swings = current.swings[-lookback:]
                print(f"\nTrend calculated from LAST {lookback} swings (out of {current.swings_count} total):")
                print(f"Showing last 6 swings:")
                for i, swing in enumerate(current.swings[-6:], 1):
                    print(f"  {i}. {swing.get('type', '?'):>4} @ index {swing.get('index', '?'):>4} - Structure: {swing.get('structure', 'N/A')}")

                structures = [s.get('structure', '') for s in recent_swings]
                hh_hl = structures.count('HH') + structures.count('HL')
                lh_ll = structures.count('LH') + structures.count('LL')
                print(f"\n  Bullish signals (HH/HL) in last {lookback}: {hh_hl}")
                print(f"  Bearish signals (LH/LL) in last {lookback}: {lh_ll}")
                print(f"  Resulting trend: {current.trend_direction}")

            # Show phase information
            if current.phases:
                current_phase = current.phases[-1]
                print(f"\nCurrent Phase (most recent):")
                print(f"  Type: {current_phase.get('type', 'N/A')}")
                print(f"  Confidence: {current_phase.get('confidence', 0):.1%}")
                print(f"  Strength: {current.trend_strength:.0f}/100")
            else:
                print(f"\n[WARNING] No phases detected!")

            # Price action summary
            closes = chart_data_by_timeframe['1h']['close']
            price_start = closes[0]
            price_end = closes[-1]
            price_change = ((price_end - price_start) / price_start) * 100

            print(f"\nPrice Action:")
            print(f"  Start Price: ${price_start:.2f}")
            print(f"  End Price: ${price_end:.2f}")
            print(f"  Change: {price_change:+.2f}%")
            print(f"  Visual Trend: {'Bullish' if price_change > 0 else 'Bearish'}")

    print("\n" + "="*80)
    print("KEY FINDINGS")
    print("="*80)
    print("1. Trend Direction uses ADAPTIVE LOOKBACK:")
    print("   - < 10 swings: all swings")
    print("   - 10-20 swings: last 8 swings")
    print("   - > 20 swings: last 12 swings")
    print("2. Trend Strength uses WEIGHTED average of recent phases:")
    print("   - Most recent phase: 50% weight")
    print("   - Previous 2-3 phases: 30% weight")
    print("   - Earlier phases: 20% weight")
    print("3. RECOMMENDED LOOKBACK for 1h timeframe: 100-200 candles")
    print("   - Too few candles: insufficient structure")
    print("   - Too many candles: recent trends diluted by old data")
    print("4. Reduced API default from 500 to 150 candles for better balance")
    print("="*80 + "\n")

if __name__ == "__main__":
    test_different_lookbacks()
