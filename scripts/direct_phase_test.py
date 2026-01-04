"""Direct test of phase analysis to see what's happening"""

import sys
sys.path.insert(0, 'c:/Users/moeme/repos/tradingbuddy')

from backend.chart.scanners.universal_structure.phase_analyzer import PhaseAnalyzer, PhaseAnalyzerConfig
from backend.chart.scanners.universal_structure import detect_swing_structure
from backend.chart.scanners.universal_structure.swing_resolver import SwingResolver, SwingResolverConfig
from backend.chart import chart_data_fetcher
import asyncio

async def test_direct():
    # Fetch data
    tf = '15m'
    ohlcv = await chart_data_fetcher.fetch_ohlcv_data(
        symbol="BTCUSDT",
        timeframe=tf,
        lookback=400,
        source="binance"
    )

    chart_data = {
        "x": [candle["timestamp"] for candle in ohlcv],
        "open": [float(candle["open"]) for candle in ohlcv],
        "high": [float(candle["high"]) for candle in ohlcv],
        "low": [float(candle["low"]) for candle in ohlcv],
        "close": [float(candle["close"]) for candle in ohlcv],
        "volume": [float(candle.get("volume", 0.0)) for candle in ohlcv],
    }

    # Detect swings
    swings = detect_swing_structure(chart_data, tf, sensitivity_factor=1.0)

    # Detect events
    swing_resolver = SwingResolver(SwingResolverConfig(detect_bos=True, detect_choch=True))
    swing_resolver.process_scan({tf: swings}, chart_data_by_tf={tf: chart_data})
    events = swing_resolver.all_events

    # Create phase analyzer with default config
    config = PhaseAnalyzerConfig()
    print(f"\nPhase Analyzer Config:")
    print(f"  min_candles_for_phase: {config.min_candles_for_phase}")
    print(f"  min_phase_duration: {config.min_phase_duration}s")
    print(f"  min_phase_events: {config.min_phase_events}")

    analyzer = PhaseAnalyzer(config)
    min_dur = analyzer.get_min_phase_duration_for_tf(tf)
    print(f"  Calculated min duration for {tf}: {min_dur}s ({min_dur/900} candles)")

    # Analyze phases
    print(f"\nAnalyzing {len(events)} events...")
    phases_by_tf = analyzer.analyze(
        events,
        swings_by_tf={tf: swings},
        chart_data_by_tf={tf: chart_data}
    )

    phases = phases_by_tf.get(tf, [])
    print(f"\nFinal result: {len(phases)} phases\n")

    for i, phase in enumerate(phases):
        start_sec = phase.start_timestamp // 1000 if phase.start_timestamp > 1e12 else phase.start_timestamp
        if phase.end_timestamp:
            end_sec = phase.end_timestamp // 1000 if phase.end_timestamp > 1e12 else phase.end_timestamp
            duration = end_sec - start_sec
            candles = duration / 900
        else:
            duration = "active"
            candles = "active"

        print(f"Phase {i+1}: {phase.phase.value.upper()}")
        print(f"  Duration: {duration}s ({candles} candles)")
        print(f"  Confidence: {phase.confidence:.0%}")
        print(f"  Active: {phase.is_active}")
        print()

if __name__ == "__main__":
    asyncio.run(test_direct())
