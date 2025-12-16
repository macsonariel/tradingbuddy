"""
Test script for swing detection evaluation
Tests the quality scoring and price range calculation for macro swings
"""

import sys
import os
from datetime import datetime

# Add project root to path
current_file = os.path.abspath(__file__)
# Go up: evaluation -> algos -> testing -> project_root
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(current_file))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# Also add the testing directory
testing_dir = os.path.dirname(os.path.dirname(os.path.dirname(current_file)))
if testing_dir not in sys.path:
    sys.path.insert(0, testing_dir)

from testing.algos.evaluation.swing_detection_eval import evaluate_swings_with_quality
from backend import dummy_analysis


def format_timestamp(ts):
    """Format timestamp for display"""
    if isinstance(ts, (int, float)):
        # Unix timestamp
        return datetime.fromtimestamp(ts).strftime('%Y-%m-%d %H:%M:%S')
    elif isinstance(ts, str):
        return ts
    elif hasattr(ts, 'strftime'):
        return ts.strftime('%Y-%m-%d %H:%M:%S')
    else:
        return str(ts)


def test_swing_evaluation():
    """Test swing evaluation with sample data"""
    print("=" * 80)
    print("SWING DETECTION EVALUATION TEST")
    print("=" * 80)
    print()
    
    # Generate sample chart data
    print("[*] Generating sample chart data...")
    ohlcv_data = dummy_analysis.generate_dummy_ohlcv("BTCUSD", periods=200, timeframe="1h")
    
    # Convert to chart_data format
    chart_data = {
        "x": [candle["timestamp"] for candle in ohlcv_data],
        "open": [candle["open"] for candle in ohlcv_data],
        "high": [candle["high"] for candle in ohlcv_data],
        "low": [candle["low"] for candle in ohlcv_data],
        "close": [candle["close"] for candle in ohlcv_data],
        "volume": [candle.get("volume", 0) for candle in ohlcv_data]
    }
    
    print(f"[OK] Generated {len(chart_data['x'])} candles")
    print()
    
    # Evaluate swings with quality and price ranges
    print("[*] Detecting swings and calculating quality scores + price ranges...")
    print()
    
    swings = evaluate_swings_with_quality(
        chart_data=chart_data,
        timeframe="1h",
        sensitivity_factor=1.0,
        detect_micro=True,
        atr_window=14,
        range_multiplier=0.25
    )
    
    print(f"[OK] Detected {len(swings)} total swings")
    print()
    
    # Find macro swings
    macro_swings = [s for s in swings if s.get("swingType") == "macro"]
    print(f"[*] Found {len(macro_swings)} macro swings")
    print()
    
    if not macro_swings:
        print("[WARN] No macro swings found. Trying with micro swings...")
        micro_swings = [s for s in swings if s.get("swingType") == "micro"]
        if micro_swings:
            print(f"[*] Found {len(micro_swings)} micro swings")
            test_swing = micro_swings[0]
            swing_type_label = "MICRO"
        else:
            print("[ERROR] No swings found at all!")
            return
    else:
        # Use the first macro swing for testing
        test_swing = macro_swings[0]
        swing_type_label = "MACRO"
    
    print("=" * 80)
    print(f"TESTING {swing_type_label} SWING:")
    print("=" * 80)
    print()
    
    # Print all swing details
    print("SWING DETAILS:")
    print("-" * 80)
    print(f"  Type:              {test_swing.get('type', 'N/A').upper()}")
    print(f"  Swing Type:        {test_swing.get('swingType', 'N/A').upper()}")
    print(f"  Index:             {test_swing.get('index', 'N/A')}")
    print(f"  Timestamp:         {format_timestamp(test_swing.get('timestamp', 'N/A'))}")
    print(f"  Price:             {test_swing.get('price', 'N/A'):.4f}")
    print()
    
    # Print price range details
    price_range = test_swing.get('priceRange', {})
    if price_range:
        print("PRICE RANGE (ATR * 0.25):")
        print("-" * 80)
        print(f"  Range Min:        {price_range.get('min', 'N/A'):.4f}")
        print(f"  Range Max:        {price_range.get('max', 'N/A'):.4f}")
        range_size = price_range.get('max', 0) - price_range.get('min', 0)
        print(f"  Range Size:       {range_size:.4f}")
        print(f"  Range %% of Price: {(range_size / test_swing.get('price', 1)) * 100:.4f}%")
        print()
    else:
        print("[WARN] Price range not calculated")
        print()
    
    # Print quality score
    quality = test_swing.get('quality', None)
    if quality is not None:
        print("QUALITY SCORE:")
        print("-" * 80)
        print(f"  Quality:          {quality:.4f} (0.0 - 1.0)")
        quality_percent = quality * 100
        print(f"  Quality %%:        {quality_percent:.2f}%")
        
        # Quality interpretation
        if quality >= 0.8:
            quality_label = "HIGH QUALITY"
        elif quality >= 0.6:
            quality_label = "GOOD QUALITY"
        elif quality >= 0.4:
            quality_label = "MEDIUM QUALITY"
        else:
            quality_label = "LOW QUALITY"
        print(f"  Quality Label:    {quality_label}")
        print()
    else:
        print("[WARN] Quality score not calculated")
        print()
    
    # Print structure information
    print("STRUCTURE INFORMATION:")
    print("-" * 80)
    print(f"  Structure:         {test_swing.get('structure', 'N/A')}")
    print(f"  Label:            {test_swing.get('label', 'N/A')}")
    print(f"  BOS:              {test_swing.get('bos', False)}")
    print(f"  CHOCH:            {test_swing.get('choch', False)}")
    print(f"  Timeframe:        {test_swing.get('timeframe', 'N/A')}")
    print(f"  Is Higher TF:     {test_swing.get('isHigherTF', False)}")
    print()
    
    # Print raw swing data
    print("RAW SWING DATA (all fields):")
    print("-" * 80)
    for key, value in sorted(test_swing.items()):
        if key == 'candle':
            print(f"  {key}: <candle object>")
        elif key == 'timestamp':
            print(f"  {key}: {format_timestamp(value)}")
        elif isinstance(value, float):
            print(f"  {key}: {value:.4f}")
        else:
            print(f"  {key}: {value}")
    print()
    
    print("=" * 80)
    print("TEST COMPLETE")
    print("=" * 80)


if __name__ == "__main__":
    test_swing_evaluation()

