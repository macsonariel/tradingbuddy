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
    
    # Generate sample chart data (more periods to increase chance of finding LL)
    print("[*] Generating sample chart data...")
    ohlcv_data = dummy_analysis.generate_dummy_ohlcv("BTCUSD", periods=500, timeframe="1h")
    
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
    
    # List all macro swing structures
    if macro_swings:
        print("\n[*] Macro swing structures found:")
        for swing in macro_swings:
            structure = swing.get("structure", "N/A")
            swing_type = swing.get("type", "N/A")
            index = swing.get("index", "N/A")
            print(f"    - {structure} ({swing_type}) at index {index}")
    print()
    
    # Find the last macro Lower Low (LL)
    macro_ll_swings = [s for s in macro_swings if s.get("structure") == "LL" and s.get("type") == "low"]
    print(f"[*] Found {len(macro_ll_swings)} macro Lower Low (LL) swings")
    print()
    
    if not macro_ll_swings:
        print("[WARN] No macro LL swings found. Trying with any macro swing...")
        if macro_swings:
            # Sort by index to get the last one
            macro_swings.sort(key=lambda s: s.get("index", 0))
            test_swing = macro_swings[-1]
            swing_type_label = f"MACRO ({test_swing.get('structure', 'N/A')})"
        else:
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
        # Sort by index to get the last (most recent) LL
        macro_ll_swings.sort(key=lambda s: s.get("index", 0))
        test_swing = macro_ll_swings[-1]
        swing_type_label = "MACRO LOWER LOW (LL)"
    
    print("=" * 80)
    print(f"TESTING LAST {swing_type_label} SWING:")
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
        
        # Calculate and display volume reaction strength (if we can access chart_data)
        # Note: This is calculated internally in the quality score, but we can show it separately
        print("VOLUME REACTION ANALYSIS:")
        print("-" * 80)
        swing_index = test_swing.get('index')
        if swing_index is not None and 'volume' in chart_data:
            volumes = chart_data['volume']
            if swing_index < len(volumes):
                # Calculate pre and post volume averages
                pre_candles = 4
                post_candles = 4
                pre_start = max(0, swing_index - pre_candles)
                pre_end = swing_index
                post_start = swing_index + 1
                post_end = min(len(volumes), swing_index + 1 + post_candles)
                
                pre_volumes = [v for v in volumes[pre_start:pre_end] if v > 0]
                post_volumes = [v for v in volumes[post_start:post_end] if v > 0]
                
                if pre_volumes and post_volumes:
                    pre_avg = sum(pre_volumes) / len(pre_volumes)
                    post_avg = sum(post_volumes) / len(post_volumes)
                    volume_ratio = post_avg / pre_avg if pre_avg > 0 else 1.0
                    
                    print(f"  Pre-swing Avg Vol:  {pre_avg:.2f} ({len(pre_volumes)} candles)")
                    print(f"  Post-swing Avg Vol: {post_avg:.2f} ({len(post_volumes)} candles)")
                    print(f"  Volume Ratio:       {volume_ratio:.3f} (post/pre)")
                    if volume_ratio > 1.0:
                        print(f"  Reaction:           STRONG (volume increased {((volume_ratio - 1) * 100):.1f}%%)")
                    elif volume_ratio < 1.0:
                        print(f"  Reaction:           WEAK (volume decreased {((1 - volume_ratio) * 100):.1f}%%)")
                    else:
                        print(f"  Reaction:           NEUTRAL (volume unchanged)")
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

