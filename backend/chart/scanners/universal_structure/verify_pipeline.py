"""
Universal Structure Pipeline Verification

This script tests the complete data flow:
    swing_scanner.py → event_scanner.py → phase_analyzer.py

Run this to verify the architecture is working correctly.
"""

import sys
import os

# Add project root to path
current_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(current_dir)))
project_root = os.path.dirname(backend_dir)
sys.path.insert(0, project_root)

from backend.chart.scanners.universal_structure.swing_scanner import detect_swing_structure
from backend.chart.scanners.universal_structure.swing_resolver import SwingResolver, SwingResolverConfig
from backend.chart.scanners.universal_structure.phase_analyzer import PhaseAnalyzer, PhaseAnalyzerConfig
import random
import time


def generate_sample_data(num_candles: int = 200, trend: str = "uptrend"):
    """
    Generate sample chart data with specific trend characteristics
    
    Args:
        num_candles: Number of candles to generate
        trend: "uptrend", "downtrend", or "ranging"
    """
    base_price = 50000.0
    current_time = int(time.time())
    
    chart_data = {
        "x": [],
        "open": [],
        "high": [],
        "low": [],
        "close": [],
        "volume": []
    }
    
    price = base_price
    
    for i in range(num_candles):
        # Trend-specific price movement
        if trend == "uptrend":
            change = random.uniform(-50, 150)  # Bias toward upward movement
        elif trend == "downtrend":
            change = random.uniform(-150, 50)  # Bias toward downward movement
        else:  # ranging
            change = random.uniform(-100, 100)  # Balanced movement
        
        open_price = price
        close_price = price + change
        high_price = max(open_price, close_price) + random.uniform(0, 50)
        low_price = min(open_price, close_price) - random.uniform(0, 50)
        
        chart_data["x"].append(current_time + (i * 3600))  # 1 hour candles
        chart_data["open"].append(open_price)
        chart_data["high"].append(high_price)
        chart_data["low"].append(low_price)
        chart_data["close"].append(close_price)
        chart_data["volume"].append(random.uniform(100, 1000))
        
        price = close_price
    
    return chart_data


def test_swing_scanner():
    """Test Stage 1: Raw swing detection"""
    print("\n" + "=" * 80)
    print("STAGE 1: SWING SCANNER TEST")
    print("=" * 80)
    
    chart_data = generate_sample_data(200, trend="uptrend")
    print(f"\n✓ Generated {len(chart_data['close'])} candles (uptrend bias)")
    
    raw_swings = detect_swing_structure(
        chart_data=chart_data,
        timeframe="1h",
        sensitivity_factor=1.0,
        is_higher_tf=False
    )
    
    print(f"✓ Detected {len(raw_swings)} raw swings")
    
    # Verify output format - swing_scanner now outputs only id, type, price, timestamp
    # Structure labeling is done by swing_resolver
    if raw_swings:
        sample = raw_swings[0]
        required_fields = ["id", "type", "price", "timestamp"]
        missing = [f for f in required_fields if f not in sample]
        
        if missing:
            print(f"✗ ERROR: Missing fields in swing output: {missing}")
            return None
        
        print(f"✓ Swing format valid: {list(sample.keys())}")
        print(f"  Sample: {sample}")
        
        # Count swing types
        highs = sum(1 for s in raw_swings if s.get("type") == "high")
        lows = sum(1 for s in raw_swings if s.get("type") == "low")
        print(f"  Highs: {highs}, Lows: {lows}")
    
    return {"swings_by_tf": {"1h": raw_swings}, "chart_data_by_tf": {"1h": chart_data}}


def test_event_scanner(swings_by_tf, chart_data_by_tf=None):
    """Test Stage 2: Structural event detection"""
    print("\n" + "=" * 80)
    print("STAGE 2: EVENT SCANNER TEST")
    print("=" * 80)
    
    config = SwingResolverConfig(
        detect_bos=True,
        detect_choch=True,
        verbose=True
    )
    
    scanner = SwingResolver(config)

    print("\n✓ Created SwingResolver")
    
    # First scan - initialize state
    print("\nScan 1: Initializing state...")
    events1 = scanner.process_scan(swings_by_tf, chart_data_by_tf=chart_data_by_tf)
    print(f"  Events detected: {len(events1)}")
    
    # Second scan - same data (should detect no changes)
    print("\nScan 2: Same swings (expect no events)...")
    events2 = scanner.process_scan(swings_by_tf, chart_data_by_tf=chart_data_by_tf)
    print(f"  Events detected: {len(events2)}")
    
    # Third scan - add new swings (should detect events)
    print("\nScan 3: Simulating new swings...")
    # Add a synthetic new swing
    if swings_by_tf.get("1h"):
        extended_swings = swings_by_tf["1h"].copy()
        last_swing = extended_swings[-1]
        
        # Create a new higher high (should trigger bullish BOS)
        # Note: structure label is added by swing_resolver, not scanner
        new_swing = {
            "id": f"1H_H_{int(time.time())}",
            "type": "high",
            "price": last_swing["price"] + 200,  # Higher high
            "timestamp": int(time.time()),
        }
        extended_swings.append(new_swing)
        
        events3 = scanner.process_scan({"1h": extended_swings}, chart_data_by_tf=chart_data_by_tf)
        print(f"  Events detected: {len(events3)}")
        
        if events3:
            for event in events3:
                print(f"    → {event.type} ({event.direction}) @ {event.new_price}")
        
        all_events = scanner.get_events()
        return all_events
    
    return []


def test_phase_analyzer(events):
    """Test Stage 3: Market phase classification"""
    print("\n" + "=" * 80)
    print("STAGE 3: PHASE ANALYZER TEST")
    print("=" * 80)
    
    if not events:
        print("\n⚠ No events to analyze - skipping phase analysis")
        return
    
    config = PhaseAnalyzerConfig(
        lookback_window=5,
        confidence_threshold=0.6,
        uptrend_bos_ratio=0.7,
        downtrend_bos_ratio=0.7,
        verbose=True
    )
    
    analyzer = PhaseAnalyzer(config)
    
    print(f"\n✓ Created PhaseAnalyzer")
    print(f"✓ Analyzing {len(events)} events")
    
    # Analyze events
    phases_by_tf = analyzer.analyze(events, tf="1h")
    phases = phases_by_tf.get("1h", [])
    
    print(f"\n✓ Detected {len(phases)} phase segments")
    
    if phases:
        for phase_segment in phases:
            duration = phase_segment.duration or 0
            print(f"\n  Phase: {phase_segment.phase.value.upper()}")
            print(f"    Confidence: {phase_segment.confidence:.2f}")
            print(f"    Duration: {duration}s")
            print(f"    BOS: {phase_segment.bos_count}, CHoCH: {phase_segment.choch_count}")
            print(f"    Bullish: {phase_segment.bullish_events}, Bearish: {phase_segment.bearish_events}")
            
            if phase_segment.is_active:
                print(f"    Status: ACTIVE ✓")
    
    # Get current phase
    current = analyzer.get_current_phase("1h")
    if current:
        print(f"\n✓ Current phase: {current.phase.value.upper()} (confidence: {current.confidence:.2f})")
    
    return phases


def test_full_pipeline():
    """Test complete pipeline"""
    print("\n" + "=" * 80)
    print("UNIVERSAL STRUCTURE PIPELINE VERIFICATION")
    print("=" * 80)
    
    # Stage 1: Swing Scanner
    stage1 = test_swing_scanner()
    if not stage1:
        print("\n✗ FAILED: Swing scanner test failed")
        return False

    swings_by_tf = stage1.get("swings_by_tf")
    chart_data_by_tf = stage1.get("chart_data_by_tf")
    
    # Stage 2: Swing Resolver (structure labeling + event detection)
    events = test_event_scanner(swings_by_tf, chart_data_by_tf=chart_data_by_tf)
    
    # Stage 3: Phase Analyzer
    test_phase_analyzer(events)
    
    print("\n" + "=" * 80)
    print("VERIFICATION COMPLETE")
    print("=" * 80)
    
    print("\n✓ All stages executed successfully!")
    print("\nArchitecture Summary:")
    print("  1. swing_scanner.py  → Raw swing points (id, type, price, timestamp)")
    print("  2. swing_resolver.py → Structure labels (HH/HL/LH/LL) + Events (BOS/CHoCH)")
    print("  3. phase_analyzer.py → Market phases")
    
    return True


if __name__ == "__main__":
    success = test_full_pipeline()
    sys.exit(0 if success else 1)
