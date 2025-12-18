"""
Test script to diagnose UniversalMarketAnalyzer issues
"""

import sys
import os
import logging

# Add project root to path
backend_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(backend_dir)
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s - %(name)s - %(message)s')
logger = logging.getLogger(__name__)

# Import the analyzer
from backend.chart.analyzer.universal_market_analyzer import UniversalMarketAnalyzer
from backend import dummy_analysis

def test_analyzer():
    """Test the analyzer with dummy data"""

    print("\n" + "="*80)
    print("TESTING UNIVERSAL MARKET ANALYZER")
    print("="*80 + "\n")

    # Generate dummy OHLCV data for multiple timeframes
    print("1. Generating dummy data for multiple timeframes...")

    timeframes = ['15m', '1h', '4h', '1d']
    chart_data_by_timeframe = {}

    for tf in timeframes:
        ohlcv = dummy_analysis.generate_dummy_ohlcv(
            symbol="BTCUSDT",
            periods=200,
            timeframe=tf
        )

        # Convert to chart_data format
        chart_data_by_timeframe[tf] = {
            "x": [candle["timestamp"] for candle in ohlcv],
            "open": [float(candle["open"]) for candle in ohlcv],
            "high": [float(candle["high"]) for candle in ohlcv],
            "low": [float(candle["low"]) for candle in ohlcv],
            "close": [float(candle["close"]) for candle in ohlcv],
            "volume": [float(candle.get("volume", 0.0)) for candle in ohlcv],
        }

        print(f"   [OK] Generated {len(ohlcv)} candles for {tf}")
        print(f"     Price range: {min(chart_data_by_timeframe[tf]['close']):.2f} - {max(chart_data_by_timeframe[tf]['close']):.2f}")

    # Create analyzer instance
    print("\n2. Creating UniversalMarketAnalyzer instance...")
    analyzer = UniversalMarketAnalyzer()

    # Run analysis
    print("\n3. Running analysis (verbose mode)...")
    print("-"*80)

    analysis = analyzer.analyze(
        chart_data_by_timeframe=chart_data_by_timeframe,
        current_timeframe='1h',
        symbol='BTCUSDT',
        verbose=False,  # Disable verbose to avoid emoji encoding issues
        print_summary=False  # We'll print our own summary
    )

    print("-"*80)

    # Check results
    print("\n4. Checking analysis results...")

    # Check current timeframe
    current = analysis.get_current_timeframe()
    if current:
        print(f"\n   Current TF Analysis (1h):")
        print(f"   - Trend Direction: {current.trend_direction}")
        print(f"   - Trend Strength: {current.trend_strength:.1f}/100")
        print(f"   - Structure Quality: {current.structure_quality:.1f}/100")
        print(f"   - Swings: {current.swings_count}")
        print(f"   - Levels: {current.levels_count}")
        print(f"   - Events: {current.events_count}")
        print(f"   - Has Data: {len(current.swings) > 0}")

        # Check if we have actual swing data
        if current.swings:
            print(f"   - First swing: {current.swings[0]}")
            print(f"   - Last swing: {current.swings[-1]}")
        else:
            print(f"   [WARNING] No swings detected!")
    else:
        print(f"   [WARNING] No current timeframe analysis!")

    # Check HTF bias
    if analysis.htf_bias:
        print(f"\n   HTF Bias:")
        print(f"   - Direction: {analysis.htf_bias.get('direction', 'Unknown')}")
        print(f"   - Confidence: {analysis.htf_bias.get('confidence', 0):.1%}")
        print(f"   - Message: {analysis.htf_bias.get('message', 'N/A')}")
    else:
        print(f"   [WARNING] No HTF bias!")

    # Check LTF confirmation
    if analysis.ltf_confirmation:
        print(f"\n   LTF Confirmation:")
        print(f"   - Confirmed: {analysis.ltf_confirmation.get('confirmed', False)}")
        print(f"   - Message: {analysis.ltf_confirmation.get('message', 'N/A')}")
    else:
        print(f"   [WARNING] No LTF confirmation!")

    # Check alignment
    if analysis.timeframe_alignment:
        print(f"\n   Timeframe Alignment:")
        print(f"   - Status: {analysis.timeframe_alignment.get('status', 'Unknown')}")
        print(f"   - Weighted Score: {analysis.timeframe_alignment.get('score', 0):.1%}")
        print(f"   - Weighted Confidence: {analysis.timeframe_alignment.get('weighted_confidence', 0):.1%}")
        print(f"   - Message: {analysis.timeframe_alignment.get('message', 'N/A')}")
        if 'direction_weights' in analysis.timeframe_alignment:
            weights_str = ', '.join([f"{k}: {v:.1%}" for k, v in analysis.timeframe_alignment['direction_weights'].items()])
            print(f"   - Direction Weights: {weights_str}")
    else:
        print(f"   [WARNING] No timeframe alignment!")

    # Check all timeframe analyses
    print(f"\n5. All Timeframe Analyses:")
    for tf, tf_analysis in analysis.timeframe_analyses.items():
        print(f"\n   {tf}:")
        print(f"   - Trend: {tf_analysis.trend_direction} ({tf_analysis.trend_strength:.0f}/100)")
        print(f"   - Swings: {tf_analysis.swings_count}, Levels: {tf_analysis.levels_count}, Events: {tf_analysis.events_count}")
        print(f"   - EMAs available: {bool(tf_analysis.emas)}")
        print(f"   - Consolidation zones: {bool(tf_analysis.consolidation_zones)}")
        print(f"   - Volatility data: {bool(tf_analysis.volatility)}")

    # Test to_dict serialization
    print("\n6. Testing serialization...")
    try:
        analysis_dict = analysis.to_dict()
        print(f"   [OK] Successfully serialized to dict ({len(str(analysis_dict))} chars)")

        # Check for default/empty values
        if current:
            if current.trend_direction == 'Unknown':
                print(f"   [WARNING] Trend direction is 'Unknown' - may indicate no data or calculation issue")
            if current.trend_strength == 0.0:
                print(f"   [WARNING] Trend strength is 0.0 - may indicate no phase data")
            if current.structure_quality == 0.0:
                print(f"   [WARNING] Structure quality is 0.0 - may indicate no swing data")

    except Exception as e:
        print(f"   [ERROR] Serialization failed: {e}")

    print("\n" + "="*80)
    print("TEST COMPLETE")
    print("="*80 + "\n")

    return analysis

if __name__ == "__main__":
    test_analyzer()
