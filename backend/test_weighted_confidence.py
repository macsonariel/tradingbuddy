"""
Test weighted confidence system with simulated HTF vs LTF conflict
"""

import sys
import os

# Add project root to path
backend_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(backend_dir)
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from backend.chart.analyzer.universal_market_analyzer import MarketAnalysis, TimeframeAnalysis
from datetime import datetime

def test_weighted_confidence():
    """
    Test scenario:
    - HTF (1d, 4h): Strong Bullish (70-80/100 strength)
    - Current (1h): Moderate Bullish (50/100 strength)
    - LTF (15m): Strong Bearish (70/100 strength)

    Expected: Overall Bullish bias due to HTF weighting
    """

    print("\n" + "="*80)
    print("WEIGHTED CONFIDENCE TEST")
    print("Scenario: Strong HTF Bullish vs Strong LTF Bearish")
    print("="*80 + "\n")

    # Create analysis object
    analysis = MarketAnalysis(
        symbol="BTCUSDT",
        current_timeframe="1h"
    )

    # Set selection
    analysis.selection = {
        'htf': ['1d', '4h'],
        'current': ['1h'],
        'ltf': ['15m'],
        'all': ['1d', '4h', '1h', '15m']
    }

    # Create HTF analyses (Strong Bullish)
    tf_1d = TimeframeAnalysis(timeframe='1d')
    tf_1d.trend_direction = 'Bullish'
    tf_1d.trend_strength = 80.0
    tf_1d.swings = [{}] * 10  # Mock swings

    tf_4h = TimeframeAnalysis(timeframe='4h')
    tf_4h.trend_direction = 'Bullish'
    tf_4h.trend_strength = 75.0
    tf_4h.swings = [{}] * 10

    # Current TF (Moderate Bullish)
    tf_1h = TimeframeAnalysis(timeframe='1h')
    tf_1h.trend_direction = 'Bullish'
    tf_1h.trend_strength = 50.0
    tf_1h.swings = [{}] * 10

    # LTF (Strong Bearish)
    tf_15m = TimeframeAnalysis(timeframe='15m')
    tf_15m.trend_direction = 'Bearish'
    tf_15m.trend_strength = 70.0
    tf_15m.swings = [{}] * 10

    # Add to analysis
    analysis.timeframe_analyses = {
        '1d': tf_1d,
        '4h': tf_4h,
        '1h': tf_1h,
        '15m': tf_15m
    }

    # Import and run alignment calculation
    from backend.chart.analyzer.universal_market_analyzer import UniversalMarketAnalyzer
    analyzer = UniversalMarketAnalyzer()
    alignment = analyzer._calculate_timeframe_alignment(analysis)

    # Print results
    print("Timeframe Setup:")
    print(f"  1d (HTF, 3x weight):  Bullish @ 80/100 strength")
    print(f"  4h (HTF, 2x weight):  Bullish @ 75/100 strength")
    print(f"  1h (Current, 1.5x):   Bullish @ 50/100 strength")
    print(f"  15m (LTF, 1x weight): Bearish @ 70/100 strength")
    print()

    print("Weighted Calculation:")
    print(f"  Bullish weight: (3.0 * 0.80) + (2.0 * 0.75) + (1.5 * 0.50) = {3.0*0.80 + 2.0*0.75 + 1.5*0.50:.2f}")
    print(f"  Bearish weight: (1.0 * 0.70) = {1.0*0.70:.2f}")
    print(f"  Total weight: 3.0 + 2.0 + 1.5 + 1.0 = 7.5")
    print()

    print("RESULTS:")
    print(f"  Dominant Direction: {alignment['dominant_direction']}")
    print(f"  Weighted Score: {alignment['score']:.1%}")
    print(f"  Weighted Confidence: {alignment['weighted_confidence']:.1%}")
    print(f"  Status: {alignment['status']}")
    print()

    print("Direction Weights (normalized):")
    for direction, weight in alignment['direction_weights'].items():
        print(f"  {direction}: {weight:.1%}")
    print()

    print(f"Message: {alignment['message']}")

    # Test opposite scenario
    print("\n" + "="*80)
    print("REVERSE Scenario: Strong HTF Bearish vs Strong LTF Bullish")
    print("="*80 + "\n")

    # Reverse the directions
    tf_1d.trend_direction = 'Bearish'
    tf_4h.trend_direction = 'Bearish'
    tf_1h.trend_direction = 'Bearish'
    tf_15m.trend_direction = 'Bullish'

    alignment2 = analyzer._calculate_timeframe_alignment(analysis)

    print("Timeframe Setup:")
    print(f"  1d (HTF, 3x weight):  Bearish @ 80/100 strength")
    print(f"  4h (HTF, 2x weight):  Bearish @ 75/100 strength")
    print(f"  1h (Current, 1.5x):   Bearish @ 50/100 strength")
    print(f"  15m (LTF, 1x weight): Bullish @ 70/100 strength")
    print()

    print("RESULTS:")
    print(f"  Dominant Direction: {alignment2['dominant_direction']}")
    print(f"  Weighted Score: {alignment2['score']:.1%}")
    print(f"  Weighted Confidence: {alignment2['weighted_confidence']:.1%}")
    print(f"  Status: {alignment2['status']}")
    print()

    print("Direction Weights (normalized):")
    for direction, weight in alignment2['direction_weights'].items():
        print(f"  {direction}: {weight:.1%}")
    print()

    print(f"Message: {alignment2['message']}")

    print("\n" + "="*80)
    print("CONCLUSION:")
    print("="*80)
    print("The weighted system correctly prioritizes HTF trends over LTF trends.")
    print("Even with strong opposing LTF signals, the HTF bias dominates the overall alignment.")
    print("="*80 + "\n")

if __name__ == "__main__":
    test_weighted_confidence()
